# Design

## Context

See `proposal.md` for motivation and the three delta specs for required behavior.

Current constraints that shape the approach:

- `tree/types.py` owns the `JsonType` enum, inference (`parse_json_type`) and family predicates. It currently has six binary members: `bytes`, `zlib`, `gzip`, `bytes (url)`, `zlib (url)` and `gzip (url)`.
- The visible value text is produced by `delegates/formatting/value_formatting.py::format_with_type`. `delegates/value.py::initStyleOption` applies one `TypeStyle` to the whole cell through `_apply_type_style`; there is no partial-span painting.
- `tree/model_roles.py::display_role_value` is a second display formatter. It already disagrees with the delegate for `<empty>`, binary previews and container metadata, so any new display rule must be centralised.
- `themes/spec.py` keys `TypeStyle` by `JsonType`. The null style is foreground + italic. `Palette.affix_text` exists and is loaded but unused.
- All mutations go through `DocumentMutationGateway` → `CommandDispatcher` → `undo/commands.py` → `undo/diff.py::DiffApplier.apply`. The replay path bypasses `JsonTreeItem.set_data`, so new mutation kinds must be added there explicitly.
- `tree/` must not import `app/`, `documents/`, `editors/`, `delegates/`, `state/` or `validation/`. `editors/` must not import `app/`, `documents/` or `tree/item`.
- The full suite is 2012 tests on Python 3.14; `make gate` is lint → no-reflection → test.

## Goals / Non-Goals

**Goals:**

- A pure, derived subtype classifier with no persisted state.
- One shared text formatter that returns text plus optional muted spans.
- Whole-value and partial-span muting driven by the null style.
- A single target catalog reused by `Alt+T` and the right-click `Subtype` submenu.
- One `bytes` type with derived content and encoding facets.
- Undoable, multi-select-aware mutations with lossy confirmation.

**Non-Goals:**

- Changing date or percent text formats.
- Persisting a subtype or adding a subtype column.
- Changing the binary detection thresholds, strictness or fixture corpus categories.
- New editor widgets beyond adapting the existing hex editor and colour picker.
- New structural actions beyond Clear and Null.
- Internationalisation or menu wording localisation.

## Decisions

### 1. Subtype classifier is pure and lives in `tree/`

Add `tree/subtypes.py` with a `ValueSubtype` enum and `classify_subtype(json_type, value, child_count)` returning a subtype plus the semantic parts needed for display. It uses `JsonType`, `mpq`, `NumberAffix`, `Timestamp`/`NanoTime` and child counts only; it does not import presentation code.

Why not expand `JsonType`: every new member costs a theme key, persisted-type semantics and a type-menu entry. The existing pseudo-types cover content-derived text, but the new axis is orthogonal and applies to every family.

Why not store the subtype on the item: undo and replay reconstruct values; a stored subtype would duplicate state and drift. The classifier is recomputed after every load, edit, undo and type change.

### 2. Shared formatter returns text plus spans

Move the pure formatting part of `format_with_type` into `tree/formatting/value_view.py` and return a `FormattedValue(text, spans)`. `Span(start, end, role)` currently has one role, `MUTED`. `tree/model_roles.py` and the delegates both consume the same formatter, so the model `DisplayRole` and the painted text stop diverging.

`delegates/formatting/value_formatting.py` keeps only presentation helpers that need `TypeStyle` and Qt paint types. It re-exports the formatter for existing callers.

Why put the formatter in `tree/` rather than `core/`: it needs `JsonType` and `NumberAffix`, and `core/` must not import `tree/`. `tree/` may import `core/` and `units/`, and both the model and the delegates can import `tree/`.

### 3. Partial spans are painted with `QTextLayout`

`delegates/value.py` gains a formatted-text paint path:

1. Let the style draw background, selection and decoration with an empty text.
2. Lay out the text with `QTextLayout`, no wrap, and apply a `QTextCharFormat` per span.
3. Use the null foreground for `MUTED` spans; use the selection foreground when selected and the validation foreground when a severity exists.
4. Draw the layout in the text rectangle, reusing the view's elision rule.

Values without spans keep the existing `super().paint` path. Elision clamps spans to the visible text. RTL and font metrics come from the option's font.

Why not HTML or `QTextDocument`: heavier per-cell work, harder to preserve selection and row height, and prone to elision differences. `QTextLayout` gives precise run control and is testable offscreen.

### 4. Muted style comes from the null type style

Whole-value muting applies the null `TypeStyle` foreground and italic. Partial spans apply only the null foreground and keep the base type's font attributes. If the active theme has no null foreground, muted text uses `palette.base_fg`.

No new palette key is introduced. The alternative, a dedicated `muted_fg`, is cleaner conceptually but expands the theme schema and the user chose the null style explicitly.

Precedence: selected row → selection foreground for all runs; validation → validation foreground and badge; otherwise muted.

### 5. Empty containers are a whole-value subtype

The classifier returns `EMPTY_ARRAY` or `EMPTY_OBJECT` for zero children. The formatter returns `[]` or `{}` and a whole-value mute span. Non-empty containers keep the count metadata and preview.

This also aligns `display_role_value`, which already returns `[]`/`{}` for containers, with the delegate.

### 6. Target catalog is data, execution is a controller

Add `tree_actions/subtypes.py` with a `SubtypeTarget` descriptor: stable id, label, state/action kind, applicability, current-state predicate and ordering. Keep mutation out of the descriptor: a `documents/states/editing/subtype_controller.py` (or an extension of the inline controller) builds the `QMenu` and executes the chosen target through the tab's gateway.

`build_targets(items)` returns the intersection of applicable descriptors for a homogeneous selection and marks a state as checked only when every selected row matches it. The context-menu `Subtype` submenu and `Alt+T` both call the same builder.

Why a `QMenu` rather than the type `QComboBox`: the target list is flat, stateful and can be long (18 fractions), and the same builder must drive a context submenu. A `QMenu` supports checkable actions, bold fonts and annotations directly.

Why keep descriptors in `tree_actions/`: they are shared by keyboard and context-menu paths and are not part of the tree data model.

### 7. Mutations use the existing gateway and one macro per action

- Value-only targets (negate, zero, round, fractions, empty, false, date/time/datetime flags, binary facets, raw re-encode) go through the same value-edit path as an editor commit, so coercion and undo are preserved.
- Null uses the existing type-change command.
- Clear needs a new `push_clear_children` command and a `DiffApplier` branch because it keeps the container type and removes children. The alternative, setting the value to a new empty container, does not remove children in the current model.
- A multi-row action runs inside `QUndoStack.beginMacro("Subtype: <label>")` / `endMacro`, producing one undo step.
- Applicability is validated before the macro starts so a partial failure cannot leave half the selection changed.
- Lossy null and clear ask for confirmation before any command is constructed; one prompt covers the batch.

### 8. Binary is one `bytes` type with derived facets

Replace the six binary `JsonType` members with `BYTES`. Add `BinaryContent { BYTES, ZLIB, GZIP }` and `BinaryEncoding { BASE64, URLSAFE }`.

`tree/codecs/bytes_codec.py` becomes the single binary seam:

- strict/canonical base64 candidate detection (unchanged);
- content detection: zlib, then gzip, else raw;
- encoding detection from the alphabet;
- `decode_bytes(text, content, encoding)` and `encode_bytes(raw, content, encoding)`;
- normalisation and canonical checks.

`parse_json_type` returns `BYTES` for every binary candidate. The classifier derives content and encoding from the value. Explicit pinning to `BYTES` still bypasses inference.

The hex editor and Attach/Save actions call the codec with the derived facets. Commit re-encodes with the current facets. Raw re-encode UTF-8-encodes the current text and stores it as base64 `BYTES` content, which makes the value decodable.

Theme migration: built-in YAML and `themes/_defaults.py` use one `bytes` key. `themes/loader.py` accepts the five legacy keys as aliases for `bytes` with a warning for one release, so user themes do not break silently. The alternative, hard rejection, is simpler but hostile to existing theme files.

### 9. Percent fractions use a fixed catalog and two-decimal assignment

Add a constant catalog of 18 fractions with glyph, exact value, featured-bold flag and `half`/`quarter`/`eighth` annotations.

Assignment rules:

- denominators 2, 4, 5, 8 and 10 terminate in decimal and are stored exactly;
- denominators 3, 6, 7 and 9 repeat and are rounded to two decimal places of percentage (`1/3 → 0.3333`, `1/6 → 0.1667`, `1/7 → 0.1429`, `1/9 → 0.1111`);
- the display formatter is unchanged, so an assigned `1/3` shows `33.33%`, while an exact `1/3` loaded from a file still shows `33.3333%`.

Close detection uses `abs(value - fraction) < 1/100`; the catalog spacing is greater than `1/100`, so the nearest match is unique. Exact and close fractions stay in the percent style. The menu checks the matching entry and annotates a close match as `percent ~1/3`.

Inverse is `1 - value` and is offered only for `0 <= value <= 1`.

### 10. Datetime classification and targets are wall-clock flags

The classifier parses the value through the existing `core/datetime_parsing` helpers. Midnight means hour, minute, second, microsecond and nanosecond are all zero; fractional seconds are not midnight.

Partition:

| time | offset | subtype | muted span |
|:---|:---|:---|:---|
| non-midnight | zero | `dt+utc_timezone` | offset only |
| non-midnight | non-zero | `dt+timezone` | offset only |
| midnight | non-zero | `dt+midnight_tz` | `T00:00:00` |
| midnight | zero | `dt+utc_midnight` | `T` to end |

A naive datetime at midnight mutes `T00:00:00`; a non-midnight UTC datetime is not muted.

Targets are wall-clock flags and preserve the date:

- `Midnight` sets the time to zero and keeps the offset.
- `UTC timezone` replaces the offset with `+00:00` without converting the wall-clock time.
- `Midnight UTC` sets both.

The existing text shapes are preserved: naive `YYYY-MM-DD HH:MM:SS`, zoned `...+HH:MM`, UTC `...Z`.

### 11. Multi-select family resolver

`family_for(json_type)` returns exactly one of `integer`, `float`, `percent`, `text`, `date`, `time`, `datetime` or `bytes`, or `None` for affix numbers, raw numerics, booleans, null, arrays and objects.

- Shared targets require the same family for every selected row.
- Null is the only cross-family target for leaves.
- A container may be nulled only when selected alone.
- Clear accepts any mix of arrays and objects, but no leaves.
- A checkmark appears only when every selected row matches the target.

Booleans are not a multi-select family; `False` is a single-row target. Affix numbers are excluded entirely.

### 12. Guards and presentation

- The subtype menu is absent for the root, read-only rows, open inline editors and rows with no applicable target.
- `Alt+T` does not move the current cell.
- The context `Subtype` submenu appears after the Paste group and only on name/value cells; the type-cell context menu keeps its existing type-selector behavior.
- Clear is disabled when every selected container is empty.
- Null and Clear confirm once when children would be lost.
- An undecodable bytes value offers only `Raw re-encode` and `Null`.
- Validation runs after every mutation through the existing validation controller.

### 13. Testing strategy

- Table-driven classifier tests for every family, including datetime partitions and percent exact/close.
- Span tests for round floats, offsets, midnight blocks, empty containers and selection/validation precedence.
- Target-catalog tests per type: applicable set, checked state, disabled state, ordering.
- Integration tests for `Alt+T`, the context submenu, multi-select macros, lossy confirmation and undo.
- Binary facet tests derived from the existing fixture corpus, plus raw re-encode.
- Theme tests for the single `bytes` key and legacy aliases.
- Full `make gate` per milestone.

## Risks / Trade-offs

- **[Span painting is subtle]** Selection, elision and RTL can regress → Keep the no-span path untouched, add offscreen paint tests, and clamp spans on elision.
- **[Binary inference can be ambiguous]** A raw payload that happens to decompress is classified as compressed → Keep the zlib → gzip → raw order, keep the fixture corpus, and offer raw re-encode for undecodable values.
- **[Removing five JsonType members is breaking]** Internal callers, themes and tests reference them → Grep and update every call site; keep loader aliases for user themes; split the refactor into its own milestone.
- **[Clear has no existing undo command]** Children removal must replay correctly → Add a dedicated command and a `DiffApplier` branch, with undo tests.
- **[Multi-select macros can leave partial state]** A failure after the first command would split the selection → Pre-validate applicability and parent/child constraints before starting the macro.
- **[Percent rounding loses exactness for 3/6/7/9]** The stored value is a two-decimal approximation → Document it in the subtype name (`percent ~1/3`) and keep exact fractions for terminating denominators.
- **[The flat fraction menu is long]** 18 entries plus other targets → Use glyphs, bold and annotations; the user chose a flat list.
- **[Test count churn]** The baseline is 2012 and binary tests change shape → Land milestones separately and re-run the gate after each.

## Migration Plan

1. Land `fix-type-menu-commit` first as its own change and commit.
2. M1 binary facets: type enum, codec, inference, editors, themes, tests.
3. M2 shared formatter and classifier.
4. M3 whole-value muting, including empty containers.
5. M4 partial-span painting.
6. M5 target catalog, `Alt+T`, context submenu, multi-select and lossy guards.
7. Sync and archive the specs after the final milestone.

There is no on-disk migration: existing base64 strings infer the same content and encoding, and all mutations remain ordinary value or type edits. Roll back per milestone; the binary refactor is the only milestone that is not independently revertible after M2 depends on it.

## Open Questions

- Exact ordering of targets inside each type's flat menu (deferrable; the spec fixes membership, not order).
- Final wording of the null and clear confirmation dialogs.
- How long to keep the legacy binary theme-key aliases before removing them.

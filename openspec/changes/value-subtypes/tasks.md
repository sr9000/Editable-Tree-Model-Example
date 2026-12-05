# Tasks

## 1. Binary facets: one bytes type

- [x] 1.1 Add `BinaryContent` and `BinaryEncoding`, keep a single `JsonType.BYTES`, and remove the five extra binary members; verify `rg "BYTES_URL|ZLIB_URL|GZIP_URL|JsonType\.ZLIB|JsonType\.GZIP"` leaves only intentional migration references and the type tests pass
- [x] 1.2 Refactor `tree/codecs/bytes_codec.py` to detect content as zlib, then gzip, then raw, and encoding as base64 or urlsafe; verify the codec tests cover all six combinations
- [x] 1.3 Update inference, coercion, editors, Attach/Save, status hints and the decoded preview to use the derived facets; verify the binary fixture corpus passes with the updated expectations
- [x] 1.4 Migrate `themes/_defaults.py` and the built-in YAML files to one `bytes` key and remove the five binary keys; verify the theme registry and theme-switching tests pass
- [x] 1.5 Add one-release loader aliases for the legacy binary keys and warn when they are used; verify a theme containing `zlib` still loads as `bytes` and logs the warning
- [x] 1.6 Update the `binary-data-types` spec expectations, the README binary section and `agents/repo-map.md`; verify the documented commands and types match the code

## 2. Shared formatter and subtype classifier

- [x] 2.1 Create the pure `FormattedValue(text, spans)` formatter in `tree/formatting/` and move the non-Qt formatting logic there; verify the existing formatting and value-delegate tests still pass through the new seam
- [x] 2.2 Replace `display_role_value` and the delegate's text source with the shared formatter; verify the model `DisplayRole`, delegate text and container metadata agree in tests
- [x] 2.3 Add `tree/subtypes.py` with the pure classifier for whole-value, round-float, datetime, percent and container subtypes; verify a table-driven test covers every family and edge case
- [x] 2.4 Implement the datetime partition and the `1/100` percent-close lookup in the classifier; verify the four datetime cases, fractional-second rejection and `33% → percent ~1/3`

## 3. Whole-value muting

- [x] 3.1 Render `[]` and `{}` for empty containers and attach a whole-value mute span; verify empty and non-empty container display tests pass
- [x] 3.2 Apply the null foreground plus italic to null, empty text, zero integer, zero float, false and zero percent, and fall back to the palette base foreground when the theme has no null foreground; verify the paint tests for each case
- [x] 3.3 Apply selection and validation precedence so selected rows unmute and validation foreground/badge win; verify the precedence tests
- [x] 3.4 Exclude whitespace-only strings, zero affix numbers and raw numeric values from whole-value muting; verify the exclusion tests
- [x] 3.5 Document the muted catalog and empty-container literals in the README value-display section; verify the documented examples match the rendered values

## 4. Partial-span muting

- [x] 4.1 Add the `QTextLayout` paint path for `FormattedValue` spans while preserving the no-span style paint path; verify the existing paint, size and selection tests pass
- [x] 4.2 Mute only the trailing `.0` for positive, negative and exponent round floats, and mute the whole value for zero floats; verify the span tests
- [x] 4.3 Mute offsets, `T00:00:00`, the UTC-midnight span and naive midnight according to the partition; verify the datetime span tests
- [x] 4.4 Handle elision, selection, validation and RTL for span painting without drifting from the plain-text width; verify the elision and selection tests
- [x] 4.5 Verify no date or percent text format changed by comparing representative displayed strings before and after the formatter move

## 5. Target catalog, mutations and Alt+T

- [x] 5.1 Add the `SubtypeTarget` descriptor catalog with labels, state/action kind, applicability, current-state predicate and ordering; verify per-type catalog tests
- [x] 5.2 Execute targets through the existing gateway and one `QUndoStack` macro per multi-row action; verify single-row, multi-row and undo tests
- [x] 5.3 Add the Clear command and `DiffApplier` replay, plus null/clear confirmation and the empty-container disabled state; verify clear undo, lossy confirmation and no-partial-change tests
- [x] 5.4 Bind `Alt+T` to a subtype controller that does not move the current cell and guards read-only rows, open editors, the root and no-target rows; verify the shortcut and guard tests
- [x] 5.5 Add the 18-fraction catalog, featured bold set, half/quarter/eighth annotations, two-decimal assignment and `1-x` inverse; verify the percent target and menu tests
- [x] 5.6 Add the date, time and wall-clock datetime targets; verify leap-day invalidation and the four datetime partition adjustments
- [x] 5.7 Add bytes content/encoding targets and the raw re-encode fallback; verify decoded-byte preservation and the `hello → aGVsbG8=` case
- [x] 5.8 Add the multi-select family resolver and all-match checkmarks, including the null leaves-across-families and single-container exceptions; verify the family matrix tests
- [x] 5.9 Document `Alt+T`, the target catalog and the menu state rules in the README shortcut section; verify each documented shortcut and example

## 6. Right-click Subtype submenu

- [x] 6.1 Add the `Subtype` submenu after the Paste group for editable name and value cells; verify its placement and absence on read-only rows
- [x] 6.2 Reuse the same target builder, guards and multi-select behavior as `Alt+T`; verify the context-menu target tests match the keyboard tests
- [x] 6.3 Update the README context-menu section; verify the documented placement and actions

## 7. Integration

- [ ] 7.1 Run the targeted suites for binary facets, formatting, painting, targets, undo, multi-select and context menus; verify they pass on Python 3.14 with `QT_QPA_PLATFORM=offscreen`
- [ ] 7.2 Run `timeout 1200 make gate` and verify lint, reflection checks, isolation checks and the full suite pass
- [ ] 7.3 Smoke the demo document with every family: muted defaults, empty containers, round floats, zoned datetimes, percent fractions, bytes facets, `Alt+T`, the context submenu, multi-select and undo
- [ ] 7.4 Update `READ_AFTER_COMPACT.md`, `agents/repo-map.md`, `agents/pros-n-cons.md` and `agents/todo-n-fixme.md` for the new type and subtype model; verify no stale six-binary-type references remain

## Workflow follow-up

- Sync the delta specs and archive the change after review and a green gate.
- Verify the archived result and the final suite count.

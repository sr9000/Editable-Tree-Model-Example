# Design

## Context

See `proposal.md` for motivation and the delta spec for required behavior.

Current state that shapes the approach:

- `tree/subtypes.py::classify_subtype` already returns the `ValueSubtype` used by
  `tree/formatting/value_view.py` for muting and spans. It is pure and never
  persisted.
- `tree/model_roles.py::display_role_value` renders column 1 as
  `str(item.data(1))`, which is the `JsonType` value; `display_role_value` for
  column 2 already calls the shared formatter.
- `delegates/type_delegate.py::initStyleOption` calls
  `super().initStyleOption`, so the Type cell text comes from the model
  `DisplayRole`. Its combo uses `canonical_type(item.json_type)` and commits
  through the `EditRole`, which still carries the `JsonType`.
- `documents/states/editing/subtype_controller.py::populate_menu` marks every
  checkable option with `QAction.setCheckable(True)` and `setChecked(...)`,
  which Qt renders as checkboxes.
- `delegates/value.py::_paint_spanned_value` lays out elided text with
  `QTextLayout` inside `SE_ItemViewItemText` and draws at `text_rect.left()`
  with manual vertical centring. The native `CE_ItemViewItem` path uses the
  style's own text rect and baseline, so spanned cells can drift by a pixel or
  more.

## Goals / Non-Goals

**Goals:**

- One subtype classification feeds both value styling and the Type-column label.
- Negative numerics and time midnight/noon become first-class named subtypes.
- Percent fraction labels use unicode glyphs, with honest exact/approximate
  semantics for values JSON can and cannot represent.
- Empty text shows the real value, `""`.
- State targets read as a single choice, with actions visibly separate.
- Spanned values occupy exactly the same text geometry as native-painted values.

**Non-Goals:**

- Removing the existing `EMPTY_*` / `WS_*` pseudo `JsonType` members.
- Adding a subtype column, persisting a subtype, or changing the save format.
- Changing the type combo contents, icons, or commit path.
- Renaming family labels such as `dt+timezone`.

## Decisions

### 1. One pure subtype-label function, next to the classifier

Add `type_label(subtype, json_type, value, child_count)` to `tree/subtypes.py`.
It returns `str | None`; `None` means "use the family label". It reuses
`match_percent_fraction` for fraction glyphs and `detect_binary_facets` for
bytes content/encoding.

The classifier gains two subtype families:

- **Negative numerics**: `NEGATIVE_INTEGER` (`-4`), `NEGATIVE_FLOAT` (`-3.5`)
  and `NEGATIVE_ROUND` (`-42.0`, `-1.0e6`). The first two keep the normal
  style; `NEGATIVE_ROUND` joins the span path and mutes only `.0`.
- **Time**: `TIME_MIDNIGHT` (hour, minute, second and sub-second all zero) and
  `TIME_NOON` (hour 12, every other component zero). `TIME_MIDNIGHT` joins the
  whole-value mute set; `TIME_NOON` stays normal. Fractional seconds disqualify
  both. The classification is precision-agnostic, so `00:00` and
  `00:00:00.000000000` classify alike.

Percent matching changes in the same module:

- `FractionSpec` gains a unicode `type_glyph` (`½`, `⅓`, `⅝`, ...); the existing
  ASCII `glyph` stays the menu label.
- Only terminating fractions (`FractionSpec.exact`, denominators 2, 4, 5, 8 and
  10) can be exact. Repeating fractions (3, 6, 7, 9) are always a close
  interpretation: JSON and YAML use finite decimals, and assigning `1/3` from
  the menu stores `0.3333`, so no exact `1/3` assignment exists.
- The close window becomes inclusive (`<= 1/100`), so `0.51` is close to `½`.

Label map:

| Subtype | Type-column label |
|:---|:---|
| `EMPTY_TEXT` | `empty string` / `empty multiline` |
| `EMPTY_ARRAY` / `EMPTY_OBJECT` | `empty array` / `empty object` |
| `ZERO_INTEGER` / `ZERO_FLOAT` / `ZERO_PERCENT` | `zero integer` / `zero float` / `zero percent` |
| `FALSE` | `false boolean` |
| `NEGATIVE_INTEGER` / `NEGATIVE_FLOAT` / `NEGATIVE_ROUND` | `negative integer` / `negative float` / `negative round` |
| `ROUND_FLOAT` | `round float` |
| `TIME_MIDNIGHT` / `TIME_NOON` | `midnight time` / `noontime` |
| `PERCENT_EXACT` / `PERCENT_CLOSE` | `percent ½` / `percent ~⅓` |
| `DT_NAIVE_MIDNIGHT` | `midnight date` |
| `DT_TIMEZONE` | `dt+timezone` (same as family), with no muted span |
| `DT_UTC_TIMEZONE` | `dt+utc_timezone` for the zoned family; family `datetime utc` for the UTC family |
| `DT_MIDNIGHT_TZ` | `dt+midnight_tz` |
| `DT_UTC_MIDNIGHT` | `dt+utc_midnight` for the zoned family; `midnight utc` for the UTC family |
| `DT_PLAIN` | `None` (family `datetime`) |
| `BYTES` | `bytes`, `zlib`, `gzip`, `bytes (url)`, `zlib (url)` or `gzip (url)` from facets |
| `OTHER`, `NULL`, `PERCENT` | `None` (family label) |

The bytes labels deliberately reuse the legacy display names, but they are
**labels only**: the type selector still offers one `bytes`, `JSON_TYPE_ROLE`
still carries `JsonType.BYTES`, and nothing new is persisted.

Datetime spans follow the classification: `dt+timezone` has **no** muted span
because a non-zero offset carries real information; `dt+utc_timezone` mutes only
the redundant `+00:00`; `dt+midnight_tz` mutes `T00:00:00`; `dt+utc_midnight`
and `midnight utc` mute `T` to the end; `midnight date` mutes the midnight
component (` 00:00:00` for the naive space separator). `DT_TIMEZONE` leaves the
span set; the others keep their existing spans.

Why one function rather than a separate presentation module: the label is a
property of the same classification that drives styling, and `tree/` already
owns the pure subtype vocabulary. The alternative, a delegate-only label,
would recreate the model/delegate divergence fixed when the formatter was
centralised.

### 2. Type-column label is a model `DisplayRole`, not an editor change

`display_role_value` renders column 1 as
`type_label(...) or str(item.data(1))`. `edit_role_value` and the `EditRole`
path keep returning the `JsonType`, so the combo still opens on the real type
and commits normally. The icon decoration continues to use `item.json_type`.

Why the model layer: the type delegate already paints `DisplayRole`, and the
proxy filter also matches `DisplayRole`, so the label is consistent everywhere
for free. Painting the label only in the delegate would leave the model and
filter blind to it.

### 3. Empty text is a two-character literal

In `value_view._render`, `EMPTY_FAMILY` returns `'""'` instead of `"<empty>"`.
The subtype remains `EMPTY_TEXT` and the whole-value mute span still covers the
literal. Whitespace-only values keep their existing escape preview.

### 4. State targets use an exclusive action group

`populate_menu` creates one `QActionGroup(menu)` with `setExclusive(True)` and
adds every `option.checkable` action to it. Qt classifies checkable actions in
an exclusive group with `QStyleOptionMenuItem::Exclusive`, so standard styles
draw a radio indicator. `option.checkable == False` actions (`Negate`,
`Inverse`, `Round negative`) are not added to the group and stay plain.

On a multi-selection with disagreement, every `checked` flag is `False`; an
exclusive group with no checked action renders no selection.

Fallback: a single `_supports_exclusive_indicator(style)` probe renders a tiny
probe menu with one exclusive checked action and one unchecked action and
compares their indicator pixels. If the style draws no indicator, labels are
built as `✔ <label>` for the current state and no action is checkable. The
probe runs once per style and its result is cached. This keeps the `✔` form a
real fallback rather than a comment.

### 5. Span painting reuses the style's text geometry

`_paint_spanned_value` keeps using `SE_ItemViewItemText`, but positions the
layout the way the style does:

- derive the aligned text rectangle with `QStyle.alignedRect` using
  `option.direction` and `option.displayAlignment`;
- use `QFontMetricsF` and `QTextLine.ascent()` to place the baseline at the
  same offset as a native single-line draw;
- never add an extra horizontal inset beyond the sub-element rect;
- mirror the aligned rect for RTL.

The plain, no-span path remains `super().paint`; only spanned cells change.
Elision still runs before layout and clamps spans to the visible prefix.

Why not render spans through `QTextDocument` or HTML: heavier, changes elision
and row height, and makes selection/validation precedence harder to keep.

### 6. Empty literal applies to both empty text shapes

`EMPTY_STRING` and `EMPTY_MULTILINE` both render `""`. Their Type-column labels
remain `empty string` and `empty multiline`, because those are the pseudo-type
names users already see and the type combo still edits them as text.

### 7. Numeric type changes convert and stay finite-decimal

`coerce_value_for_type` already receives `old_type`, so the `PERCENT`, `INTEGER`
and `FLOAT` branches can convert instead of falling back to a stub:

| Source → target | Rule | Example |
|:---|:---|:---|
| integer → percent | divide by 100 | `3 → 0.03` (shows `3%`) |
| percent → integer | multiply by 100, truncate toward zero | `0.03 → 3`; `0.3333 → 33` |
| float → percent | keep the value | `1.2 → 1.2` (shows `120%`) |
| percent → float | keep the value | `1.2 → 1.2` |

The asymmetry is deliberate: an integer is a count of percentage points, while a
float is a ratio. Sign and values outside `0..100%` survive the conversion;
`0..100%` is an editor input convention, not a storage restriction. The
non-strict type-change path uses these rules, while strict value editing keeps
its normal validation.

`would_drop_fraction_on_type_change` must scale a percent source by 100 before
testing the denominator: `3% → integer` is lossless (`0.03 * 100 == 3`), while
`33.33% → integer` warns because `0.3333 * 100` is not an integer.

Percent values are finite decimals. `QMpqSpinBox` currently finalises any
`safe_mpq_from_text` result, and that parser accepts `a/b`, so `1/3` can reach
the value today. Add an editor-level `allow_fraction` flag (false for FLOAT and
PERCENT) that rejects `/` in the validator and finaliser; leave
`safe_mpq_from_text` unchanged for other callers. This makes the decimal-only
invariant real without changing parsing elsewhere.

String sources are the deliberate exception. `parse_mpq("1/3")` returns an exact
`mpq(1,3)`, so the FLOAT and PERCENT type-change branches must normalise a
non-terminating rational through Python float precision:
`mpq(str(float(q)))`. Detect it by reducing the denominator to factors of 2 and
5; if any other factor remains, round. Terminating rationals (`1/8 → 0.125`)
stay exact. If `float(q)` is not finite (overflow/underflow), keep the existing
raw-numeric or reject path rather than storing infinity. The editor still
rejects `a/b`; only string type-change coercion accepts it.

A converted value can exceed the editor's normal `0..100` percentage range
(`1.2` float → `120%`). The percent editor SHALL derive its range from the
current value (`min ≤ value*100 ≤ max`) so opening the cell does not clamp it to
`100`; normal entry still defaults to `0..100`.

### 8. Preview keeps values honest; editors keep them exact

**Float preview.** Keep `format_default` → `mpq_serialization` for `FLOAT`. For a
finite decimal this renderer already prints every stored digit, and exact
exponent notation (`1.0E+6`, `1E-20`) is allowed. Do not apply `:g` or any fixed
precision to floats. A non-terminating internal `mpq` is outside the user value
model (string rationals round, editors reject `a/b`, menu targets store finite
decimals); if one exists, the renderer's 8-byte float fallback is accepted.

**Percent preview.** Replace `f"{float(q * 100):g}%"` with exact-arithmetic
formatting of `p = q * 100`:

- `abs(p) >= 1`: round to two decimals (`ROUND_HALF_UP`), then strip trailing
  zeros and a trailing dot — `50 → 50%`, `33.3333 → 33.33%`, `123.456789 →
  123.46%`, `50.5 → 50.5%`.
- `abs(p) < 1`: render the full stored decimal in plain notation, no rounding
  and no exponent — `0.5 → 0.5%`, `0.0123456789 → 0.0123456789%`,
  `0.0000123 → 0.0000123%`.
- Zero renders `0%`; the threshold uses the absolute value, so `-0.5%` keeps its
  full fraction.

Why exact arithmetic: `float(q * 100)` both drifts and forces significant-digit
formatting; rounding the `mpq`/`Decimal` keeps the two-decimal tier predictable.

**Editors.** The editor path never uses the preview formatter. `QMpqSpinBox`
continues to render `mpq_serialization` at full finite precision; the percent
editor multiplies by 100 and shows every stored digit (`12.3456789%`), while
the preview may show `12.35%`. This divergence is deliberate: preview is for
scanning, editing is for exact entry. The out-of-range range rule from Decision
7 keeps `120%` editable.

## Risks / Trade-offs

- **[Type-column labels change existing display tests and search text]** → Update
  the model/display tests and add filter tests for a subtype label; keep family
  labels unchanged for ordinary values.
- **[Radio indicators differ by style]** → Use an exclusive group and a cached
  probe with the `✔` fallback; test both branches by forcing the probe result.
- **[Span geometry can regress elision or RTL]** → Add image-based ink-bound
  comparisons for plain vs spanned cells, plus the existing elision tests.
- **[`""` is also the literal representation of a two-quote string]** → Accept
  it; such a string is rare, and the Type column still distinguishes it. The
  empty case is the one users need to read at a glance.
- **[Bytes label construction duplicates facet detection]** → Reuse
  `detect_binary_facets`; do not infer facets independently in the label code.
- **[Legacy-looking bytes labels could be mistaken for types]** → State in the
  docs and tests that `zlib (url)` and friends are derived labels; the selector
  and stored type remain one `bytes`.
- **[Repeating fractions are only interpretations]** → A finite decimal near
  `1/3` displays `~⅓`, never `⅓`. JSON, YAML and the editors only carry finite
  decimals; the menu stores `0.3333`.
- **[Numeric type conversion is asymmetric]** → Integer→percent divides by 100
  while float→percent keeps the value. This follows the type semantics (counts
  vs ratios); document it and pin every direction in tests.
- **[Type conversion changes existing stub behaviour]** → Tests that expect
  `stub_percent()` for out-of-range conversions must be updated to the new
  values; strict value editing keeps its validation.
- **[Fraction-loss warning can misfire on percent→integer]** → Scale a percent
  source by 100 in `would_drop_fraction_on_type_change`, so `3%` is lossless and
  `33.33%` still warns.
- **[Rejecting `a/b` in the editor could leak into parsing]** → Put the
  restriction in `QMpqSpinBox`/`MpqValidator`, not in `safe_mpq_from_text`, so
  YAML/affix parsing keeps working.
- **[String rationals can exceed float range]** → Round through `float` only
  when it is finite; otherwise keep the raw-numeric/reject path.
- **[Editor and type-change paths differ on rational text]** → Editors reject
  `a/b`; string type changes accept it with float rounding. Pin both behaviours
  in tests so the distinction is deliberate.
- **[Out-of-range percent values could be clamped on edit]** → Derive the
  editor range from the current value so `120%` opens as `120` and commits
  unchanged.
- **[`dt+timezone` no longer mutes]** → A non-zero offset is meaningful, so the
  whole zoned value paints normally. Span and paint tests must move the muted
  case to `+00:00` (`dt+utc_timezone`) and the midnight cases.
- **[Inclusive window pulls `51%` toward `½`]** → The spec makes the boundary
  explicit; tests pin both `0.51` (close) and `0.52` (outside).
- **[Tiny percentages below `1%` produce long previews]** → That is the requested
  full-fraction behaviour; cap only by the cell width/elision, not by rounding.
- **[Percent preview and editor now differ by design]** → Pin both in tests so a
  future change does not "simplify" the editor back to the preview format.
- **[Existing percent format tests expect `33.3333%`]** → Update them to the new
  `33.33%` preview while keeping `50%` and `0%` unchanged.

## Migration Plan

No persistence or schema migration. Land in four milestones: classification
(negative numeric, time, percent exactness), numeric model (type conversion and
decimal-only editors), presentation model (empty literal, subtype labels, Type
column), and menu/paint refinement (radio group, span geometry). The conversion
rules change what an existing type-change action produces, but no on-disk state
is touched; roll back per milestone.

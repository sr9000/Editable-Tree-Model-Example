# Proposal

## Why

The derived subtype model is only half surfaced. The Type column still shows the
bare family (`float`, `percent`, `bytes`), so a row whose value is muted or
partially muted gives no clue *why*; meanwhile empty text renders as the
placeholder `<empty>` rather than the value the user actually holds. The state
menu also uses checkboxes even though only one state target can be current, and
the span-paint path shifts partially muted cells by a small margin. A subtype
should be one display concept: a named interpretation that controls both the
value styling and the Type column label.

## What Changes

- Render empty text as `""` (both `empty string` and `empty multiline`) instead
  of `<empty>`.
- Present state targets in `Alt+T` and the context `Subtype` submenu as **radio
  buttons** inside one exclusive group; keep action targets (`Negate`,
  `Inverse`, `Round negative`) as plain, uncheckable entries. If the active
  platform style cannot render radio indicators, fall back to bare labels with
  a leading `✔` on the current state.
- Add the missing numeric and time subtypes: `negative integer`, `negative
  float`, `negative round`, `midnight time` and `noontime`. Negative integers and
  negative non-round floats keep the normal style; `negative round` mutes only
  `.0`; `midnight time` uses the whole-value null style; `noontime` stays normal.
- Give every derived subtype an optional **display name**, and show that name in
  the Type column when it exists. Names include `round float`, `empty array`,
  `percent ½`, `zlib (url)`, `midnight date`, `dt+utc_midnight` and
  `midnight utc`; ordinary values keep the family label. Type editing, the type
  combo and `JSON_TYPE_ROLE` stay backed by the real `JsonType`; the subtype is
  presentation-only.
- Label fractions with unicode glyphs (`½`, `⅓`, `⅝`). Only terminating catalog
  fractions are exact; repeating fractions (denominators 3, 6, 7 and 9) are
  always approximate because JSON and YAML only carry finite decimals. A
  `1/100th` match is inclusive, so `51%` is `percent ~½` while `50%` is
  `percent ½`.
- Make the decimal-only invariant real: the FLOAT and PERCENT editors accept
  decimal or scientific text only and reject rational `a/b` input. Type-changing
  a string such as `"1/3"` may parse the rational, but it is rounded through
  Python float precision, so `1/3` and other infinite-decimal rationals exist
  only as interpretations of finite decimal approximations.
- Convert numeric values on type change instead of resetting them:
  integer→percent divides by 100 (`3 → 3%`), percent→integer multiplies by 100
  (`3% → 3`), and float↔percent keeps the value (`1.2 ↔ 120%`). Sign and values
  outside `0..100%` are preserved, and a converted out-of-range value stays
  editable.
- Stop trimming numeric fractions. A float preview keeps every stored digit
  (exact exponent notation is allowed). A percent preview shows at most two
  decimal places when the absolute percentage is at least `1%`, and the full
  stored fraction below `1%`. The FLOAT and PERCENT editors always show the full
  stored value, never the shortened preview.
- Label derived bytes facets with the established display names `bytes`,
  `zlib`, `gzip`, `bytes (url)`, `zlib (url)` and `gzip (url)`. These are
  presentation labels only; the stored type is still one `bytes`.
- Keep meaningful non-zero datetime offsets unmuted: `dt+timezone` paints
  normally, while `dt+utc_timezone` mutes the redundant `+00:00`, the midnight
  subtypes mute `T00:00:00`, and the UTC-midnight subtypes mute `T` to the end.
- Fix the `QTextLayout` span-paint path so partially muted values use the same
  text rectangle, horizontal inset and vertical baseline as natively painted
  value cells.
- Keep subtypes derived and unpersisted. No new `JsonType` members and no
  on-disk format change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `value-subtypes`: empty-text literal, subtype display names in the Type
  column, radio-style state menu, span-paint metric parity, and finite-decimal
  percent input.
- `tree-type-actions`: numeric values convert when the row's type changes
  between integer, float and percent.

## Impact

- Presentation: `tree/subtypes.py`, `tree/formatting/value_view.py`,
  `tree/model_roles.py`, `delegates/value.py`, `delegates/type_delegate.py`.
- Interaction and coercion: `documents/states/editing/subtype_controller.py`,
  `tree/item_coercion.py`, `editors/factory.py`,
  `editors/inline/mpq_spinbox/`.
- Docs and tests: README value-display, type-column and numeric-editing
  sections, classifier, formatter, coercion and editor tests, model
  `DisplayRole` tests, menu tests, paint/geometry tests.
- No persistence, serialization or type-enum change.

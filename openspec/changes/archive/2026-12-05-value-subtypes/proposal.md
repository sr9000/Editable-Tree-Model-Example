# Proposal

## Why

Values carry meaningful shapes — zero, negative, round, midnight, leap day, close fraction — and binary payloads carry content and encoding facets, but the interface exposes only flat types and flat colours. Trivial defaults look as loud as meaningful values, binary is split across six near-duplicate types, and there is no quick way to reach a value shape from the keyboard or the context menu.

## What Changes

- Introduce **derived value subtypes**: an interpretation of the current value, orthogonal to `JsonType`, computed from `(type, value)` and never persisted.
- Collapse binary into one `bytes` type with derived content `{bytes, zlib, gzip}` and encoding `{base64, urlsafe}`. **BREAKING** internal removal of the `zlib`, `gzip`, `bytes (url)`, `zlib (url)` and `gzip (url)` `JsonType` members and their theme keys.
- Mute whole-value defaults with the null style: null, empty text, empty array `[]`, empty object `{}`, zero integer, zero float, false, zero percent. Render empty containers as `[]` and `{}`.
- Mute partial spans with the null foreground: the trailing `.0` of a round float, datetime timezone offsets, and datetime midnight components.
- Add an `Alt+T` target-state menu and a right-click `Subtype` submenu. Choosing a target mutates the value through the existing undo pipeline; no subtype is stored.
- Target catalog: negate, zero, round, round-negative, inverse `1-x`, 18 fractions, empty, false, null, 1st / last / leap day, midnight / noon / zero sub-second, datetime midnight / UTC variants, bytes content / encoding / raw re-encode, and clear-container.
- Multi-select applies one compound undo; rows must share an underground, except null (leaves across families, one container alone). Percent and bytes are their own families; affix numbers are excluded.
- Add lossy guards: confirm null or clear when children would be dropped, and disable clear on already-empty containers.
- Update the binary inference corpus, theme definitions, and specs to the single-`bytes` model.

## Capabilities

### New Capabilities

- `value-subtypes`: subtype classification, muted presentation, empty-container display, target catalog, `Alt+T` and context-menu interaction, multi-select rules, and lossy guards.

### Modified Capabilities

- `binary-data-types`: one `bytes` type with derived content and encoding facets; detection, re-encoding, preview, status and UI requirements updated.
- `tree-type-actions`: `Alt+T` opens the target menu; `Shift+T` offers `bytes` once; the "other modified `t` combinations do nothing" scenario is replaced so `Alt+T` is no longer a no-op.

## Impact

- Type and inference: `tree/types.py`, `tree/item_coercion.py`, `tree/codecs/bytes_codec.py`, `io_formats/load.py`.
- Presentation: `delegates/value.py`, `delegates/formatting/value_formatting.py`, `tree/model_roles.py`, `themes/*`.
- Editors: `editors/factory.py`, `editors/windowed/*`.
- Interaction: `documents/controllers/navigation.py`, `documents/states/editing/*`, `tree_actions/context_menu.py`, `tree_actions/clipboard.py`.
- Undo: `undo/commands.py`, `undo/diff.py`, and the mutation gateway.
- Specs: `binary-data-types`, `tree-type-actions`, new `value-subtypes`.
- Tests: binary inference corpus, type-menu navigation, value-delegate painting, themes, undo, multi-select, and context-menu coverage.
- No on-disk format change: derived facets decode existing base64 payloads as before, and all mutations remain ordinary value or type edits.

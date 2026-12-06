# Proposal

## Why

The existing Switch Case feature can only produce identifier-shaped keys: separator-joined
(snake, kebab) or camel/Pascal. There is no way to produce keys whose words are separated by
spaces and cased as prose — `lowercase words`, `Sentence case`, `Title Case`, `UPPERCASE WORDS`.
Users who keep human-readable JSON keys must retype them by hand. Adding those four styles also
makes the ten-item submenu hard to scan, so the existing six entries need grouping at the same
time.

## What Changes

- Add four word-joined field-case styles to the `Switch Case` menus:
  - `lowercase words` — words joined by spaces, all lowercase
  - `Sentence case` — whole key treated as one sentence, first word capitalised
  - `Title Case` — every word capitalised
  - `UPPERCASE WORDS` — words joined by spaces, all uppercase
- Group the `Switch Case` submenu with separators:
  1. `snake_case`, `SNAKE_CASE_UPPER`
  2. `kebab-case`, `KEBAB-CASE-UPPER`
  3. `camelCase`, `PascalCase`
  4. the four new word styles
- When converting back, treat runs of whitespace as word boundaries for the identifier-shaped
  styles, so a key produced by a word style converts to snake/kebab/camel/Pascal.
- Join a word and a following number in camel/Pascal (`level-1` -> `level1`,
  `some level 2` -> `someLevel2`). This is deliberately lossy in reverse: `x1 123` -> `x1123`
  cannot be restored by tokenisation.
- Warn, without blocking, when a conversion is lossy. One invocation reports every affected key in
  a single warning, including recursive and document scopes; reversible conversions do not warn.
- Keep the existing entry points and their scope unchanged: Actions menu applies to the whole
  document; the context menu applies to the selection or recursively to selected containers.
- Keep the existing rename safety and undo behaviour: duplicate sibling names reject the whole
  operation, and one invocation is one undo step.

Not breaking for existing keys: no file format, schema, or shortcut changes. The only output
change is that the identifier-shaped styles now normalise keys that already contain whitespace
instead of leaving the spaces in place; that is required to convert word-style keys back.

## Capabilities

### New Capabilities

- `field-case-switching`: Converting object field names between naming styles, including the
  identifier-shaped styles already shipped and the four new space-separated word styles, across
  document, selection, and recursive scopes.

### Modified Capabilities

<!-- None: no existing spec covers field case switching. -->

## Impact

- `tree_actions/field_case.py` — style type, order/groups, labels, and rendering for the four new
  styles; Sentence case needs whole-key position context; `_tokenize` gains a
  whitespace-as-word-boundary mode for identifier styles.
- `tree_actions/context_menu.py` and `app/main_window.py` — build the submenu from groups and insert
  separators between them.
- `tests/test_field_case_actions.py` — coverage for each new style, grouping, round-trip conversion,
  and separator/duplicate edge cases.
- No data-format, dependency, or public API changes.

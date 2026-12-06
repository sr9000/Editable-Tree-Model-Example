# Design

## Context

See `proposal.md` — Why. The existing case-switching path is small and centralised:

- `tree_actions/field_case.py` owns the `FieldCase` union, the menu order, the labels, and
  `convert_field_name`, which tokenises a key and renders each segment.
- `tree_actions/structure.py` collects renames under the selected scope and calls
  `push_switch_field_case`; the duplicate-name preflight lives in
  `documents/states/editing/command_dispatcher.py`.
- `app/main_window.py` and `tree_actions/context_menu.py` each iterate `FIELD_CASE_GROUPS` to build
  their submenus.

`_tokenize` already splits camel/Pascal case boundaries and digit-to-uppercase transitions, keeps
Unicode letters, and treats `_` and `-` as word boundaries. For word styles it preserves other
separators (including spaces) verbatim; for identifier styles it treats whitespace as a word
boundary so word-style output can be converted back. `_render_segment` is called once per segment
and currently has no notion of position in the key.

## Goals / Non-Goals

**Goals:**

- Add the four word-joined styles without forking the tokeniser or the undo path.
- Make the ten-item menu scannable by grouping it in one place shared by both builders.
- Keep existing identifier-style output byte-for-byte unchanged for keys without whitespace;
  space-containing keys normalise deliberately as the round-trip fix.

**Non-Goals:**

- Value (column 2) casing; scope is object keys only.
- Locale-aware casing, smart-title small-word rules, or transliteration.
- A new undo command, persisted setting, or shortcut.
- Blocking a lossy conversion, or showing one warning dialog per affected key.

## Decisions

### Represent groups as the single source, derive the flat order

Add `FIELD_CASE_GROUPS: tuple[tuple[FieldCase, ...], ...]` and derive
`FIELD_CASE_ORDER = tuple(style for group in FIELD_CASE_GROUPS for style in group)`. Both menu
builders loop the groups and call `addSeparator()` between them. Alternatives: a sentinel value in
the flat tuple (leaks a fake style into typed code) or hardcoded separator indices in both builders
(two places to keep in sync). The grouped constant keeps validation, iteration, and the menu in one
place, and `FIELD_CASE_ORDER` keeps existing call sites working.

### Pass whole-key position to the renderer for Sentence case

`_render_segment` gains a keyword-only `first_segment: bool = True` (or equivalent) so the
sentence style can capitalise only the first word of the first segment. `convert_field_name` knows
the token index and sets it. Alternatives: post-process the rendered key (fragile once separators
are preserved and words are lower-cased), or give Sentence case a different tokenisation path
(duplicates logic). The flag is the smallest change that keeps one tokeniser and one renderer.

### Render word styles by joining token words with a space

- `words_lower`: `" ".join(words)`
- `words_upper`: `" ".join(words).upper()`
- `words_title`: `" ".join(word.capitalize() for word in words)`
- `words_sentence`: first word `capitalize()`, remaining words as already lower-cased;
  only when `first_segment` is true.

Because `_segment_words` already lower-cases every word, Title/Sentence lower the non-first
letters for free. `_`/`-` have already been removed by tokenisation, so re-joining with spaces
implements the boundary conversion. For word styles, hard separators are emitted by
`convert_field_name` between segments, so `.`, `:`, `/`, and space runs survive verbatim.

### Render identifier styles with whitespace as a word boundary

`_tokenize` gains a `spaces_as_boundaries` flag. Word styles keep spaces as hard separators (so
runs survive verbatim); identifier styles split on them, which is what lets `Some http field id`
become `some-http-field-id` or `someHttpFieldId`. Alternatives: pre-replacing spaces before
tokenising (obscures the two modes), or treating spaces as standard separators everywhere (breaks
the requirement to preserve existing space runs in word styles).

Digit boundaries are intentionally one-way. Camel/Pascal join a word and a following number
(`some level 2` -> `someLevel2`), while reverse conversion keeps trailing digits attached
(`someLevel2` -> `some_level2`). `x1 123` -> `x1123` is lossy and accepted.

### Detect lossy conversions by comparing tokenized words

A conversion is lossy when the source name and the rendered result tokenize to different word
lists. `level-1` -> `level1` (2 -> 1 words) and `x1 123` -> `x1123` (2 -> 1) are lossy;
`some_http_field` -> `someHttpField` (3 -> 3) and `http2Server` -> `http2-server` are not. The
existing tokenizer supplies both sides, so no second parser is needed.

### Return lossy renames to the UI and aggregate one warning

`switch_selection_case` and `switch_document_case` return a result carrying `changed` plus the
lossy renames; `__bool__` delegates to `changed` so existing callers keep working. The Actions and
context-menu layers show one non-blocking warning per invocation, listing every affected path.
Recursive and document scopes aggregate naturally because each is one invocation. The warning is
advisory: the renames still apply and remain undoable.

### Reuse the existing rename and undo path

`_collect_case_renames` and `push_switch_field_case` are style-agnostic; the new styles only need
entries in the union, order, and labels. Duplicate-sibling rejection, no-op filtering, and
single-command undo already apply and are covered by the spec's atomicity requirement.

## Risks / Trade-offs

- **Space-containing keys are legal but unusual.** `validated_child_name` only trims and checks
  duplicates, so renames succeed; no validation change is needed.
- **Identifier styles now consume spaces.** A key that already contains whitespace is normalised by
  snake/kebab/camel/Pascal instead of keeping the spaces. This is the intended round-trip fix and a
  deliberate, narrow output change.
- **Warnings are advisory.** A lossy join is still applied; the warning lists paths so the user can
  undo or rename manually. Common `level-1` -> `level1` joins will warn.
- **Collision converts to a silent no-op.** `foo_bar` and `foo bar` cannot both become
  `foo bar`; the whole batch is rejected, matching existing behaviour. No new warning is added in
  this change.
- **Sentence case on a leading digit** (`3d_model` → `3d model`) produces no visible capital
  because there is no leading letter. This is documented in the spec and matches
  `str.capitalize()`.
- **Label/style mismatch risk.** Labels are display-only strings; the internal ids stay stable so
  menu wiring and tests key off ids, not labels.

## Migration Plan

None. Behaviour is additive and in-memory per invocation; the round-trip fix changes output only
for keys that contain whitespace, and there are no persisted settings, file format changes, or
stored user data to migrate. Rolling back is reverting the change.

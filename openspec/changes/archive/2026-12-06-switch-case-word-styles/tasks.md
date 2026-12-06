# Tasks

## 1. Style model and rendering

- [x] 1.1 Add `words_lower`, `words_sentence`, `words_title`, and `words_upper` to `FieldCase`; add `FIELD_CASE_GROUPS` and derive `FIELD_CASE_ORDER` from it; add the four labels (`lowercase words`, `Sentence case`, `Title Case`, `UPPERCASE WORDS`). Verify by importing the module and asserting the flat order and labels match the spec's group order.
- [x] 1.2 Implement the four word-style render branches in `_render_segment`, and pass whole-key position from `convert_field_name` so `words_sentence` capitalises only the first segment's first word. Verify `convert_field_name("someHTTPField-id", ...)` yields `some http field id`, `Some http field id`, `Some Http Field Id`, and `SOME HTTP FIELD ID`.
- [x] 1.3 Add unit tests in `tests/test_field_case_actions.py` for all four styles, including `api.v1_field-name` under Sentence case and Title Case, `3d_model` under Sentence case, `state_of_the_art` under Title Case, and dot/space preservation. Verify with `QT_QPA_PLATFORM=offscreen uv run pytest tests/test_field_case_actions.py -q`.

## 2. Menu grouping

- [x] 2.1 Update `_setup_switch_case_actions_menu` in `app/main_window.py` to iterate `FIELD_CASE_GROUPS` and insert a separator between groups while keeping one `QAction` per style. Verify the Actions submenu has ten actions in four groups.
- [x] 2.2 Update `_add_switch_case_submenu` in `tree_actions/context_menu.py` the same way, so Switch Case and Switch Case (Recursive) share the grouping. Verify the context submenus have ten actions in four groups.
- [x] 2.3 Add or extend tests for the grouped menus in `tests/test_field_case_actions.py` and assert separator positions in both the Actions menu and the context menu. Verify with `QT_QPA_PLATFORM=offscreen uv run pytest tests/test_field_case_actions.py tests/test_root_context_actions.py -q`.

## 3. Scope, atomicity, and undo with the new styles

- [x] 3.1 Add tests covering the new styles across the three scopes: Actions-menu whole document, context-menu selection, and context-menu recursive selection, including an array whose elements must not be renamed. Verify with the focused pytest run from task 2.3.
- [x] 3.2 Add tests for duplicate-sibling rejection (`foo_bar` and `foo bar` to `lowercase words`), single-step undo of a multi-key conversion, and no undo entry when names are unchanged. Verify with the same focused pytest run; if any existing path fails, stop and report rather than weakening the assertion.

## 4. Integration

- [x] 4.1 Run the full gate with `timeout 1200 make gate` and verify it exits 0 with no new lint, isolation, or test failures. Investigate a collected-test count change before treating a green run as valid. The original run was green (2381 passed); a later run after the follow-up fix failed one unrelated loading-progress timing test, re-confirmed green in 5.3.

## 5. Follow-up: word-style output back to identifier styles

- [x] 5.1 Treat runs of whitespace as word boundaries for the identifier styles in `_tokenize`, leaving the word styles' verbatim space preservation intact. Verify `convert_field_name("Some http field id", ...)` yields `some_http_field_id`, `SOME_HTTP_FIELD_ID`, `some-http-field-id`, `SOME-HTTP-FIELD-ID`, `someHttpFieldId`, and `SomeHttpFieldId`.
- [x] 5.2 Add regression tests in `tests/test_field_case_actions.py` for word-style → identifier conversion, space-run collapsing, and a document-level Sentence case → kebab round trip. Verify with `QT_QPA_PLATFORM=offscreen uv run pytest tests/test_field_case_actions.py tests/test_root_context_actions.py -q` (33 passed).
- [x] 5.3 Re-run `timeout 1200 make gate` and require exit 0. The last full run failed only in `tests/test_loading_progress_end_to_end.py::TestLoadingProgressEndToEnd::test_async_open_returns_immediately_and_shows_progress` (`timer_count 1 >= 2`); it passes 3/3 in isolation and is unrelated to field-case code. Do not archive until a full green run.

## 6. Number-boundary nuance and lossy warnings

- [x] 6.1 Add regression tests in `tests/test_field_case_actions.py` for camel/Pascal joining a word and a number across `-`, `_`, and spaces (`level-1`, `level_1`, `level 1` -> `level1`; Pascal -> `Level1`), for `some level 2` -> `someLevel2` -> `some_level2`, and for the accepted lossy `x1 123` -> `x1123` which does not restore its words.
- [x] 6.2 Add a lossiness check that compares the tokenized source words with the tokenized result words; equal lists are reversible, different lists are lossy.
- [x] 6.3 Return a result object from `switch_selection_case` and `switch_document_case` carrying `changed` plus all lossy renames while preserving truthiness for existing callers; collect the lossy records during the existing traversal.
- [x] 6.4 Show one non-blocking warning per invocation listing every lossy key, from both the Actions-menu and context-menu paths, including recursive and document scopes. Do not show a dialog per key; do not block the rename.
- [x] 6.5 Add tests for a single lossy warning, recursive aggregation of multiple lossy keys into one list, no warning on reversible conversions, and continued undoability after a warned conversion.
- [x] 6.6 Run the focused suite, then `timeout 1200 make gate`; update the canonical test count in `AGENTS.md` and the ledger if it changes.

## Workflow follow-up

- Archive the change after the gate is green, the milestone is committed, and review requirements are satisfied.
- After archive, confirm `openspec/specs/field-case-switching/spec.md` exists and `openspec validate --all` passes.

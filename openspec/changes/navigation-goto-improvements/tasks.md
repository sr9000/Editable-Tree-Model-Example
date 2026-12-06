# Tasks

## 1. Array child picker honors the display base

- [x] 1.1 Add an `index_base` parameter to `ArrayChildPickerDialog` in `documents/widgets/child_picker.py`: render the label, spin range and default from the base, and return the zero-based position from `selected_index()`. Extend `tests/test_tree_navigation_widgets.py` to cover both bases and verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_tree_navigation_widgets.py -q`.
- [x] 1.2 Pass `get_array_index_base()` from `_prompt_child_row` and make `_child_preview` in `documents/controllers/navigation.py` render `[base + row]`; replace `test_go_to_child_array_input_stays_zero_based_under_display_base` with display-base assertions. Verify with the same targeted pytest command.

## 2. Selector parser and resolver

- [ ] 2.1 Add `parse_selector` and `SelectorError` to `tree/selector.py`, covering `$`, `.name`, `["escaped"]` and `[index]`, and extend `tests/test_selector.py` with valid and malformed cases. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_selector.py -q`.
- [ ] 2.2 Add `resolve_selector(root_item, text)` to `tree/selector.py`, returning a zero-based path and raising `SelectorError` for missing keys, out-of-range indices and wrong container types; add resolution tests to `tests/test_selector.py`. Verify with the targeted pytest command and `make check-tree-isolation`.

## 3. Global Go to Selector

- [ ] 3.1 Add `SelectorGotoDialog` and `prompt_selector` in `documents/widgets/selector_goto.py` with a validator callback, inline error and accept blocked while invalid; add `tests/test_selector_goto_dialog.py`. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_selector_goto_dialog.py -q`.
- [ ] 3.2 Add `current_selector()`, `go_to_selector(text)` and `prompt_go_to_selector()` to `documents/controllers/navigation.py`; the jump SHALL use `go_to_path(..., clear_filter=True)` and report a status when `$` is not visible. Add controller tests covering a valid jump, filter clearing, invalid input and the hidden-root case. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_tree_navigation.py -q`.
- [ ] 3.3 Add `navigationGoToSelectorAction` to `ui/mainwindow.py` at the top of the Navigation menu with `Ctrl+G`, wire it in `app/main_window_actions.py`, and enable it whenever a tab is open in `app/main_window_actions.update_actions`. Add a menu/action test to `tests/test_shortcuts_and_menu.py`. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_shortcuts_and_menu.py -q`.
- [ ] 3.4 Document `Ctrl+G` and the selector input in `README.md`, then verify the documented shortcut matches the action text and `QAction.shortcut()`.

## 4. Go to Sibling and menu structure

- [ ] 4.1 Add `go_to_sibling()` to `documents/controllers/navigation.py`, delegating to `go_to_segment_sibling_picker(current_path())` and doing nothing for the root path; add object, array-base and root cases to `tests/test_tree_navigation.py`. Verify with the targeted pytest command.
- [ ] 4.2 Bind `Alt+G` in `handle_navigation_keys` in `documents/controllers/navigation.py` and test that it opens the sibling picker while the inline editor suppresses it. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_tree_navigation.py tests/test_tree_navigation_widgets.py -q`.
- [ ] 4.3 Replace the Navigation submenu in `tree_actions/context_menu.py` with the row-local set and order — Go to Parent, Go to Child, Go to Sibling, Previous, Next, First, Last — removing Up 10 Rows, Down 10 Rows, Back and Forward. Add context-menu tests covering the order, the Go to Sibling picker and the absence of the removed actions. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_tree_navigation_widgets.py tests/test_context_menu_visibility.py -q`.
- [ ] 4.4 Add `navigationGoToSiblingAction` to `ui/mainwindow.py` with `Alt+G` shown as text only, wire it to `go_to_sibling`, and reorder the Navigation menu into Back/Forward/Go to Selector, Parent/Child, Sibling/Previous/Next/First/Last, Up 10/Down 10. Add window tests for presence, order, shortcut labels and enablement. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest tests/test_shortcuts_and_menu.py tests/test_view_settings_menu.py -q`.
- [ ] 4.5 Update the navigation section of `README.md` for `Alt+G`, the revised menu scopes and the removed context-menu entries; verify the documented labels match the built menus.

## 5. Integration verification

- [ ] 5.1 Run the navigation, selector, context-menu and menu test modules together and confirm no cross-feature regressions.
- [ ] 5.2 Run `timeout 1200 make gate` and confirm lint, reflection/isolation checks and the full test suite pass.

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
- Verify the archived specs reflect the new picker, selector and menu behavior.

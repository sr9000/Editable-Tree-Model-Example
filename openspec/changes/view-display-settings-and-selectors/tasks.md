# Tasks

## 0. Rename breadcrumb vocabulary to navbar

- [x] 0.1 Rename `documents/widgets/breadcrumb_bar.py` to `documents/widgets/navbar.py`, `BreadcrumbBar` to `NavBar`, `BreadcrumbSegment` to `NavBarItem`, `view_state.breadcrumb` to `view_state.navbar`, `_status_breadcrumb_stack` to `_status_navbar_stack`, `statusBreadcrumbStack` to `statusNavBarStack`, the `breadcrumb*` Qt properties to `navbar*`, and `activate_breadcrumb_path()` to `activate_navbar_item()`; update imports in `documents/composition/setup.py`, `documents/states/view_state.py`, `documents/controllers/navigation.py`, `app/main_window.py` and `app/tab_lifecycle.py`; verify `grep -R "Breadcrumb\|breadcrumb_bar\|view_state.breadcrumb\|statusBreadcrumb\|activate_breadcrumb\|breadcrumbHint\|breadcrumbCurrent\|breadcrumbActive" documents app` returns no matches.
- [x] 0.2 Rename the navbar test files, functions and helpers (`tests/test_phase_5_3_status_bar_breadcrumb.py` to `tests/test_phase_5_3_status_bar_navbar.py`, plus the `test_breadcrumb_*` names and `_hidden_segments`/`segment_labels`/`segments`/`build_segment_menu` assertions); verify `QT_QPA_PLATFORM=offscreen uv run pytest tests/test_tree_navigation_widgets.py tests/test_tree_navigation_smoke.py tests/test_phase_5_3_status_bar_navbar.py tests/test_validation_navigation.py tests/test_json_tab_services.py -q` passes.
- [x] 0.3 Rename the item-level members used by the feature work (`_build_segments` to `_build_items`, `build_segment_menu` to `build_item_menu`, `segment_labels` to `item_labels`, `segments` to `items`, `_hidden_segments` to `_hidden_items`) and update their callers; verify no widget-level `segment` naming remains outside path-segment prose.

## 1. Display preference storage and View menu

- [x] 1.1 Add `state/display_preferences.py` with `get_array_index_base()` / `set_array_index_base()` (default `1`, coerced to `0` or `1`) and `get_max_navbar_items()` / `set_max_navbar_items()` (default `7`, coerced to at least `3`); verify with focused unit tests for defaults, persistence and invalid values.
- [x] 1.2 Add `app/view_settings.py` with `ViewSettingsPresenter`, a `Display Options` submenu placed in the View menu, the `Array indices` exclusive `QActionGroup`, the `Max navigation items...` prompt and the `Base64 inference minimum bytes...` action; verify with a new `tests/test_view_settings_menu.py` covering menu contents, checked state and current-value labels.
- [x] 1.3 Remove the base64 inference action and its setter from `app/app_settings.py` while keeping the four edit-warning limits; update `tests/test_edit_limits_menu.py` and `tests/test_app_settings_presenter.py` to assert the new placement and that the base64 key still persists.
- [x] 1.4 Wire `ViewSettingsPresenter` into `MainWindow` construction and `main_window_actions`; verify the View menu opens with Display Options and no duplicate base64 entry remains under File.

## 2. Array index display base

- [x] 2.1 Add an `array_index_base` value to `JsonTreeModel` (default `1`), pass it through `display_role_value()`, and format array Name cells as `#{row + base - 1}`; verify `tests/test_type_editing.py` and `tests/test_phase_5_5_search_filter.py` still pass at the default and add `0-based` cases.
- [x] 2.2 Initialize each tab's model from `get_array_index_base()` in the documents bootstrap path; verify a newly opened tab shows the persisted base without touching the model directly.
- [x] 2.3 Format array labels in `NavBar._build_items()` and `JsonTabNavigationController._label_for_path()` with the same base; verify `tests/test_tree_navigation_widgets.py` covers `[0]` and `[1]` for the first array child and Prev/Next labels.
- [x] 2.4 Confirm `qualified_name()`, schema-error display and the array child picker remain zero-based; verify with selector and child-picker tests under both display bases.
- [x] 2.5 Document the Array indices setting in `README.md` and verify the documented behaviour matches the menu wording.

## 3. Navigation limit and nested overflow menus

- [ ] 3.1 Replace the fixed trailing count in `documents/widgets/navbar.py` with `get_max_navbar_items()` while keeping the first two items, the trailing `N - 2`, and the always-visible active item; verify default-7 and custom-limit cases in `tests/test_tree_navigation_widgets.py`.
- [ ] 3.2 Change `_make_overflow_button()` so each hidden item is a nested submenu built by `build_item_menu()` instead of a flat jump action; verify hidden items expose Go To This Node, Prev, Next, Sibling, Child and Copy Selector.
- [ ] 3.3 Verify the minimum of `3` and the active-item exception; add regression tests for a limit below the minimum and for an active item in the hidden middle.
- [ ] 3.4 Document `Max navigation items` and the nested overflow behaviour in `README.md`.

## 4. Copy Selector

- [ ] 4.1 Add `tree/selector.py` with a pure `selector_for_item()` helper producing `$`, `.identifier`, `["escaped"]` and zero-based `[index]` steps; verify with new `tests/test_selector.py` cases for root, nesting, odd names and escaping.
- [ ] 4.2 Add `Copy Selector` to the tree context menu, copying one selector per line for a multi-row selection; verify with `tests/test_context_menu_visibility.py` or a new focused context-menu selector test.
- [ ] 4.3 Add `Copy Selector` to `NavBar.build_item_menu()` and its action dispatch, including hidden items; verify visible, hidden, root and no-path cases.
- [ ] 4.4 Confirm the navbar still exposes no Copy Path and that selector copy is not disabled by the filter; add regression assertions to the navbar tests.

## 5. Live refresh and integration

- [ ] 5.1 Add a tab-level refresh method and a `MainWindow` hook that applies the index base and navigation limit to every open tab, repaints the tree, re-runs an active filter and rebuilds the navbar; verify with a multi-tab `tests/test_view_settings_menu.py` case that selection, expansion and history survive.
- [ ] 5.2 Verify changing the base64 minimum affects the next inference attempt only and does not reload the document; add a focused test alongside the existing inference-limit tests.
- [ ] 5.3 Run the targeted suites (`QT_QPA_PLATFORM=offscreen uv run pytest tests/test_view_settings_menu.py tests/test_tree_navigation_widgets.py tests/test_tree_navigation_smoke.py tests/test_phase_5_3_status_bar_navbar.py tests/test_edit_limits_menu.py tests/test_app_settings_presenter.py tests/test_selector.py -q`), then `timeout 1200 make gate`, and confirm the full gate is green.

## Workflow follow-up

- Archive the change after the project review requirements are satisfied.
- Update `READ_AFTER_COMPACT.md` with the committed milestone and next action.

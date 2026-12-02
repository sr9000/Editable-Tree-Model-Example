# Tasks

## 1. Layout and wiring

- [x] 1.1 Add `breadcrumbHost` and `parentBarHost` placeholder widgets to `ui/json_tab.ui`, regenerate `ui/json_tab_ui.py` with `uv run pyside6-uic ui/json_tab.ui -o ui/json_tab_ui.py`, and verify the generated module imports and exposes both hosts.
- [x] 1.2 Add breadcrumb and parent-bar references to `documents/states/view_state.py`, instantiate the bars in `init_layout`, and verify a `JsonTab` constructs with both widgets present.
- [x] 1.3 Connect the selection model's `currentChanged` signal to a navigation refresh hook and verify the hook runs without touching history during bar refresh.

## 2. Core navigation

- [x] 2.1 Implement a shared `select_path` helper that maps a source path to the view, expands ancestors, selects the row, preserves the current column, and scrolls it into view; verify with tests for objects, arrays and `show_root`.
- [x] 2.2 Implement next/previous sibling navigation with the agreed boundary rules: next bubbles to the parent's next sibling; previous goes to the parent first, then the parent's previous sibling; edges stop. Verify with tests covering middle, last, first, top-level and root rows.
- [x] 2.3 Implement go-to-parent, including the root no-op and column preservation; verify with tests for a child, a top-level node and the root.
- [x] 2.4 Handle `Ctrl+Down`, `Ctrl+Up` and `Alt+Up` in `documents/controllers/navigation.py`, ignoring them while the view is editing or the filter is non-empty; verify with `qtbot.keyClick` tests and a status-message assertion for the filter case.
- [x] 2.5 Implement `Ctrl+Shift+Home` / `Ctrl+Shift+End` as first/last child of the current parent, with root no-op, column preservation and the filter guard; verify with first, last, root and filtered tests.
- [x] 2.6 Implement `Ctrl+Shift+PgUp` / `Ctrl+Shift+PgDn` as ten-row visible moves, clamped at the first/last visible row and recorded as one history event, including inside the filtered view; verify with up, down, clamp, filtered and history tests.

## 3. History

- [x] 3.1 Implement a per-tab `NavigationHistory` with a 100-entry cap, forward truncation on a new jump, consecutive-path de-duplication, persistent-index storage, and path/name validation; verify with unit tests for append, back, forward, truncation, cap and stale entries.
- [x] 3.2 Wire deliberate jumps to record history: sibling walk, go-to-parent, row click, filter Go To and validation jumps. Verify each source appears as one entry and that back/forward restores the correct row.
- [x] 3.3 Implement the smart Up/Down run state machine with origin recording, parent-boundary landmarks, final-node recording on idle or direction change, and PgUp/PgDn recording; verify with deterministic timer tests and a column-move test proving no history entry.
- [x] 3.4 Bind `Alt+Left` and `Alt+Right` to history back/forward, skip invalid entries, and clear/reseed history on model reset; verify with tests for back/forward, missing nodes and reload.

## 4. Breadcrumb

- [x] 4.1 Implement `BreadcrumbBar` with capped visible segments (first two, last five), an overflow menu for hidden segments, a bold non-navigating current segment, and `QToolButton` click handling; verify with widget tests for short and deep paths.
- [x] 4.2 Build breadcrumb segments from the ancestor chain, using key names for objects and `[index]` for arrays, with full-path tooltips; verify against nested object and array fixtures.
- [x] 4.3 Wire ancestor clicks to the shared reveal/select helper and record history; verify a click expands ancestors, selects the node and adds one history entry.
- [x] 4.4 Add the breadcrumb context menu with Go To, Go to Child and Copy Path; verify Go To clears an active filter and that Copy Path uses the existing qualified-name output.

## 5. Parent-level bar

- [x] 5.1 Implement `ParentLevelBar` showing the current node's parent and the parent's siblings, with a 50-item window centered on the parent, edge ellipses with omitted counts, and a highlighted parent; verify with a small level and a synthetic 100,000-item level.
- [x] 5.2 Wire the bar to `currentChanged` with coalesced refresh, hide it for the root and for levels with fewer than two items, and verify update and hide behavior in tests.
- [x] 5.3 Wire sibling clicks to reveal/select without changing expansion state and record a history entry; verify expansion is unchanged and the click is a no-op while the filter is active.

## 6. Child picker

- [x] 6.1 Implement the object child picker as a dialog with a filter line and a model-backed list of direct key names; verify filtering, selection and Enter/Escape handling.
- [x] 6.2 Implement the array child picker as a dialog with a `QSpinBox` constrained to `0..child_count-1` and a target preview; verify valid selection, out-of-range rejection and an empty-array message.
- [x] 6.3 Wire `Alt+Down` to the correct picker, report a status message for leaves, reveal the chosen child, expand its ancestors and record history; verify with object, array, leaf and filtered-tree tests.

## 7. Menus, shortcut rebind and smart insert

- [x] 7.1 Rebind structural Move Up/Down to `Ctrl+Shift+Up` / `Ctrl+Shift+Down` in `documents/composition/setup.py` and `tree_actions/context_menu.py`; verify the move tests and the shortcut-label tests pass.
- [x] 7.2 Add a Navigation submenu to `tree_actions/context_menu.py` with Go to Parent, Previous/Next Sibling, First/Last Sibling, Go to Child, Up/Down 10 Rows, Back and Forward, including shortcut labels; verify with context-menu tests.
- [x] 7.3 Add a top-level Navigation menu to `ui/mainwindow.ui`, regenerate `ui/mainwindow.py`, and wire its ten actions to the current tab's navigation controller, including no-tab, no-current, empty-history, structural-filter-disabled and ten-row-filter-enabled states; verify with main-window menu tests.
- [x] 7.4 Add Move Up, Move Down, Move Out of Parent (Up) and Move Out of Parent (Down) to the Actions menu in `ui/mainwindow.ui`, connect them in `app/main_window_actions.py`, and verify each action changes the current tab's selection order.
- [x] 7.5 Implement `do_insert_smart` and `do_insert_smart_end` in `documents/states/editing_controller.py`, plus `insert_child_at_end` in `tree_actions/structure.py`; route `Ctrl+I` to front insertion and `Alt+I` to end insertion for containers, with scalar-after, root and no-current fallbacks; verify with object, array, scalar, root and empty-selection tests.
- [x] 7.6 Rebind insert shortcuts: the Actions menu gets `Ctrl+I` smart front, `Ctrl+Shift+I` before and `Alt+Shift+I` after; the context menu additionally gets `Alt+I` for Insert Child at End and keeps Insert as Child with no shortcut; verify that `Ctrl+Alt+I` is unbound and that the label tests pass.
- [x] 7.7 Update `README.md`, `agents/pros-n-cons.md` and `agents/repo-map.md` for the Navigation menu, Actions menu, bulk navigation, smart insert behavior and the **BREAKING** move/insert rebinds; verify the documented shortcuts match the code with a targeted grep.
- [x] 7.8 Add regression tests asserting that navigation shortcuts are ignored while an inline editor is open, that insert placement is type-dependent for both `Ctrl+I` and `Alt+I`, that `Ctrl+Alt+I` is unbound, that the two child-insert actions are absent from the Actions menu, and that no shortcut ambiguity warnings are emitted.

## 8. Type selector shortcuts

- [x] 8.1 Add `BASIC_USER_SELECTABLE_TYPES`, a `type_menu_mode` on `JsonTypeDelegate`, and `open_type_menu_for_current_row(full)` in `documents/states/editing/inline_edit_controller.py`; handle `Key_T` with no modifiers as basic, Shift alone as full, and other modifiers as ignored in `documents/controllers/navigation.py`; verify the menu opens from the Name, Type and Value columns.
- [x] 8.2 Add tests proving the basic menu contains the eight basic types and excludes Unicode, secret, date/time, binary and RGB/RGBA; the full selector includes them; a specialized current type is represented in the basic menu; and neither shortcut fires while an inline editor is open, on a read-only row, or with an unexpected modifier.
- [x] 8.3 Update `README.md`, `agents/pros-n-cons.md` and `agents/repo-map.md` with the `t` basic-menu and `Shift+T` full-selector shortcuts and verify the documented keys match the code with a targeted grep.

## 9. Integration and gate

- [x] 9.1 Run `timeout 1200 make gate` and verify lint, reflection checks, isolation checks and the full test suite all pass.
- [x] 9.2 Update the canonical test count in `AGENTS.md` section 7 to the collected count after the new tests, and verify it matches `uv run pytest --collect-only -q` output.
- [x] 9.3 Run an offscreen smoke test that opens a nested fixture, walks siblings and parents, uses first/last and ten-row jumps, uses history back/forward, clicks a breadcrumb and parent-bar item, opens both child pickers, triggers the Navigation and Actions menus, exercises smart front and end insert on a scalar and a container, and opens both the basic type menu with `t` and the full selector with `Shift+T`; verify the observable assertions pass.

## Workflow follow-up

- Archive the change after the implementation is reviewed and the gate is green.
- Verify the archived result updates both the `tree-navigation` and `tree-structure-actions` capability specs.

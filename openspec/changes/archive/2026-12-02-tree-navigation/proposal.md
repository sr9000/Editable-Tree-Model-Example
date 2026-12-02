# Proposal

## Why

Large JSON and YAML documents force repeated scrolling, collapsing and re-finding the same branch. The tree currently offers only cell-level arrow navigation and a read-only path in the status bar: there is no fast way to walk siblings, climb to an ancestor, retrace a jump, or select a direct child by name or array index. That makes deep inspection of a huge document slow even though the tree itself is fully editable. Row insertion and structural moves are also unevenly exposed: the Actions menu omits move and promote actions, and `Ctrl+I` has no stable placement meaning. Reaching the Type cell still requires column-by-column movement or a right-click on column 1.

## What Changes

- Add a sibling walk that moves between rows at the current level and bubbles out when the level ends.
- Add an explicit go-to-parent action.
- Add a go-to-child picker: a filterable name list for objects and a numeric index prompt for arrays.
- Add bulk navigation: `Ctrl+Shift+Home` / `Ctrl+Shift+End` jump to the first / last child of the current parent, and `Ctrl+Shift+PgUp` / `Ctrl+Shift+PgDn` move 10 visible rows at a time.
- Add per-tab node history with back/forward navigation. History records deliberate jumps, smart Up/Down runs (origin, parent crossings, final node), 10-row jumps and every PgUp/PgDn press; column moves are ignored.
- Add a top breadcrumb showing the root-to-current path, with clickable ancestors and a working Go To action.
- Add a bottom bar showing the current node's parent plus the parent's siblings, capped to a bounded window so huge levels are never enumerated.
- Add Navigation menus in both the application menu bar and the tree context menu for discoverability, including the bulk navigation actions.
- Add Move Up, Move Down, Move Out of Parent (Up) and Move Out of Parent (Down) to the Actions menu.
- Disable all new navigation jumps while the filter box is non-empty; only Up/Down, PgUp/PgDn and `Ctrl+Shift+PgUp/PgDn` operate inside the filtered view, and the existing Go To remains the explicit clear-filter-and-jump action.
- **BREAKING** Rebind structural Move Up/Down from `Alt+Up` / `Alt+Down` to `Ctrl+Shift+Up` / `Ctrl+Shift+Down`, freeing Alt for navigation.
- Add smart insert placement: `Ctrl+I` inserts after a scalar but inserts a child at the front of an object or array; `Alt+I` inserts after a scalar but appends a child at the end of an object or array.
- Add explicit insert placement: `Ctrl+Shift+I` always inserts before the current row; `Alt+Shift+I` always inserts after it. `Ctrl+Alt+I` is not used.
- Keep Insert as Child as a context-menu-only action, and add a context-menu-only Insert Child at End action for containers on `Alt+I`.
- Add a `t` shortcut on the current row that selects its Type cell and opens a short basic type menu, and `Shift+T` to open the full selector including Unicode text, RGB/RGBA and the other specialized types.
- **BREAKING** `Ctrl+I` and `Ctrl+Shift+I` change meaning to the smart and before placements above, and `Ctrl+Alt+I` is not part of the new key map.
- Update the README, agent documentation and shortcut tests to match the new key map.

## Capabilities

### New Capabilities

- `tree-navigation`: keyboard and visual navigation for large structured-data trees, covering sibling walking, parent and child jumps, node history, ancestor breadcrumbs, the parent-level bar, and interaction with the search filter.
- `tree-structure-actions`: discoverable row insertion and structural move actions in the application menus and context menu, including smart insert placement and the explicit before/after insert shortcuts.
- `tree-type-actions`: keyboard access to a short basic type menu and the full type selector for the current row, without requiring column-by-column movement or a context-menu detour.

### Modified Capabilities

- None.

## Impact

- Affected code: `documents/controllers/navigation.py`, `documents/composition/init.py`, `documents/composition/setup.py`, `documents/states/view_state.py`, `documents/states/editing_controller.py`, `documents/states/editing/inline_edit_controller.py`, `delegates/type_delegate.py`, `tree/types.py`, `ui/json_tab.ui` and its generated `ui/json_tab_ui.py`, `ui/mainwindow.ui` and its generated `ui/mainwindow.py`, `app/main_window.py`, `app/main_window_actions.py`, new navigation bar widgets, `tree_actions/context_menu.py`, `tree_actions/structure.py`, plus tests, README and `agents/` records.
- Existing shortcuts: `Alt+Up` / `Alt+Down` change meaning; structural move moves to `Ctrl+Shift+Up` / `Ctrl+Shift+Down`. Promote-out stays on `Ctrl+Alt+Up` / `Ctrl+Alt+Down`. `Ctrl+I` becomes smart insert-at-front, `Alt+I` becomes smart insert-at-end, `Ctrl+Shift+I` becomes insert-before, and `Alt+Shift+I` becomes insert-after. `Ctrl+Alt+I` is not used.
- No changes to file formats, serialization, the tree item/model APIs, or validation. The tree model remains unaware of navigation; the feature builds on existing path helpers and the proxy/source mapping.
- Performance constraint: the bottom bar must render only a capped window around the parent, and the array child picker must accept an index without materializing all children.

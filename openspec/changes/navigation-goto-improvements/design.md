# Design

## Context

See `proposal.md` for motivation and the delta specs for behavior. The current shape:

- `documents/widgets/child_picker.py` owns both pickers. `ArrayChildPickerDialog` hardcodes a zero-based label, range, default, and preview.
- `documents/controllers/navigation.py` owns `_prompt_child_row`, `_child_preview`, the navigation event filter, and the path/history plumbing.
- `tree/selector.py` can write a canonical selector (`selector_for_item`) but cannot read one.
- `tree_actions/context_menu.py` builds the row context menu and its Navigation submenu.
- `ui/mainwindow.py` defines the application Navigation actions; `app/main_window_actions.py` connects and enables them; `app/main_window.py` adds runtime actions and shortcuts.

## Goals / Non-Goals

**Goals:**
- One display/input base for every array index surface, with a single conversion boundary.
- Go to Sibling and Go to Selector as first-class navigation actions with discoverable shortcuts.
- Menus grouped by scope: row-local jumps in the context menu, the full set in the application Navigation menu.

**Non-Goals:**
- Changing selectors, stored paths, history entries, or comparison paths to be display-based.
- Cross-tab selector jumps; Go to Selector always acts on the current tab.
- A selector autocomplete or fuzzy search.
- Changing the navbar item menu.

## Decisions

### Base conversion lives in the array picker

`ArrayChildPickerDialog` gains an `index_base` parameter. It renders the label, spin range (`base .. base + count - 1`), default (`base` for the first child), and preview with that base, while `selected_index()` subtracts the base and returns a zero-based row. `_child_preview` receives the same base so the preview matches the navbar.

Alternative: convert in the controller before and after the dialog. Rejected because the dialog would still render a zero-based label and default, and the conversion would be split across two modules.

### Selector parsing and resolution live in `tree/selector.py`

The parser produces typed key/index steps; the resolver walks `root_item` and returns a zero-based path. `SelectorError` carries a human-readable message. Both are pure Python with no Qt or `documents/` imports, so tree isolation is unaffected and both are directly unit-testable.

Alternatives: a regex-only parser (cannot handle escaped quotes/backslashes reliably) and a parser under `documents/controllers/` (splits the selector domain and forces the dialog to depend on navigation internals). Rejected.

Resolution is strict: wrong container type, missing key, or out-of-range index is an error rather than a deepest-prefix fallback. A Go to action should tell the user the selector is wrong, not silently land somewhere else.

### Dialog validates through a callback

`SelectorGotoDialog` owns presentation only. It accepts a `validate(text) -> str | None` callback, shows the returned message inline, and refuses to close while a message exists. The controller supplies a validator that parses and resolves against the current model. This keeps the dialog reusable and lets resolution errors stay next to the input.

The input is prefilled with the current node's canonical selector (`$` when there is no current row).

### Shortcut split

- `Alt+G` (go to sibling) is handled in the existing tree event filter, in the same branch as `Alt+Up`/`Alt+Down`. It is tree-scoped and is displayed only as menu text, not as a QAction shortcut, so the action and the event filter cannot both fire.
- `Ctrl+G` (go to selector) is a real `QAction` shortcut on `MainWindow`. It is window-scoped, so it works from the search box and any other child widget.

Alternatives: a QAction shortcut for both (double-fires Alt+G when the tree has focus) and an application-global shortcut for Ctrl+G (unnecessary, since the dialog acts on the current tab in this window).

### Menu grouping

- Tree context Navigation submenu: row-local only — Parent, Child, Sibling picker, Previous, Next, First, Last. Ten-row and history actions are removed.
- Application Navigation menu: Back, Forward, Go to Selector; then Parent, Child; then Sibling picker, Previous, Next, First, Last; then Up 10, Down 10.

`_add_navigation_submenu` drops the final two groups. `ui/mainwindow.py` reorders its `addAction` calls accordingly. The app menu is a documented superset of the context submenu.

### Go to Sibling reuses the existing path-aware picker

A new `go_to_sibling()` on the navigation controller reads `current_path()` and delegates to `go_to_segment_sibling_picker(path)`, which already opens the parent picker, preselected, and re-applies the remembered comparison path. Both menus call the same method. The action is disabled for the root path.

### Filter behavior

Go to Selector uses `go_to_path(path, clear_filter=True)`, mirroring the search-result Go To escape hatch. The picker-based jumps keep rejecting an active filter, because they are structural and ambiguous while rows are hidden.

### Root visibility

`$` resolves to the empty path. When `show_root` is false there is no root row, so `index_from_path(())` is invalid; the controller reports that the root is not shown instead of silently doing nothing.

## Risks / Trade-offs

- **Duplicate object keys make selectors ambiguous** → resolve to the first matching key. Document the behavior; true disambiguation would need an index-based object syntax and is out of scope.
- **`Alt+G` only works when the tree has focus** → consistent with the other structural shortcuts; the application menu action remains clickable from anywhere.
- **`Ctrl+G` is Cmd+G "find next" on macOS** → the project targets Linux; if macOS becomes a target, revisit the binding.
- **Strict parser rejects spaced or prettified selectors** → the inline error names the offending position; accepting whitespace inside steps would create ambiguous canonical forms.
- **Removing ten-row and history from the context menu reduces discoverability** → they stay in the application Navigation menu and keep their keyboard shortcuts; README updated.
- **Base conversion off-by-one** → covered by picker unit tests at both bases, including the default value and the returned zero-based index.

## Migration Plan

No data or settings migration. The behavior change is limited to the picker's presentation when the display base is `1-based`; selectors, paths, history, and documents are untouched. Rollback is reverting the change.

## Open Questions

None.

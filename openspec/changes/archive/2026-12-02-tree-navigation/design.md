# Design

## Context

See `proposal.md` for the motivation and `specs/tree-navigation/spec.md` plus `specs/tree-structure-actions/spec.md` for the behavior contracts.

The current tab is a `QLineEdit` filter above a `QTreeView`, backed by `JsonTreeModel` through `TreeFilterProxy`. Navigation is handled in `documents/controllers/navigation.py` as an event filter on the view and viewport: Left/Right move between columns, Up/Down move to the visual row above/below, and Space toggles expansion. `ViewController` already provides stable path helpers (`index_path`, `index_from_path`, `source_to_view`, `qualified_name`). `DocumentMutationGateway` is the only mutation entry point, and the tree model must stay unaware of navigation.

The application menu bar currently has File, Actions and View. The Actions menu contains `Insert Row` (`Ctrl+I`, wired to insert-before), `Insert After` (`Ctrl+Shift+I`) and `Remove Row`; it has no move or promote actions. The context menu already offers insert-before, insert-after and insert-as-child, but its shortcut labels reflect the old before/after mapping. `insert_child_current` already inserts at row zero, which is the required "front" placement for the smart path.

The filter is recursive and keeps ancestors of matches. While it is active, the proxy tree is a pruned view of the model, which is why the agreed behavior is to disable structural jumps rather than navigate a mixture of visible and hidden rows.

## Goals / Non-Goals

**Goals:**

- Add a navigation layer that is predictable on deep documents and remains responsive on very large arrays and objects.
- Keep all navigation path-based and proxy/source aware, using the existing view controller and mutation gateway.
- Keep the tree model and file formats unchanged.
- Make every new action discoverable from the context menu, the Navigation menu and the Actions menu, and testable without a real GUI.
- Make insert placement predictable from the current node type while keeping explicit before/after actions available.

**Non-Goals:**

- Changing tree editing beyond the insert placement routing described here; drag-and-drop, paste, undo and validation semantics stay unchanged.
- Changing the recursive filter algorithm.
- Adding a general command palette or free-form path parser.
- Auto-expanding large subtrees or enumerating every child of a huge container.
- Persisting navigation history across sessions or files.

## Decisions

### 1. Navigation operates on the source model when the filter is empty

When the filter is empty, the proxy is an identity mapping, so navigation can resolve paths against `JsonTreeModel` and convert the target with `ViewController.source_to_view`. When the filter is non-empty, the new jumps are blocked by the filter gate; only the existing Up/Down and PgUp/PgDn behavior runs against the filtered view.

Alternative considered: walking visible proxy siblings while filtered. Rejected because the user chose to disable jumps while filtering, and because a visible walk would silently skip real siblings, making the level model ambiguous.

### 2. History stores persistent indexes with a path/name fallback

Each entry stores a `QPersistentModelIndex` for the row plus the path and display name captured at visit time. Before restoring, the controller re-resolves the path and validates the item name; if the persistent index is invalid or no longer matches, the entry is skipped.

Alternative considered: storing only row paths. Rejected because inserts and deletes shift paths, so history would silently point at a different node. Persistent indexes alone are not sufficient because `JsonTreeModel.sort_keys` emits `layoutChanged` without updating persistent indexes; the path/name check makes a stale entry detectable without changing the tree model.

History is per tab, capped at 100 entries, de-duplicates consecutive identical paths, and is cleared on model reset or document load.

### 3. Smart-run history uses a small state machine and an idle timer

`JsonTabNavigationController` tracks:

- whether an Up/Down run is active and in which direction,
- the parent path at the last recorded landmark,
- a single-shot idle timer (about 400 ms).

On an Up/Down key press:

1. If no run is active or the direction changed, finalize the previous run and record the origin.
2. Move one visual row using the existing behavior.
3. If the new row's parent differs from the remembered parent, record the new row as a parent-boundary landmark.
4. Restart the idle timer.

When the timer fires, the final node is recorded and the run is cleared. Any deliberate jump finalizes the run first. PgUp/PgDn finalize the run and record the resulting node immediately. Left/Right column changes never touch history.

Alternative considered: recording every row. Rejected because a long held arrow key would flood history. Alternative considered: recording only the run origin. Rejected because the user wants the final position to be a valid history entry too.

### 4. New navigation keys are handled in the existing event filter

The controller already receives key events for the view and viewport, so the new keys are intercepted there before the default tree handling. This keeps the shortcuts scoped to the tree and avoids `QShortcut` firing while an inline editor owns the keyboard. The controller also checks the view's editing state and ignores navigation while an editor is open.

Context-menu and Navigation-menu actions carry the shortcut text for discoverability but do not register a second global shortcut path. The application Navigation menu displays the key in the action text rather than installing a window-wide `QAction` shortcut, so the event filter remains the single key path and inline editors keep their keys.

Alternative considered: registering `QShortcut` objects for every navigation action. Rejected because they can fire while focus is in an inline spin box or line edit and would duplicate the event-filter path.

The structural move shortcuts remain `QShortcut` objects; only their key sequences change to `Ctrl+Shift+Up` / `Ctrl+Shift+Down`.

### 5. Breadcrumb is a compact owned widget with capped depth

A `BreadcrumbBar` widget lives between the filter and the tree. It is rebuilt only when the current row path changes, and updates are coalesced through a short single-shot timer to avoid rebuilding during key repeat.

Visible segments are capped at the first two and last five ancestors; the hidden middle is exposed through an overflow menu. Each segment is a `QToolButton` with the segment label and a full-path tooltip. The current segment is bold and disabled for navigation. Clicking an ancestor calls the same reveal-and-select helper used by Go To. Right-clicking a segment opens Go To, Go to Child and Copy Path.

Alternative considered: a rich-text `QLabel` with HTML links. Rejected because right-click actions and keyboard focus are easier with real buttons.

### 6. Bottom bar renders a bounded window around the parent

The bar shows the current node's parent and the parent's siblings. It computes a window of at most 50 items centered on the parent, clamps the window at the ends, and adds ellipsis labels with the omitted counts. Only that window is materialized as `QToolButton`s inside a horizontally scrollable strip. When the parent has fewer than two items at its level, the bar is hidden.

Clicking a sibling selects and scrolls to it. Expansion state is deliberately unchanged, so a click cannot accidentally expand a huge container; Space remains the explicit expansion key.

Alternative considered: one button per sibling with no cap. Rejected because a huge array or object would freeze the UI. Alternative considered: a virtualized `QListView`. It is more scalable but unnecessary once the display window is capped at 50; the button strip is simpler and matches the "until limit is reached" requirement.

### 7. Child picker is split by container type

For an object, the picker is a small dialog with a filter line and a model-backed list of direct child names. A filtered list model avoids creating one widget per key. For an array, the picker is a small dialog with a `QSpinBox` constrained to `0..child_count-1` and a preview label for the target child. This makes array access O(1) and avoids materializing large arrays.

Selecting a child resolves the path, expands its ancestors, reveals it, and records a deliberate history entry. Leaves report a status message instead of opening a picker.

Alternative considered: a unified filterable list of `[index]` entries. Rejected by the user in favor of the simpler index prompt for arrays.

### 8. Layout placeholders live in the generated UI

`ui/json_tab.ui` gains two plain `QWidget` placeholders, one above the tree and one below it. `ui/json_tab_ui.py` is regenerated with `pyside6-uic`. `init_layout` instantiates `BreadcrumbBar` and `ParentLevelBar` into those placeholders and stores them in `ViewState`.

Alternative considered: inserting the widgets programmatically without touching the `.ui` file. Rejected because the generated UI would no longer describe the tab layout, leaving a trap for the next change.

### 9. Filter gate is centralized

The navigation controller exposes a single `filter_active` check based on `tab.search_edit.text().strip()`. Structural jumps call it first and return a status message when active. Up/Down, PgUp/PgDn and `Ctrl+Shift+PgUp/PgDn` remain in the existing event-filter path and operate on visible filtered rows. The existing Go To action keeps its clear-filter-then-jump behavior and is the only escape hatch.

### 10. Key rebind is coordinated with documentation and tests

`Alt+Up` and `Alt+Down` become go-to-parent and go-to-child. Structural move moves to `Ctrl+Shift+Up` and `Ctrl+Shift+Down`. Promote-out remains on `Ctrl+Alt+Up` and `Ctrl+Alt+Down`. `Ctrl+I` becomes smart insert-at-front, `Alt+I` becomes smart insert-at-end, `Ctrl+Shift+I` becomes insert-before, and `Alt+Shift+I` becomes insert-after. `Ctrl+Alt+I` is removed and must not remain bound anywhere. The context menu labels, Actions menu, README shortcut table, `agents/pros-n-cons.md`, `agents/repo-map.md`, and `tests/test_shortcuts_and_menu.py` are updated in the same change.

### 11. The Navigation menu shares the tab controller and menu-state projection

`ui/mainwindow.ui` gains a top-level Navigation menu between Actions and View with Go to Parent, Previous/Next Sibling, First/Last Sibling, Go to Child, Up/Down 10 Rows, Back and Forward. `app/main_window_actions.py` wires its actions to the current tab's navigation controller. `update_actions` disables everything without a tab or current row, disables history actions when that direction is empty, and disables structural jumps while filtering; the ten-row actions stay enabled while filtering because they operate on visible rows. The menu actions do not install global shortcuts; the tab event filter remains the key handler.

Alternative considered: creating per-tab `QAction` objects and swapping them into the shared menu on tab change. Rejected because the shared-menu projection is simpler, and the event filter already owns the keys.

### 12. The Actions menu mirrors the structural operations already present in the context menu

`ui/mainwindow.ui` gains Move Up, Move Down, Move Out of Parent (Up) and Move Out of Parent (Down) actions, grouped after Remove. Their handlers call the same `tree_actions.structure` functions as the context menu. Insert as Child and Insert Child at End are intentionally omitted from the Actions menu because they stay context-only.

Move and promote actions display their shortcut text in the menu without registering window-wide shortcuts, preserving the existing tab-scoped `QShortcut` ownership and avoiding ambiguity warnings. Insert actions keep their existing window-level `QAction` shortcut pattern, with Insert (smart) on `Ctrl+I`, Insert Before on `Ctrl+Shift+I`, and Insert After on `Alt+Shift+I`.

### 13. Smart insert dispatches in the editing controller

`EditingController.do_insert_smart()` reads the current source row's `JsonType`. For OBJECT and ARRAY it delegates to the existing `insert_child_current`, which inserts at row zero. For every scalar it delegates to `insert_sibling_after`. A sibling `do_insert_smart_end()` performs the same scalar-after path but delegates containers to a new `insert_child_at_end` primitive that inserts at `child_count`. If no current row exists, both use the root container when available; otherwise they return `False`.

The explicit `do_insert_sibling_before` and `do_insert_sibling_after` methods stay unchanged, so the before/after shortcuts remain independent of node type. The main window exposes `insert_row_smart`, `insert_row_smart_end`, `insert_row_before` and `insert_row_after` handlers. The context menu gains Insert (smart) and Insert Child at End entries, while Insert as Child remains the no-shortcut front-insert action. Each smart handler reports which placement occurred in the status bar so the type-dependent behavior is visible to the user.

### 14. Bulk navigation extends the existing row walk

`Ctrl+Shift+Home` and `Ctrl+Shift+End` resolve the current row's parent path and select its first or last child through the shared `select_path` helper. The root has no parent, so both are no-ops there. They are structural jumps and are disabled while filtering.

`Ctrl+Shift+PgUp` and `Ctrl+Shift+PgDn` move through the **view** ten times using `indexAbove`/`indexBelow`, stopping early at the first or last visible row. They therefore respect collapsed rows and the filtered proxy. Each press records one deliberate history entry at the final row. They are added to both Navigation menus with enablement based on whether a row exists in that direction.

### 15. The type shortcuts reuse the inline editor path with a basic/full mode

`tree/types.py` gains an explicit `BASIC_USER_SELECTABLE_TYPES` tuple containing integer, float, string, multiline, boolean, object, array and null. `JsonTypeDelegate` gains a `type_menu_mode` (`"basic"` or `"full"`); `createEditor` fills the combo from the basic tuple for basic mode and from `USER_SELECTABLE_TYPES` for full mode. In basic mode the row's current canonical type is appended when it is not already in the tuple, so a specialized current type is still represented. `destroyEditor` resets the mode to `"full"`.

`InlineEditController.open_type_menu_for_current_row(full: bool)` sets the mode, reads the current view row, takes `siblingAtColumn(1)`, checks the model's editable flag, moves the current index to that Type cell, calls `view.edit(type_index)`, and schedules the existing `open_active_type_combo_popup()` on the next event-loop turn. It does not change the item's type or value; the user still chooses from the menu.

`JsonTabNavigationController` handles `Key_T` in the same event filter used by the other tree keys: no modifiers opens the basic menu, Shift alone opens the full selector, and any other modifier combination is ignored. It works while the filter is active because it is an editing action, not a structural jump, and it is a no-op on read-only rows. No menu entry is added; README and shortcut tests carry the discoverability.

Alternative considered: a separate `QMenu` for the basic types. Rejected because it would duplicate the type-delegate commit path, the interactive flag and the value-editor reopen behavior; a filtered combo preserves all of that. Alternative considered: a global `QShortcut("T")`. Rejected for the same reason as the navigation keys: a window-wide shortcut path can fire while an inline editor owns the keyboard.

## Risks / Trade-offs

- **[Stale history after sort]** `JsonTreeModel.sort_keys` emits `layoutChanged` without `changePersistentIndex` -> validate each history entry by path and name, and skip mismatches. A follow-up may add proper persistent-index updates, but it is not required for this change.
- **[Shortcut muscle memory]** `Alt+Up/Down` changing from move to navigation, `Ctrl+I` becoming type-dependent, `Ctrl+Shift+I` changing from after to before, and `Ctrl+Alt+I` being removed in favor of `Alt+Shift+I` will surprise existing users -> document the **BREAKING** rebinds, update every menu label, and keep the explicit before/after actions visible.
- **[Type-dependent insert]** `Ctrl+I` and `Alt+I` can insert a child or a sibling depending on the current node -> label the actions Insert (smart) and Insert Child at End where appropriate, show the resulting placement in the status bar, and test both branches.
- **[Two child-insert menu entries]** Insert as Child and Insert Child at End can look similar -> describe the placement in the labels and keep both context-menu only, with Insert as Child unshortcut and Insert Child at End on `Alt+I`.
- **[Ten-row jump history noise]** Holding `Ctrl+Shift+PgDn` would add one history entry per press -> cap history, de-duplicate consecutive paths, and record only the final row of each press.
- **[Single-letter shortcut]** `t` could surprise users who expect type-to-search or a literal character -> scope it to tree focus with no inline editor, require no modifier for the basic menu, use Shift for the full selector, and document both alongside the other tree shortcuts.
- **[Filtered combo mismatch]** A specialized current type may not exist in the basic tuple -> append the current canonical type to the basic menu so the combo still reflects the row.
- **[Read-only type cell]** The current row may exist while its Type cell is not editable -> check the model flag before entering edit mode and leave the tree unchanged on failure.
- **[Menu shortcut duplication]** Adding window-wide shortcuts for Move Up/Down or Navigation actions would collide with the tab-scoped shortcuts and could fire inside inline editors -> keep those menu actions display-only and leave key handling in the tab shortcuts/event filter.
- **[Disabled jumps while filtering]** Users may press a navigation key during a search and think it is broken -> show a clear `Clear filter to navigate` status message and keep Go To as the documented escape hatch.
- **[Bottom bar width]** A capped 50-item strip can still overflow horizontally -> use a horizontally scrollable strip with ellipsis counts, and center the window on the parent.
- **[History timing]** A 400 ms idle window is a heuristic -> make the interval a named constant and test run boundaries with a deterministic timer in unit tests.
- **[Inline editor conflicts]** `Alt+Up/Down` are meaningful in spin boxes and combo boxes -> event-filter only when the view or viewport owns focus, and ignore while the view is in an editing state.
- **[Platform Alt+Left/Right]** Some Linux window managers grab Alt+Left/Right -> the chosen browser-style map is documented; if a platform test shows interception, the fallback is a separate follow-up, not a silent key change.
- **[Large object picker]** An object can have a very large key count -> use a model-backed filtered list rather than one widget per key, and avoid rebuilding it on every keystroke.

## Migration Plan

1. Introduce the navigation controller, history and bars behind the existing tab composition, without changing file formats.
2. Add the Navigation menu, the bulk-navigation keys and the Actions menu entries, then rebind structural move and insert shortcuts.
3. Update the context menu labels, README and agent documentation in the same commit as the shortcut rebind.
4. Update shortcut tests and add navigation, bulk-row, insert-placement and type-shortcut tests before removing any temporary compatibility path.
5. No data migration or rollback script is needed; the change is in-process UI behavior only.

## Open Questions

None blocking. The display caps (50 parent-level items, 2 + 5 breadcrumb segments, 100 history entries) are named constants and can be tuned without changing the spec.

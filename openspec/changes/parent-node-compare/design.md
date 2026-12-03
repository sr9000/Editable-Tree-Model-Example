# Design

## Context

See `proposal.md` for motivation. The current implementation has three overlapping navigation surfaces:

- `BreadcrumbBar` at the top of each tab, with Go To, Go to Child and Copy Path.
- `ParentLevelBar` at the bottom of each tab, showing the parent and its siblings.
- A permanent status-bar message written by `documents/controllers/status.py` that repeats the qualified path and shows type/size.

`JsonTabNavigationController` already owns selection, history, filter guards and the tree-scoped key handling. `BreadcrumbBar` already owns root-to-current segment construction, capping and overflow. The change removes the two redundant surfaces and extends the remaining one.

## Goals / Non-Goals

**Goals:**

- Make the status-area parent-nodes line the single path display.
- Preserve a relative child path across parent-node jumps so the same branch can be compared under different parents.
- Provide a keyboard-native equivalent of the parent-nodes segment menu.
- Keep the tree, navigation history and child pickers as the existing selection mechanisms.

**Non-Goals:**

- Split view or simultaneous side-by-side trees.
- Reworking the application Navigation menu into a parent-nodes menu.
- Changing type inference, editing, undo or validation behavior.
- Persisting the comparison path across application restarts.

## Decisions

### 1. Comparison path is a typed step list, not a row-index tuple

A per-tab `ComparisonPath` records the active parent depth and the steps below that parent. Each step is either:

- `key` for an object level, carrying the child key name.
- `index` for an array level, carrying the child row index.

This is necessary because sibling objects may order keys differently. Reusing the existing path tuple would silently compare different keys.

Alternative considered: keep the raw index tuple. Rejected because it breaks the main comparison use case for objects.

### 2. Remembered paths are scoped to the active parent level

`ComparisonPath` stores `anchor_depth` and the remembered steps. A parent-node jump at the same depth reuses the remembered steps even when the last jump selected only a prefix. A jump at a different depth re-bases the steps from the current node relative to that depth. This keeps a failed deep match recoverable on a later sibling without requiring an absolute path model.

The controller stores the path on `JsonTabNavigationController`, so it is per tab and disappears when the tab is destroyed. A selection outside the parent-node actions clears it.

### 3. Path application walks by type and stops at the deepest prefix

A pure helper module, `documents/controllers/navigation_paths.py`, owns:

- `relative_steps(...)`: build key/index steps from a parent path to the current path.
- `apply_steps(...)`: walk the target parent by key name for objects and by index for arrays; stop at the first missing step or type mismatch; return the deepest valid path.

Keeping this out of `navigation.py` makes the comparison rules unit-testable without a live tree.

### 4. The segment menu delegates to controller methods

`BreadcrumbBar` remains responsible for the menu layout and labels. It asks the navigation controller for:

- the immediate sibling label and path,
- whether a sibling or child action is available,
- Go To This Node, Prev, Next, Sibling and Child.

The controller owns filter clearing, remembered-path handling, selection, history and centering. This preserves the current separation: the widget renders and emits intent; the controller changes the document selection.

`Go To Child` and `Go To Sibling` reuse the existing child pickers. The pickers gain an optional initial selection:

- object picker: select the matching key and scroll it to the center of the list,
- array picker: start the spin box at the matching index.

`Go To Sibling` invokes the child picker on the segment's parent with the segment preselected. `Go To Child` invokes it on the segment, preselecting the first remembered step when it matches a child.

### 5. Parent mode tracks a depth, not a path

`JsonTabNavigationController` stores `_parent_mode_depth: int | None`. The active parent is `current_path[:depth]`. This survives sibling switches because the depth stays fixed while the path changes.

`Ctrl+Alt+Left` decreases the depth; `Ctrl+Alt+Right` increases it, clamped to the current path length. The first `Ctrl+Alt+Left` selects the immediate parent. Plain `Up`/`Down` are intercepted only while the mode is active and call the same parent-sibling jump used by the menu.

The mode is exited by `Esc`, by a tree click, or by any navigation that is not a parent-node action. The existing `on_current_changed` hook is used with a short-lived preserve flag so parent-node jumps do not clear the mode or the comparison path.

### 6. Status area holds a stack of per-tab parent-nodes lines

`MainWindow` creates a `QStackedWidget` and adds it as a normal widget to `statusBar` with stretch. `TabLifecyclePresenter` adds each tab's `BreadcrumbBar` page when the tab is created, switches to it on tab change, and removes/deletes it when the tab closes.

This keeps the existing per-tab `BreadcrumbBar` ownership and tests, instead of introducing a single global bar that must rebind every signal. It also keeps transient status messages working: a normal `QStatusBar` widget is hidden while a temporary message is shown, which matches the old permanent-message behavior.

Alternative considered: one global breadcrumb rebound on tab change. Rejected because it would require rewiring selection/model signals and would discard per-tab state.

### 7. Type and size move from the permanent message to the line

`size_hint_for_item` moves out of `documents/controllers/status.py` into the breadcrumb presentation layer, or into a small shared presentation helper. `BreadcrumbBar` renders the hint as a muted suffix after the current segment. This preserves the `binary-data-types` requirement that decoded size is reported in the status bar while removing the duplicate path text.

`show_permanent_message` and its callback plumbing are removed because this was their only caller; transient `show_status` remains.

### 8. The active segment is always visible

The breadcrumb's capping logic is extended from one hidden middle group to multiple groups. The visible set is the two leading segments, the five trailing segments, and the active segment when it is outside those ranges. Each gap gets its own overflow button. This guarantees the keyboard mode highlight is visible even for deep paths.

## Risks / Trade-offs

- **`Ctrl+Alt+Left/Right` may be intercepted by the desktop environment** (workspace switching) → keep the key handling inside the tree event filter, document the shortcut, and treat it as a configurable expectation rather than relying on a global system shortcut.
- **A normal widget in `QStatusBar` is hidden while a temporary message is shown** → this matches the old permanent path message disappearing during transient messages; the line returns when the message clears.
- **Path comparison by key name can pick the wrong node if an object contains duplicate keys** → JSON objects should not have duplicate keys; use the first match and rely on the existing model validation for duplicates.
- **A remembered path may no longer be valid after structural edits or undo** → `apply_steps` already falls back to the deepest valid prefix; structural edits also trigger selection changes that clear the comparison path.
- **Clamping the active depth after a truncated jump loses the original comparison level** → the mode stays on the deepest available ancestor and re-bases there; the remembered path is still available while the level remains valid.
- **Moving breadcrumb ownership into the status bar could disturb focus or layout** → keep each bar per-tab, use a frameless stack page, and test tab add/switch/close explicitly.

## Migration Plan

No data or settings migration is required. The change is UI-local:

1. Remove the bottom bar and permanent status path.
2. Move the breadcrumb into the status-bar stack.
3. Add the comparison-path and keyboard-mode behavior.
4. Update regression tests and documentation.

Rollback is a code revert; no persisted state changes.

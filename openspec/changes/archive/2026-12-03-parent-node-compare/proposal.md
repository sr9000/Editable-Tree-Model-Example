# Proposal

## Why

The bottom parent-level strip duplicates information already available from the breadcrumb and is not useful in practice. The status bar also repeats the current path that the breadcrumb already shows. At the same time, comparing the same relative path under different parents still requires repeated manual navigation, and the breadcrumb actions have no keyboard-native equivalent.

## What Changes

- Remove the bottom parent-level strip and its navigation controller hook.
- Move the parent-nodes/breadcrumb line into the main status bar, showing the current tab's line.
- Remove the permanent current-node path text from the status bar. Keep type and size as a muted hint on the parent-nodes line so binary decoded size remains visible.
- Replace the breadcrumb segment menu with:
  - Go To This Node
  - Go To Prev (name) / Go To Next (name)
  - Go To Sibling
  - Go To Child
- Preserve the child path across parent-node jumps:
  - Object levels match by key name; array levels match by index.
  - If a target lacks part of the path, select the deepest existing prefix but remember the original path for later parent switches.
  - Go To This Node selects the ancestor and clears the comparison path.
  - Any non-parent selection clears the comparison path.
- Add a keyboard parent-navigation mode:
  - `Ctrl+Alt+Left` / `Ctrl+Alt+Right` move the active parent level.
  - Plain `Up` / `Down` switches that parent to its previous/next sibling while preserving the comparison path.
  - The active parent segment is highlighted and always visible in the breadcrumb.
  - `Esc` or any other navigation exits the mode.
- Keep direct breadcrumb clicks as Go To This Node behavior.
- Split view is explicitly out of scope.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tree-navigation`: removes the bottom parent-level bar requirement, moves and expands the breadcrumb requirement, adds path-preserving parent jumps and the keyboard parent-navigation mode, and updates filter interactions.

## Impact

- `documents/widgets/parent_level_bar.py` removed; `documents/widgets/breadcrumb_bar.py` and `documents/widgets/child_picker.py` expanded.
- `documents/controllers/navigation.py` and a new path-preservation helper gain comparison-path and parent-mode state.
- `documents/composition/setup.py`, `documents/states/view_state.py`, `ui/json_tab.ui`, and `ui/json_tab_ui.py` lose the breadcrumb and parent-bar hosts.
- `app/main_window.py` and `app/tab_lifecycle.py` gain a status-bar stack that shows the current tab's parent-nodes line.
- `documents/controllers/status.py` loses the permanent current-node message; type/size moves to the breadcrumb hint.
- Tests for the parent bar and permanent status message are replaced with comparison-path, keyboard-mode, and status-bar tests.
- README and agent documentation are updated.

# tree-navigation Specification

## Purpose
Provide fast, predictable keyboard and visual navigation through very large structured-data trees, so users can move between levels, retrace jumps and reach a node without scrolling through the whole document.

## Requirements

### Requirement: Sibling walk stays at the current level and bubbles out at its edges

The system SHALL move the current row to the next or previous sibling when one exists. When no sibling exists in that direction, it SHALL apply the configured boundary rule rather than wrapping. The current column SHALL be preserved when the target row supports it, and a multi-row selection SHALL collapse to the row being navigated.

#### Scenario: Next sibling
- **WHEN** the current row has a following sibling and the user requests the next same-level row
- **THEN** the following sibling becomes the current row

#### Scenario: Next bubbles to the parent's following sibling
- **WHEN** the current row is the last child of its parent and the parent has a following sibling
- **THEN** the parent's following sibling becomes the current row

#### Scenario: Previous sibling
- **WHEN** the current row has a preceding sibling and the user requests the previous same-level row
- **THEN** the preceding sibling becomes the current row

#### Scenario: Previous backs up to the parent first
- **WHEN** the current row is the first child of its parent and the user requests the previous same-level row
- **THEN** the parent becomes the current row

#### Scenario: Previous continues at the parent's level
- **WHEN** the current row is a parent reached by the previous-same-level action and that parent has a preceding sibling
- **THEN** the parent's preceding sibling becomes the current row

#### Scenario: Edge of the tree
- **WHEN** no sibling or parent's sibling exists in the requested direction
- **THEN** the current row does not change

### Requirement: The user can move directly to the parent node

The system SHALL provide a navigation action that selects the current row's parent, reveals it, and leaves the current column selected when valid. The action SHALL do nothing when the current row is the document root.

#### Scenario: Move to parent
- **WHEN** the current row is a child and the user invokes go-to-parent
- **THEN** the parent row becomes the current row and is scrolled into view

#### Scenario: Parent at the root
- **WHEN** the current row is the document root and the user invokes go-to-parent
- **THEN** the current row remains the root

### Requirement: The user can select a child by name or array index

The system SHALL provide a go-to-child action for container nodes. For objects it SHALL present a filterable list of direct child names. For arrays it SHALL request an index in the range `0` to `child_count - 1` and show a preview of the target child. Selecting a child SHALL reveal it and make it current. The action SHALL report a status message for leaves and for invalid or out-of-range indices.

#### Scenario: Object child by name
- **WHEN** the current row is an object and the user selects a child name from the picker
- **THEN** that child becomes the current row and its ancestors are expanded

#### Scenario: Array child by index
- **WHEN** the current row is an array and the user enters an index inside the valid range
- **THEN** the child at that index becomes the current row and its ancestors are expanded

#### Scenario: Array index out of range
- **WHEN** the current row is an array and the user enters an index outside the valid range
- **THEN** no selection changes and a status message reports the invalid index

#### Scenario: Leaf has no children
- **WHEN** the current row is a leaf and the user invokes go-to-child
- **THEN** no picker opens and a status message reports that there are no children

### Requirement: The user can move backward and forward through node history

The system SHALL maintain a per-tab node history with a bounded capacity. A deliberate navigation jump SHALL append its target, and a new jump after moving backward SHALL discard the forward entries. Back and forward SHALL move through the recorded nodes without appending new entries. Missing or deleted nodes SHALL be skipped. Loading or resetting a document SHALL clear the history and seed it with the current node.

#### Scenario: Back returns to the previous jump
- **WHEN** the user jumps to node B from node A and then invokes history back
- **THEN** node A becomes current

#### Scenario: Forward returns to the discarded branch
- **WHEN** the user moves back to node A and then invokes history forward
- **THEN** the node that was current before the back operation becomes current

#### Scenario: New jump discards forward history
- **WHEN** the user moves back and then performs a new deliberate jump
- **THEN** history forward no longer returns to the previously discarded node

#### Scenario: Deleted history node is skipped
- **WHEN** a history entry refers to a node that no longer exists
- **THEN** the history walk skips that entry and continues to the next valid one

#### Scenario: Document reload clears history
- **WHEN** the document is loaded or the tree model is reset
- **THEN** prior history is discarded and the current node seeds a new history

### Requirement: Arrow-key runs and paging create bounded history landmarks

The system SHALL record the origin of a contiguous Up/Down arrow-key run, the first node reached after crossing into a different parent, and the final node when the run ends or the direction changes. It SHALL record every PgUp, PgDn, `Ctrl+Shift+PgUp` and `Ctrl+Shift+PgDn` press as one navigation event. It SHALL NOT record Left/Right column moves.

#### Scenario: Up or Down run start
- **WHEN** the user begins an Up or Down arrow-key run from a node not already recorded as the current history entry
- **THEN** the origin node is recorded before the run continues

#### Scenario: Parent boundary during a run
- **WHEN** an Up or Down run moves from one parent to a different parent
- **THEN** the first node in the new parent is recorded

#### Scenario: Run ends
- **WHEN** an Up or Down run ends by idle timeout or a direction change
- **THEN** the final node of that run is recorded

#### Scenario: Paging is always recorded
- **WHEN** the user presses PgUp, PgDn, `Ctrl+Shift+PgUp` or `Ctrl+Shift+PgDn`
- **THEN** the resulting node is recorded as one navigation event

#### Scenario: Column movement is not recorded
- **WHEN** the user moves between the name, type and value columns on the same row
- **THEN** no history entry is created

### Requirement: Parent-boundary jumps select the first or last sibling

The system SHALL bind `Ctrl+Shift+Home` and `Ctrl+Shift+End` to select the first and last child of the current row's parent, preserving the current column. It SHALL do nothing when the current row is the root and SHALL be disabled while the filter is active.

#### Scenario: Jump to the first sibling
- **WHEN** the current row is a child and the user presses `Ctrl+Shift+Home`
- **THEN** the first child of the current row's parent becomes current

#### Scenario: Jump to the last sibling
- **WHEN** the current row is a child and the user presses `Ctrl+Shift+End`
- **THEN** the last child of the current row's parent becomes current

#### Scenario: Parent-boundary jump at the root
- **WHEN** the current row is the root and the user presses `Ctrl+Shift+Home` or `Ctrl+Shift+End`
- **THEN** the current row does not change

#### Scenario: Parent-boundary jump while filtered
- **WHEN** the filter contains text and the user presses `Ctrl+Shift+Home` or `Ctrl+Shift+End`
- **THEN** no navigation occurs and a status message asks the user to clear the filter

### Requirement: Ten-row jumps move by visible rows

The system SHALL bind `Ctrl+Shift+PgUp` and `Ctrl+Shift+PgDn` to move the current row by ten visible rows in that direction, clamped to the first or last visible row. Each jump SHALL be recorded as one history event. The jumps SHALL operate inside the filtered view.

#### Scenario: Jump up ten rows
- **WHEN** the current row has at least ten visible rows above it and the user presses `Ctrl+Shift+PgUp`
- **THEN** the row ten visible rows above becomes current

#### Scenario: Jump down ten rows
- **WHEN** the current row has at least ten visible rows below it and the user presses `Ctrl+Shift+PgDn`
- **THEN** the row ten visible rows below becomes current

#### Scenario: Ten-row jump clamps at the edge
- **WHEN** fewer than ten visible rows remain in the requested direction
- **THEN** the first or last visible row becomes current without wrapping

#### Scenario: Ten-row jump while filtered
- **WHEN** the filter contains text and the user presses `Ctrl+Shift+PgUp` or `Ctrl+Shift+PgDn`
- **THEN** the current row moves within the filtered view and the target is recorded once in history

### Requirement: The top breadcrumb reflects the current path and supports jumping

The system SHALL display a breadcrumb from the document root to the current node. Object segments SHALL show their key names and array segments SHALL show their index. The current segment SHALL be visually distinct and SHALL NOT navigate. Clicking an ancestor segment SHALL reveal and select that node. The breadcrumb SHALL expose Go To, Go to Child and Copy Path actions for its segments.

#### Scenario: Breadcrumb updates with selection
- **WHEN** the current row changes to a descendant
- **THEN** the breadcrumb shows the full root-to-current path with array indices where applicable

#### Scenario: Clicking an ancestor
- **WHEN** the user clicks an ancestor segment in the breadcrumb
- **THEN** that ancestor becomes the current row and is scrolled into view

#### Scenario: Breadcrumb Go To clears the filter
- **WHEN** the filter is active and the user invokes Go To on a breadcrumb segment
- **THEN** the filter is cleared, the node is revealed and it becomes the current row

#### Scenario: Deep path overflow
- **WHEN** the path is longer than the breadcrumb display limit
- **THEN** the system elides the middle segments and makes the hidden segments available through an overflow control

### Requirement: The bottom bar shows the parent level without enumerating it

The system SHALL display the current node's parent together with the parent's siblings in a bottom bar. When that level exceeds the display limit, the bar SHALL render a bounded window centered on the parent and indicate that more items exist on either side. The parent SHALL be visually highlighted. Clicking a sibling SHALL select and scroll to it without changing expansion state.

#### Scenario: Parent level is shown
- **WHEN** the current row is a child of a node with siblings
- **THEN** the bottom bar shows the parent and its siblings, with the parent highlighted

#### Scenario: Large parent level is capped
- **WHEN** the parent's level contains more items than the display limit
- **THEN** the bar renders only a bounded window around the parent and indicates the omitted items

#### Scenario: Clicking a parent-level sibling
- **WHEN** the user clicks a sibling in the bottom bar
- **THEN** that sibling becomes the current row and is scrolled into view

#### Scenario: No parent level to show
- **WHEN** the current row is the root or its parent has no siblings
- **THEN** the bottom bar is hidden

### Requirement: New navigation jumps are disabled while the filter is active

While the filter box contains text, the system SHALL disable the structural navigation jumps: sibling walking, parent-boundary jumps, go-to-parent, go-to-child, breadcrumb navigation, history back/forward, and their Navigation menu actions. It SHALL allow Up/Down, PgUp/PgDn and `Ctrl+Shift+PgUp/PgDn` to move within the filtered view. The existing Go To action SHALL remain available as the explicit way to clear the filter and jump to a node.

#### Scenario: Sibling jump while filtered
- **WHEN** the filter contains text and the user requests a sibling jump
- **THEN** no navigation occurs and a status message asks the user to clear the filter

#### Scenario: Row navigation while filtered
- **WHEN** the filter contains text and the user presses Up, Down, PgUp, PgDn, `Ctrl+Shift+PgUp` or `Ctrl+Shift+PgDn`
- **THEN** the current row moves within the filtered view as before

#### Scenario: Parent-boundary jump while filtered
- **WHEN** the filter contains text and the user requests a parent-boundary jump
- **THEN** no navigation occurs and a status message asks the user to clear the filter

#### Scenario: Go To is the escape hatch
- **WHEN** the filter contains text and the user invokes Go To on a result
- **THEN** the filter is cleared and the target node becomes current

### Requirement: The application menu bar exposes the navigation actions

The system SHALL provide a top-level Navigation menu in the application menu bar with the same actions as the tree context submenu. Each action SHALL operate on the current tab and display its shortcut.

#### Scenario: Navigation menu lists every action
- **WHEN** a tab is open and the current row is valid
- **THEN** the Navigation menu lists Go to Parent, Previous Sibling, Next Sibling, First Sibling, Last Sibling, Go to Child, Up 10 Rows, Down 10 Rows, Back and Forward with their shortcut labels

#### Scenario: Navigation menu action runs on the current tab
- **WHEN** the user chooses Go to Parent from the Navigation menu
- **THEN** the current tab's go-to-parent behavior runs

### Requirement: Navigation menu actions follow availability

Navigation menu actions SHALL be disabled when no tab or current row exists. Structural jumps SHALL be disabled while filtering; the ten-row actions SHALL remain enabled and operate on visible rows. History actions SHALL be disabled when that direction is empty.

#### Scenario: Navigation menu is disabled without a current row
- **WHEN** no tab is open or the current row is invalid
- **THEN** the Navigation menu actions are disabled

#### Scenario: Structural jump actions are disabled while filtering
- **WHEN** the filter box contains text
- **THEN** the parent, sibling, boundary, child and history actions are disabled

#### Scenario: Ten-row actions remain enabled while filtering
- **WHEN** the filter box contains text
- **THEN** the Up 10 Rows and Down 10 Rows actions remain enabled

#### Scenario: History actions follow history availability
- **WHEN** the tab has no back or forward destination
- **THEN** the corresponding history action is disabled

### Requirement: Navigation keys are conflict-free and scoped to the tree

The system SHALL bind `Ctrl+Down` and `Ctrl+Up` to the sibling walk, `Alt+Up` to go-to-parent, `Alt+Down` to go-to-child, and `Alt+Left` and `Alt+Right` to history back and forward. The context menu and Navigation menu SHALL expose these actions with their shortcut labels. All new navigation shortcuts SHALL be inactive while an inline cell editor is open.

#### Scenario: New navigation shortcuts
- **WHEN** the tree has focus and no cell editor is open
- **THEN** the documented navigation shortcuts perform their actions

#### Scenario: Inline editor owns the keys
- **WHEN** an inline cell editor is open
- **THEN** navigation shortcuts do not fire and the editor receives its normal key handling

#### Scenario: Menu discoverability
- **WHEN** the user opens the tree context menu on a row or the application Navigation menu
- **THEN** the parent, sibling, boundary, ten-row, child and history actions are listed with their shortcut labels

### Requirement: Structural move and promote keys are explicit

The system SHALL bind structural Move Up and Move Down to `Ctrl+Shift+Up` and `Ctrl+Shift+Down`. It SHALL keep promote-out on `Ctrl+Alt+Up` and `Ctrl+Alt+Down`.

#### Scenario: Structural move rebind
- **WHEN** the user presses `Ctrl+Shift+Up` or `Ctrl+Shift+Down`
- **THEN** the selected rows move up or down, preserving the existing move behavior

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

The system SHALL provide a go-to-child action for container nodes. For objects it SHALL present a filterable list of direct child names. For arrays it SHALL request an index in the configured display base and show a preview of the target child in that base. Selecting a child SHALL reveal it and make it current. The action SHALL report a status message for leaves and for invalid or out-of-range indices.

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

### Requirement: New navigation jumps are disabled while the filter is active

While the filter box contains text, the system SHALL disable the structural navigation jumps — sibling walking, parent-boundary jumps, go-to-parent, go-to-child, go-to-sibling, navbar navigation, history back/forward, keyboard parent mode — and their Navigation menu actions. It SHALL allow Up/Down, PgUp/PgDn and `Ctrl+Shift+PgUp/PgDn` within the filtered view. The search-result Go To and Go to Selector actions SHALL remain available to clear the filter and jump.

#### Scenario: Sibling jump while filtered
- **WHEN** the filter contains text and the user requests a sibling jump
- **THEN** no navigation occurs and a status message asks the user to clear the filter

#### Scenario: Row navigation while filtered
- **WHEN** the filter contains text and the user presses Up, Down, PgUp, PgDn, `Ctrl+Shift+PgUp` or `Ctrl+Shift+PgDn`
- **THEN** the current row moves within the filtered view as before

#### Scenario: Parent-boundary jump while filtered
- **WHEN** the filter contains text and the user requests a parent-boundary jump
- **THEN** no navigation occurs and a status message asks the user to clear the filter

#### Scenario: Parent-nodes click while filtered
- **WHEN** the filter contains text and the user clicks a navbar item
- **THEN** no navigation occurs and a status message asks the user to clear the filter

#### Scenario: Keyboard parent mode while filtered
- **WHEN** the filter contains text and the user requests the keyboard parent mode
- **THEN** no mode starts and a status message asks the user to clear the filter

#### Scenario: Go To is the escape hatch
- **WHEN** the filter contains text and the user invokes Go To on a result
- **THEN** the filter is cleared and the target node becomes current

#### Scenario: Go to Selector is the escape hatch
- **WHEN** the filter contains text and the user invokes Go to Selector with a valid selector
- **THEN** the filter is cleared and the selector's node becomes current

### Requirement: The application menu bar exposes the navigation actions

The system SHALL provide a top-level Navigation menu in the application menu bar. It SHALL contain the row-local jumps also offered by the tree context submenu plus Back, Forward, Go to Selector, Up 10 Rows and Down 10 Rows, grouped in that order. Each action SHALL operate on the current tab and display its shortcut.

#### Scenario: Navigation menu lists every action
- **WHEN** a tab is open
- **THEN** the Navigation menu lists Back, Forward, Go to Selector, Go to Parent, Go to Child, Go to Sibling, Previous Sibling, Next Sibling, First Sibling, Last Sibling, Up 10 Rows and Down 10 Rows with their shortcut labels

#### Scenario: Navigation menu groups the actions
- **WHEN** the Navigation menu opens
- **THEN** Back, Forward and Go to Selector form the first group; Go to Parent and Go to Child form the second; Go to Sibling, Previous Sibling, Next Sibling, First Sibling and Last Sibling form the third; and Up 10 Rows and Down 10 Rows form the last

#### Scenario: Navigation menu action runs on the current tab
- **WHEN** the user chooses Go to Parent from the Navigation menu
- **THEN** the current tab's go-to-parent behavior runs

### Requirement: Navigation menu actions follow availability

Navigation menu actions SHALL be disabled when no tab or current row exists, except Go to Selector, which SHALL be enabled whenever a tab is open. Structural jumps SHALL be disabled while filtering; the ten-row actions SHALL remain enabled and operate on visible rows. Go to Selector SHALL remain enabled while filtering. History actions SHALL be disabled when that direction is empty.

#### Scenario: Navigation menu is disabled without a current row
- **WHEN** no tab is open or the current row is invalid
- **THEN** the row-local navigation actions are disabled

#### Scenario: Go to Selector is available with a tab
- **WHEN** a tab is open but the current row is invalid
- **THEN** Go to Selector remains enabled

#### Scenario: Structural jump actions are disabled while filtering
- **WHEN** the filter box contains text
- **THEN** the parent, sibling, boundary, child and history actions are disabled

#### Scenario: Go to Selector remains enabled while filtering
- **WHEN** the filter box contains text
- **THEN** Go to Selector remains enabled and clears the filter when it jumps

#### Scenario: Ten-row actions remain enabled while filtering
- **WHEN** the filter box contains text
- **THEN** the Up 10 Rows and Down 10 Rows actions remain enabled

#### Scenario: History actions follow history availability
- **WHEN** the tab has no back or forward destination
- **THEN** the corresponding history action is disabled

### Requirement: Navigation keys are conflict-free and scoped to the tree

The system SHALL bind `Ctrl+Down` and `Ctrl+Up` to the sibling walk, `Alt+Up` to go-to-parent, `Alt+Down` to go-to-child, `Alt+G` to go-to-sibling, `Ctrl+G` to go-to-selector, and `Alt+Left` and `Alt+Right` to history back and forward. The context menu and Navigation menu SHALL expose these actions with their shortcut labels. Tree-scoped navigation shortcuts SHALL be inactive while an inline cell editor is open.

#### Scenario: New navigation shortcuts
- **WHEN** the tree has focus and no cell editor is open
- **THEN** the documented navigation shortcuts perform their actions

#### Scenario: Inline editor owns the keys
- **WHEN** an inline cell editor is open
- **THEN** navigation shortcuts do not fire and the editor receives its normal key handling

#### Scenario: Menu discoverability
- **WHEN** the user opens the tree context menu on a row
- **THEN** the Navigation submenu lists the parent, child and sibling actions with their shortcut labels, including `Alt+G` for Go to Sibling

#### Scenario: Global selector shortcut
- **WHEN** the main window has focus in any widget and the user presses `Ctrl+G`
- **THEN** the Go to Selector dialog opens for the current tab

### Requirement: Structural move and promote keys are explicit

The system SHALL bind structural Move Up and Move Down to `Ctrl+Shift+Up` and `Ctrl+Shift+Down`. It SHALL keep promote-out on `Ctrl+Alt+Up` and `Ctrl+Alt+Down`.

#### Scenario: Structural move rebind
- **WHEN** the user presses `Ctrl+Shift+Up` or `Ctrl+Shift+Down`
- **THEN** the selected rows move up or down, preserving the existing move behavior

### Requirement: Parent-node jumps preserve the relative child path

When a jump starts from a navbar item, the system SHALL re-apply the path below that item under the target parent. Object levels SHALL match by key name and array levels SHALL match by index. If a step is missing under the target, the deepest existing prefix SHALL become current.

#### Scenario: Object key path is preserved across a sibling switch
- **GIVEN** the current path is `$.a.b.c.d` and the user chooses Go To Next on the `$.a.b` navbar item
- **WHEN** the target sibling is `$.a.e` and it contains keys `c` and `d`
- **THEN** `$.a.e.c.d` becomes current

#### Scenario: Object key order does not affect the preserved path
- **GIVEN** the current path is `$.a.b.c` and the target parent contains the same keys in a different order
- **WHEN** the user switches to that parent from the navbar
- **THEN** the child reached by following key `b`, then key `c`, becomes current

#### Scenario: Array index path is preserved
- **GIVEN** the current path is `$.a[0].x` and the user chooses Go To Next on the `$.a[0]` navbar item
- **WHEN** the target sibling is `$.a[1]` and it has a child `x`
- **THEN** `$.a[1].x` becomes current

#### Scenario: Missing step selects the deepest existing prefix
- **GIVEN** the current path is `$.a.b.c.d` and the user chooses Go To Next on the `$.a.b` navbar item
- **WHEN** the target sibling is `$.a.e` and it contains `c` but not `d`
- **THEN** `$.a.e.c` becomes current

#### Scenario: Mixed object and array levels are preserved
- **GIVEN** the current path is `$.a[0].b.c` and the target parent has an array `[0]` with an object `b`
- **WHEN** the user switches parents from the navbar
- **THEN** the target path is built by matching the array index and then the object keys

### Requirement: The comparison path is remembered across parent switches

The relative path SHALL remain available to later parent-node jumps at the same parent level, even when a jump selected only a prefix. Changing the active parent level SHALL re-base the relative path to that level. Go To Prev, Go To Next, Go To Sibling and Go To Child SHALL use the remembered path.

#### Scenario: A later sibling with the full path jumps deep again
- **GIVEN** a parent switch selected `$.a.e.c` because `$.a.e` lacked `d`
- **WHEN** the user switches to `$.a.f`, which contains the full path `c.d`
- **THEN** `$.a.f.c.d` becomes current

#### Scenario: Changing the parent level re-bases the path
- **GIVEN** the current path is `$.a.b.c.d` and a comparison path exists for the `$.a.b` segment
- **WHEN** the user moves the active parent to `$.a` and switches parents there
- **THEN** the child path below `$.a` is used for the jump

#### Scenario: The child picker replaces the first remembered step
- **GIVEN** the remembered path below `$.a.b` is `c.d`
- **WHEN** the user chooses child `x` with Go To Child on the `$.a.b` segment
- **THEN** `$.a.b.x.d` becomes current and the remembered path uses `x.d`

#### Scenario: The sibling picker uses the remembered path
- **GIVEN** the remembered path below `$.a.b` is `c.d`
- **WHEN** the user chooses sibling `e` from Go To Sibling
- **THEN** `$.a.e.c.d` becomes current

### Requirement: Go To This Node and other selections clear the comparison path

Go To This Node SHALL select the selected ancestor itself and clear the comparison path. A selection made outside the parent-node actions SHALL also clear it. Direct clicks on a navbar item SHALL behave like Go To This Node.

#### Scenario: Go To This Node drops the child suffix
- **GIVEN** the current path is `$.a.b.c.d`
- **WHEN** the user chooses Go To This Node on the `$.a.b` navbar item
- **THEN** `$.a.b` becomes current

#### Scenario: A direct click drops the child suffix
- **GIVEN** the current path is `$.a.b.c.d`
- **WHEN** the user clicks the `$.a.b` navbar item
- **THEN** `$.a.b` becomes current

#### Scenario: A tree selection clears the comparison path
- **GIVEN** a comparison path is remembered from a parent-node jump
- **WHEN** the user selects a different row in the tree
- **THEN** the remembered path is discarded

#### Scenario: Navigation outside the parent-nodes line clears the comparison path
- **GIVEN** a comparison path is remembered from a parent-node jump
- **WHEN** the user uses history, a child picker outside the navbar, or another navigation action
- **THEN** the remembered path is discarded

### Requirement: The navbar exposes per-item navigation actions

Each navbar item SHALL expose Go To This Node, Go To Prev, Go To Next, Go To Sibling, Go To Child and Copy Selector, separated into the specified groups. Prev and Next SHALL target only the immediate sibling and SHALL be disabled at a boundary. Sibling SHALL open the child picker on the item's parent, preselected to the item. Child SHALL open the child picker on the item's children. Copy Selector SHALL copy the item's canonical zero-based selector. Hidden middle items SHALL expose the same actions through nested overflow menus. The navbar SHALL NOT expose Copy Path.

#### Scenario: Menu lists the actions in order
- **WHEN** the user opens the context menu on a navbar item
- **THEN** the menu lists Go To This Node, a separator, Go To Prev, Go To Next, Go To Sibling, a separator, Go To Child, a separator, and Copy Selector

#### Scenario: Prev and Next name the target sibling
- **GIVEN** a navbar item has a previous sibling named `alpha`
- **WHEN** the context menu opens
- **THEN** the Go To Prev action reads `Go To Prev (alpha)`

#### Scenario: Boundary actions are disabled
- **GIVEN** a navbar item has no next sibling
- **WHEN** the context menu opens
- **THEN** the Go To Next action is disabled

#### Scenario: Sibling picker preselects the segment
- **GIVEN** the navbar item `$.a.b` is under the object `$.a`
- **WHEN** the user chooses Go To Sibling
- **THEN** the child picker lists `$.a`'s children and preselects `b`

#### Scenario: Child picker lists the segment's children
- **GIVEN** the navbar item is an object with children
- **WHEN** the user chooses Go To Child
- **THEN** the child picker lists that object's child names

#### Scenario: Copy Selector copies a zero-based selector
- **WHEN** the user chooses Copy Selector on a navbar item for the first array child
- **THEN** the clipboard contains a selector containing `[0]`, even when the display base is `1-based`

#### Scenario: Hidden items expose the same actions
- **WHEN** the user opens a hidden navbar item from the overflow menu
- **THEN** its nested menu lists the same actions as a visible item

#### Scenario: Copy Path is not offered
- **WHEN** the user opens the context menu on a navbar item
- **THEN** no Copy Path action is present

### Requirement: The navbar lives in the status bar

The system SHALL display the navbar in the main status bar for the current tab. It SHALL show root-to-current items with object key names and array indices, mark the current item, and show the navbar for the active tab when tabs change. The navbar SHALL show at most the configured number of items. Hidden middle items SHALL be available through nested overflow menus that expose the per-item actions, and the active parent item SHALL always remain visible.

#### Scenario: The current tab's line is shown
- **WHEN** a tab has a current row
- **THEN** its navbar is shown in the status bar

#### Scenario: Switching tabs switches the line
- **WHEN** the user activates another tab
- **THEN** the status bar shows that tab's navbar

#### Scenario: Current segment is distinct
- **WHEN** the navbar is built for a current node
- **THEN** the last item is visually distinct and does not navigate on click

#### Scenario: Deep paths use overflow
- **WHEN** the path is longer than the configured display limit
- **THEN** the middle items are elided and available through an overflow control whose entries are nested action menus

#### Scenario: Active parent stays visible
- **GIVEN** the keyboard parent mode is active on a navbar item that would otherwise be hidden
- **WHEN** the navbar is rendered
- **THEN** that item remains visible

#### Scenario: No current row hides the line
- **WHEN** the tab has no current row
- **THEN** the navbar is hidden

### Requirement: The navbar reports the current node type and size

The navbar SHALL show a muted hint with the current node's type and, when available, its size. The hint SHALL report the decoded size for binary types. Transient status messages SHALL remain available in the status bar.

#### Scenario: Text hint
- **WHEN** the current node is a string with three characters
- **THEN** the navbar shows a hint containing `string` and `3 chars`

#### Scenario: Container hint
- **WHEN** the current node is an object with three keys
- **THEN** the navbar shows a hint containing `object` and `3 keys`

#### Scenario: Binary decoded size
- **WHEN** the current node is a binary type
- **THEN** the navbar reports its decoded byte count

#### Scenario: Transient messages still work
- **WHEN** an operation reports a transient status message
- **THEN** the message is shown in the status bar

### Requirement: Keyboard parent mode navigates ancestor levels

The system SHALL bind `Ctrl+Alt+Left` and `Ctrl+Alt+Right` to move the active parent level toward the root and toward the current node. While the mode is active, plain `Up` and `Down` SHALL select the previous and next sibling of that parent while preserving the comparison path. The active segment SHALL be highlighted. `Esc` or any other navigation SHALL exit the mode. The mode SHALL be disabled while the filter is active.

#### Scenario: Enter at the immediate parent
- **GIVEN** the current path is `$.a.b.c`
- **WHEN** the user presses `Ctrl+Alt+Left`
- **THEN** the `$.a.b` segment becomes the active parent

#### Scenario: Move the active parent level
- **GIVEN** the `$.a.b` segment is the active parent
- **WHEN** the user presses `Ctrl+Alt+Left`
- **THEN** the `$.a` segment becomes the active parent

#### Scenario: Move back toward the current node
- **GIVEN** the `$.a` segment is the active parent
- **WHEN** the user presses `Ctrl+Alt+Right`
- **THEN** the `$.a.b` segment becomes the active parent

#### Scenario: Up and Down switch the active parent
- **GIVEN** the `$.a.b` segment is the active parent and the current path is `$.a.b.c.d`
- **WHEN** the user presses `Down`
- **THEN** the next sibling of `$.a.b` becomes current and the path below it is preserved

#### Scenario: The current node is a valid active parent
- **GIVEN** the active parent is the current node
- **WHEN** the user presses `Up` or `Down`
- **THEN** the current node moves to its previous or next sibling without bubbling

#### Scenario: The active segment is highlighted
- **WHEN** the keyboard parent mode is active
- **THEN** the active segment is visually distinct from the other segments

#### Scenario: Escape exits the mode
- **WHEN** the keyboard parent mode is active and the user presses `Esc`
- **THEN** the mode ends and normal Up/Down row movement resumes

#### Scenario: Other navigation exits the mode
- **WHEN** the keyboard parent mode is active and the user performs another navigation action
- **THEN** the mode ends and the comparison path is cleared

#### Scenario: Filter disables the mode
- **WHEN** the filter contains text and the user presses `Ctrl+Alt+Left` or `Ctrl+Alt+Right`
- **THEN** no parent mode starts and a status message asks the user to clear the filter

### Requirement: The tree context Navigation submenu is row-local

The tree context menu's Navigation submenu SHALL list only row-local jumps, in this order: Go to Parent, Go to Child, Go to Sibling, Previous Sibling, Next Sibling, First Sibling, Last Sibling. It SHALL NOT list Up 10 Rows, Down 10 Rows, Back or Forward; those remain in the application Navigation menu and on their keyboard shortcuts.

#### Scenario: Context submenu lists the row-local jumps in order
- **WHEN** the user opens the tree context menu on a row
- **THEN** its Navigation submenu lists Go to Parent, Go to Child, Go to Sibling, Previous Sibling, Next Sibling, First Sibling and Last Sibling in that order

#### Scenario: Context submenu omits document-wide actions
- **WHEN** the user opens the tree context menu on a row
- **THEN** its Navigation submenu does not list Up 10 Rows, Down 10 Rows, Back or Forward

### Requirement: The user can go to a sibling with a picker

The system SHALL provide a go-to-sibling action that opens the child picker for the current node's parent, preselected to the current node. Choosing an entry SHALL reveal and select that sibling. The action SHALL do nothing when the current node is the document root. The picker SHALL use the configured array index display base.

#### Scenario: Object sibling picker
- **WHEN** the current node is a key in an object and the user invokes go-to-sibling
- **THEN** the picker lists the parent object's child names and preselects the current key

#### Scenario: Array sibling picker
- **WHEN** the current node is an element of an array and the user invokes go-to-sibling
- **THEN** the picker uses the configured array index base and preselects the current position

#### Scenario: Chosen sibling becomes current
- **WHEN** the user chooses a sibling from the picker
- **THEN** that sibling becomes the current row and its ancestors are expanded

#### Scenario: Root has no siblings
- **WHEN** the current node is the document root
- **THEN** go-to-sibling does nothing

#### Scenario: Alt+G opens the sibling picker
- **WHEN** the tree has focus and the user presses `Alt+G`
- **THEN** the go-to-sibling picker opens for the current node

### Requirement: The user can go to a node by selector

The system SHALL provide a Go to Selector action bound to `Ctrl+G`. It SHALL open a dialog with a selector input, prefilled with the current node's canonical selector, and SHALL jump to the selector's node in the current tab when the input is valid. Invalid input SHALL show an inline error and leave the dialog open. A successful jump SHALL clear an active filter. The action SHALL be available whenever a tab is open.

#### Scenario: Valid selector jumps
- **WHEN** the user enters a valid selector and confirms
- **THEN** the node it identifies becomes current and its ancestors are expanded

#### Scenario: Selector jump clears the filter
- **WHEN** the filter contains text and the user jumps with a valid selector
- **THEN** the filter is cleared before the target node becomes current

#### Scenario: Invalid selector keeps the dialog open
- **WHEN** the user confirms an input that is malformed or does not resolve
- **THEN** the dialog remains open and shows an inline error

#### Scenario: Dialog is prefilled with the current selector
- **WHEN** the dialog opens on a node whose selector is `$.a[0].b`
- **THEN** the input contains `$.a[0].b`

#### Scenario: Root is not shown
- **WHEN** the document root row is hidden and the user enters `$`
- **THEN** no selection changes and a status message reports that the root is not shown

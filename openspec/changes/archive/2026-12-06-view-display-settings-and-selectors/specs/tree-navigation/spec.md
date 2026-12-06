# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: The parent-nodes line exposes per-segment navigation actions`
- TO: `### Requirement: The navbar exposes per-item navigation actions`

- FROM: `### Requirement: The parent-nodes line lives in the status bar`
- TO: `### Requirement: The navbar lives in the status bar`

- FROM: `### Requirement: The parent-nodes line reports the current node type and size`
- TO: `### Requirement: The navbar reports the current node type and size`

## MODIFIED Requirements

### Requirement: New navigation jumps are disabled while the filter is active

While the filter box contains text, the system SHALL disable the structural navigation jumps: sibling walking, parent-boundary jumps, go-to-parent, go-to-child, navbar navigation, history back/forward, keyboard parent mode, and their Navigation menu actions. It SHALL allow Up/Down, PgUp/PgDn and `Ctrl+Shift+PgUp/PgDn` to move within the filtered view. The existing Go To action SHALL remain available as the explicit way to clear the filter and jump to a node.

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

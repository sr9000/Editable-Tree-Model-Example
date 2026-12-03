# Spec Delta

## ADDED Requirements

### Requirement: Parent-node jumps preserve the relative child path

When a jump starts from a segment of the parent-nodes line, the system SHALL re-apply the path below that segment under the target parent. Object levels SHALL match by key name and array levels SHALL match by index. If a step is missing under the target, the deepest existing prefix SHALL become current.

#### Scenario: Object key path is preserved across a sibling switch
- **GIVEN** the current path is `$.a.b.c.d` and the user chooses Go To Next on the `$.a.b` segment
- **WHEN** the target sibling is `$.a.e` and it contains keys `c` and `d`
- **THEN** `$.a.e.c.d` becomes current

#### Scenario: Object key order does not affect the preserved path
- **GIVEN** the current path is `$.a.b.c` and the target parent contains the same keys in a different order
- **WHEN** the user switches to that parent from the parent-nodes line
- **THEN** the child reached by following key `b`, then key `c`, becomes current

#### Scenario: Array index path is preserved
- **GIVEN** the current path is `$.a[0].x` and the user chooses Go To Next on the `$.a[0]` segment
- **WHEN** the target sibling is `$.a[1]` and it has a child `x`
- **THEN** `$.a[1].x` becomes current

#### Scenario: Missing step selects the deepest existing prefix
- **GIVEN** the current path is `$.a.b.c.d` and the user chooses Go To Next on the `$.a.b` segment
- **WHEN** the target sibling is `$.a.e` and it contains `c` but not `d`
- **THEN** `$.a.e.c` becomes current

#### Scenario: Mixed object and array levels are preserved
- **GIVEN** the current path is `$.a[0].b.c` and the target parent has an array `[0]` with an object `b`
- **WHEN** the user switches parents from the parent-nodes line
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

Go To This Node SHALL select the selected ancestor itself and clear the comparison path. A selection made outside the parent-node actions SHALL also clear it. Direct clicks on a parent-nodes segment SHALL behave like Go To This Node.

#### Scenario: Go To This Node drops the child suffix
- **GIVEN** the current path is `$.a.b.c.d`
- **WHEN** the user chooses Go To This Node on the `$.a.b` segment
- **THEN** `$.a.b` becomes current

#### Scenario: A direct click drops the child suffix
- **GIVEN** the current path is `$.a.b.c.d`
- **WHEN** the user clicks the `$.a.b` segment
- **THEN** `$.a.b` becomes current

#### Scenario: A tree selection clears the comparison path
- **GIVEN** a comparison path is remembered from a parent-node jump
- **WHEN** the user selects a different row in the tree
- **THEN** the remembered path is discarded

#### Scenario: Navigation outside the parent-nodes line clears the comparison path
- **GIVEN** a comparison path is remembered from a parent-node jump
- **WHEN** the user uses history, a child picker outside the line, or another navigation action
- **THEN** the remembered path is discarded

### Requirement: The parent-nodes line exposes per-segment navigation actions

Each parent-nodes segment SHALL expose Go To This Node, Go To Prev, Go To Next, Go To Sibling and Go To Child, separated into the specified groups. Prev and Next SHALL target only the immediate sibling and SHALL be disabled at a boundary. Sibling SHALL open the child picker on the segment's parent, preselected to the segment. Child SHALL open the child picker on the segment's children. The line SHALL NOT expose Copy Path.

#### Scenario: Menu lists the actions in order
- **WHEN** the user opens the context menu on a parent-nodes segment
- **THEN** the menu lists Go To This Node, a separator, Go To Prev, Go To Next, Go To Sibling, a separator, and Go To Child

#### Scenario: Prev and Next name the target sibling
- **GIVEN** a segment has a previous sibling named `alpha`
- **WHEN** the context menu opens
- **THEN** the Go To Prev action reads `Go To Prev (alpha)`

#### Scenario: Boundary actions are disabled
- **GIVEN** a segment has no next sibling
- **WHEN** the context menu opens
- **THEN** the Go To Next action is disabled

#### Scenario: Sibling picker preselects the segment
- **GIVEN** the segment `$.a.b` is under the object `$.a`
- **WHEN** the user chooses Go To Sibling
- **THEN** the child picker lists `$.a`'s children and preselects `b`

#### Scenario: Child picker lists the segment's children
- **GIVEN** the segment is an object with children
- **WHEN** the user chooses Go To Child
- **THEN** the child picker lists that object's child names

#### Scenario: Copy Path is not offered
- **WHEN** the user opens the context menu on a parent-nodes segment
- **THEN** no Copy Path action is present

### Requirement: The parent-nodes line lives in the status bar

The system SHALL display the parent-nodes line in the main status bar for the current tab. It SHALL show root-to-current segments with object key names and array indices, mark the current segment, and show the line for the active tab when tabs change. Hidden middle segments SHALL be available through overflow, and the active parent segment SHALL always remain visible.

#### Scenario: The current tab's line is shown
- **WHEN** a tab has a current row
- **THEN** its parent-nodes line is shown in the status bar

#### Scenario: Switching tabs switches the line
- **WHEN** the user activates another tab
- **THEN** the status bar shows that tab's segment line

#### Scenario: Current segment is distinct
- **WHEN** the line is built for a current node
- **THEN** the last segment is visually distinct and does not navigate on click

#### Scenario: Deep paths use overflow
- **WHEN** the path is longer than the display limit
- **THEN** the middle segments are elided and available through an overflow control

#### Scenario: Active parent stays visible
- **GIVEN** the keyboard parent mode is active on a segment that would otherwise be hidden
- **WHEN** the line is rendered
- **THEN** that segment remains visible

#### Scenario: No current row hides the line
- **WHEN** the tab has no current row
- **THEN** the parent-nodes line is hidden

### Requirement: The parent-nodes line reports the current node type and size

The parent-nodes line SHALL show a muted hint with the current node's type and, when available, its size. The hint SHALL report the decoded size for binary types. Transient status messages SHALL remain available in the status bar.

#### Scenario: Text hint
- **WHEN** the current node is a string with three characters
- **THEN** the line shows a hint containing `string` and `3 chars`

#### Scenario: Container hint
- **WHEN** the current node is an object with three keys
- **THEN** the line shows a hint containing `object` and `3 keys`

#### Scenario: Binary decoded size
- **WHEN** the current node is a binary type
- **THEN** the line reports its decoded byte count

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

## MODIFIED Requirements

### Requirement: New navigation jumps are disabled while the filter is active

While the filter box contains text, the system SHALL disable the structural navigation jumps: sibling walking, parent-boundary jumps, go-to-parent, go-to-child, breadcrumb navigation, history back/forward, keyboard parent mode, and their Navigation menu actions. It SHALL allow Up/Down, PgUp/PgDn and `Ctrl+Shift+PgUp/PgDn` to move within the filtered view. The existing Go To action SHALL remain available as the explicit way to clear the filter and jump to a node.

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
- **WHEN** the filter contains text and the user clicks a parent-nodes segment
- **THEN** no navigation occurs and a status message asks the user to clear the filter

#### Scenario: Keyboard parent mode while filtered
- **WHEN** the filter contains text and the user requests the keyboard parent mode
- **THEN** no mode starts and a status message asks the user to clear the filter

#### Scenario: Go To is the escape hatch
- **WHEN** the filter contains text and the user invokes Go To on a result
- **THEN** the filter is cleared and the target node becomes current

## REMOVED Requirements

### Requirement: The bottom bar shows the parent level without enumerating it

**Reason**: The bottom parent-level strip duplicated the breadcrumb and was not useful in practice. The parent-nodes line in the status bar provides the parent-level context and navigation.

**Migration**: Use the parent-nodes line in the status bar and its segment menu. No bottom strip remains.

### Requirement: The top breadcrumb reflects the current path and supports jumping

**Reason**: The top breadcrumb is replaced by the parent-nodes line in the main status bar, which also carries the new segment actions and the type/size hint.

**Migration**: Use the parent-nodes line in the status bar. Direct segment clicks select the ancestor; the segment menu provides Go To This Node, Go To Prev, Go To Next, Go To Sibling and Go To Child.

# Spec Delta

## MODIFIED Requirements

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

## ADDED Requirements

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

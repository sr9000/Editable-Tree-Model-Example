# tree-type-actions Specification

## Purpose
Give keyboard users direct access to a short basic type menu and the full type selector for the current row, without moving through columns or using the context menu.

## Requirements

### Requirement: t opens the basic type menu for the current row

The system SHALL bind `t` on a focused tree row to select that row's Type cell and open a basic type menu containing integer, float, string, multiline, boolean, object, array and null. The row's current canonical type SHALL also be included when it is not one of those basics. The menu SHALL NOT change the type or value until the user chooses a type.

#### Scenario: Open from the name column
- **WHEN** the current cell is in the Name column and the user presses `t`
- **THEN** the same row's Type cell becomes current and the basic type menu opens

#### Scenario: Open from the value column
- **WHEN** the current cell is in the Value column and the user presses `t`
- **THEN** the same row's Type cell becomes current and the basic type menu opens

#### Scenario: Open from the type column
- **WHEN** the current cell is already the Type cell and the user presses `t`
- **THEN** the basic type menu opens for the same row

#### Scenario: Basic menu excludes specialized types
- **WHEN** the basic type menu opens on a row whose current type is string
- **THEN** the menu offers the eight basic types and does not offer Unicode text, secret text, date/time, binary or RGB/RGBA types

#### Scenario: Current specialized type remains represented
- **WHEN** the basic type menu opens on a row whose current type is RGB
- **THEN** RGB is present in the menu alongside the basic types so the current state is not lost

#### Scenario: Closing without choosing
- **WHEN** the basic type menu opens from `t` and the user dismisses it without choosing a type
- **THEN** the row's type and value are unchanged

### Requirement: Shift+T opens the full type selector

The system SHALL bind `Shift+T` on a focused tree row to select that row's Type cell and open the full selector containing every user-selectable type, including Unicode text, secret text, date/time, binary and RGB/RGBA. The selector SHALL NOT change the type or value until the user chooses a type.

#### Scenario: Full selector includes specialized types
- **WHEN** the current row is editable and the user presses `Shift+T`
- **THEN** the full selector opens and includes Unicode text, secret text, date/time, binary and RGB/RGBA types

#### Scenario: Full selector includes the basic types
- **WHEN** the full selector opens
- **THEN** all eight basic types are also available

#### Scenario: Closing the full selector without choosing
- **WHEN** the full selector opens from `Shift+T` and the user dismisses it without choosing a type
- **THEN** the row's type and value are unchanged

### Requirement: Type shortcuts are scoped to an editable tree row

Both shortcuts SHALL fire only when the tree or viewport has focus, no inline editor is open, and the row's Type cell is editable. `t` SHALL require no modifier; `Shift+T` SHALL require Shift and no other modifier. Other modified `t` combinations SHALL do nothing. The shortcuts SHALL do nothing for a read-only row and SHALL remain available while the filter is active.

#### Scenario: Inline editor owns the key
- **WHEN** an inline editor is open and the user types `t`
- **THEN** the character goes to the editor and no type menu opens

#### Scenario: Read-only row
- **WHEN** the current row is read-only and the user presses `t` or `Shift+T`
- **THEN** no type menu opens and no change occurs

#### Scenario: Filter is active
- **WHEN** the filter contains text and the current row is editable
- **THEN** pressing `t` opens the basic type menu and `Shift+T` opens the full selector for that visible row

#### Scenario: Other modified t combinations
- **WHEN** the user presses `Ctrl+T`, `Alt+T` or another modified `t` combination
- **THEN** no type menu opens

### Requirement: Choosing a type from the menu commits it

The system SHALL commit the chosen type when the user selects an entry in the basic or full type menu, whether the entry is activated with the mouse or confirmed with `Enter`. The menu SHALL close, the view SHALL leave the editing state, and the row SHALL show the chosen type. Dismissing the menu without choosing SHALL leave the type and value unchanged.

#### Scenario: Mouse activation commits
- **WHEN** the user mouse-clicks a type entry in the basic or full menu
- **THEN** the row's type becomes the chosen type and the menu closes

#### Scenario: Enter activation commits
- **WHEN** the user highlights a type entry and presses `Enter`
- **THEN** the row's type becomes the chosen type and the menu closes

#### Scenario: Dismissal leaves the row unchanged
- **WHEN** the user dismisses the menu without choosing an entry
- **THEN** the row's type and value remain unchanged

#### Scenario: The view leaves editing state
- **WHEN** a type is chosen from the menu
- **THEN** the view is no longer in the editing state and accepts keyboard navigation

### Requirement: Cancelling the RGB/RGBA colour picker restores the tree

When RGB or RGBA is chosen from the type menu, the system SHALL commit that type before opening the colour picker, SHALL keep the picker usable for its lifetime, and SHALL restore focus and input to the tree when the picker closes by accept or cancel. Cancelling SHALL leave the current value in place.

#### Scenario: Accepting a colour commits it
- **WHEN** the user chooses a colour in the RGB/RGBA picker and accepts
- **THEN** the row stores the chosen colour and the tree regains focus

#### Scenario: Cancelling a colour keeps the current value
- **WHEN** the user cancels the RGB/RGBA picker
- **THEN** the row's type and value remain as they were when the picker opened and the tree regains focus

#### Scenario: The tree stays responsive after cancel
- **WHEN** the user cancels the picker and then presses a navigation key
- **THEN** the key moves the current row normally

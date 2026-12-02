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

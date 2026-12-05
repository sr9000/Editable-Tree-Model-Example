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

### Requirement: The full selector offers bytes as one type

The full type selector SHALL offer a single `bytes` type instead of separate `zlib`, `gzip` and URL-safe entries. Content and encoding changes SHALL be owned by the subtype target menu.

#### Scenario: Bytes appears once
- **WHEN** `Shift+T` opens the full selector
- **THEN** it lists `bytes` once and does not list `zlib`, `gzip`, `bytes (url)`, `zlib (url)` or `gzip (url)`

### Requirement: Alt+T opens the subtype target menu

The system SHALL bind `Alt+T` on an editable tree row to open the subtype target menu for that row without moving the current cell. The menu contents, checkmarks and guards SHALL follow the value-subtypes capability. The shortcut SHALL not fire for a read-only row, an open inline editor, the document root, or a row with no applicable target.

#### Scenario: Open from the name column
- **WHEN** the current cell is in the Name column and the user presses `Alt+T`
- **THEN** the subtype target menu opens for the same row and the Name cell remains current

#### Scenario: Open from the value column
- **WHEN** the current cell is in the Value column and the user presses `Alt+T`
- **THEN** the subtype target menu opens for the same row and the Value cell remains current

#### Scenario: Open from the type column
- **WHEN** the current cell is the Type cell and the user presses `Alt+T`
- **THEN** the subtype target menu opens for the same row and the Type cell remains current

#### Scenario: No applicable target
- **WHEN** `Alt+T` is pressed on a row with no applicable subtype target
- **THEN** no menu opens

#### Scenario: Read-only row
- **WHEN** the current row is read-only and the user presses `Alt+T`
- **THEN** no menu opens

#### Scenario: Inline editor owns the key
- **WHEN** an inline editor is open and the user presses `Alt+T`
- **THEN** the editor receives the key and no subtype menu opens

#### Scenario: Root row
- **WHEN** the document root is current and the user presses `Alt+T`
- **THEN** no menu opens

#### Scenario: Filter is active
- **WHEN** the filter contains text and the current visible row is editable
- **THEN** `Alt+T` opens the subtype target menu for that row

### Requirement: Type shortcuts are scoped to an editable tree row

All three shortcuts SHALL fire only when the tree or viewport has focus, no inline editor is open, and the row's Type cell is editable. `t` SHALL require no modifier, `Shift+T` SHALL require Shift and no other modifier, and `Alt+T` SHALL require Alt and no other modifier. Other modified `t` combinations SHALL do nothing. The shortcuts SHALL do nothing for a read-only row and SHALL remain available while the filter is active.

#### Scenario: Inline editor owns the key
- **WHEN** an inline editor is open and the user types `t`
- **THEN** the character goes to the editor and no type menu opens

#### Scenario: Read-only row
- **WHEN** the current row is read-only and the user presses `t`, `Shift+T` or `Alt+T`
- **THEN** no menu opens and no change occurs

#### Scenario: Filter is active
- **WHEN** the filter contains text and the current row is editable
- **THEN** pressing `t` opens the basic type menu, `Shift+T` opens the full selector and `Alt+T` opens the subtype menu for that visible row

#### Scenario: Other modified t combinations
- **WHEN** the user presses `Ctrl+T`, `Shift+Alt+T` or another modified `t` combination
- **THEN** no type or subtype menu opens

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

### Requirement: Numeric type changes convert between integer, float and percent

Changing a row's type among `integer`, `float` and `percent` SHALL convert the
numeric value instead of resetting it. Integer↔percent scales by 100, float↔
percent keeps the value, sign and values outside `0..100%` survive, and a string
rational is rounded through Python float precision. The change SHALL remain one
undoable type edit.

#### Scenario: Integer to percent
- **WHEN** an integer `3` is changed to `percent`
- **THEN** the stored value is `0.03` and the value cell shows `3%`

#### Scenario: Percent to integer
- **WHEN** a percent `3%` is changed to `integer`
- **THEN** the stored value is `3`

#### Scenario: Float to percent
- **WHEN** a float `1.2` is changed to `percent`
- **THEN** the stored value is `1.2` and the value cell shows `120%`

#### Scenario: Percent to float
- **WHEN** a percent `120%` is changed to `float`
- **THEN** the stored value is `1.2`

#### Scenario: Negative integer round trip
- **WHEN** an integer `-3` is changed to `percent` and back to `integer`
- **THEN** the intermediate value is `-0.03` and the final value is `-3`

#### Scenario: Negative float round trip
- **WHEN** a float `-1.2` is changed to `percent` and back to `float`
- **THEN** the intermediate value is `-1.2` and the final value is `-1.2`

#### Scenario: Zero round trip
- **WHEN** `0` is changed between `integer`, `float` and `percent`
- **THEN** every form stores zero and displays as `0`, `0.0` or `0%`

#### Scenario: Out-of-range values are preserved
- **WHEN** an integer `150` is changed to `percent` and back to `integer`
- **THEN** the intermediate value is `1.5` and the final value is `150`

#### Scenario: Fractional percent truncates toward zero
- **WHEN** a percent `33.33%` is changed to `integer`
- **THEN** the stored value is `33`

#### Scenario: Converted out-of-range value stays editable
- **WHEN** a float `1.2` is changed to `percent` and its value cell is reopened
- **THEN** the editor shows `120` and committing without changes keeps `120%`

#### Scenario: String rational to float
- **WHEN** a string `1/3` is changed to `float`
- **THEN** the stored value is `0.3333333333333333`, not an exact `1/3`

#### Scenario: String rational to percent
- **WHEN** a string `1/3` is changed to `percent`
- **THEN** the stored value is `0.3333333333333333` and the value cell shows `33.33%`

#### Scenario: Terminating string rational stays exact
- **WHEN** a string `1/8` is changed to `float`
- **THEN** the stored value is exactly `0.125`

#### Scenario: One undo step
- **WHEN** a numeric type change is undone
- **THEN** the previous value and type are restored in one step

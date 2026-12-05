# Spec Delta

## ADDED Requirements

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

### Requirement: The full selector offers bytes as one type

The full type selector SHALL offer a single `bytes` type instead of separate `zlib`, `gzip` and URL-safe entries. Content and encoding changes SHALL be owned by the subtype target menu.

#### Scenario: Bytes appears once
- **WHEN** `Shift+T` opens the full selector
- **THEN** it lists `bytes` once and does not list `zlib`, `gzip`, `bytes (url)`, `zlib (url)` or `gzip (url)`

## MODIFIED Requirements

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

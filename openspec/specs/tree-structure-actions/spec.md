# tree-structure-actions Specification

## Purpose
Make row insertion and structural moves discoverable and predictable from the application menus and context menu, including smart insert placement and explicit before/after insert shortcuts.

## Requirements

### Requirement: The Actions menu exposes insertion and structural move actions

The top-level Actions menu SHALL list Insert (smart), Insert Before, Insert After, Remove, Move Up, Move Down, Move Out of Parent (Up) and Move Out of Parent (Down). The dedicated Insert as Child and Insert Child at End actions SHALL NOT appear in the Actions menu. Each action SHALL operate on the current tab and SHALL be disabled when there is no current row or the document is read-only.

#### Scenario: Actions menu lists the operations
- **WHEN** a tab is open with a valid current row
- **THEN** the Actions menu lists Insert (smart), Insert Before, Insert After, Remove, Move Up, Move Down, Move Out of Parent (Up) and Move Out of Parent (Down)

#### Scenario: Context-only child actions are not in the Actions menu
- **WHEN** the Actions menu is opened
- **THEN** neither Insert as Child nor Insert Child at End is listed there

#### Scenario: Actions menu operation runs on the current tab
- **WHEN** the user chooses Move Up from the Actions menu
- **THEN** the current tab's selected rows move up

#### Scenario: Actions menu is disabled without an editable current row
- **WHEN** no current row exists or the document is read-only
- **THEN** the insertion and structural move actions are disabled

### Requirement: Ctrl+I inserts according to the current node type

The system SHALL route `Ctrl+I` by the current node's type. On a scalar node it SHALL insert a sibling immediately after the current row. On an object or array node it SHALL insert a new child at the front of that container. When no current row is available and the document root is a container, it SHALL insert a child at the front of the root. The new item SHALL use the existing insertion semantics: a null value, a generated unique key for objects, and the existing selection and reveal behavior.

#### Scenario: Smart insert after a scalar
- **WHEN** the current row is a scalar and the user presses `Ctrl+I`
- **THEN** a new sibling is inserted immediately after the current row

#### Scenario: Smart insert at the front of an object
- **WHEN** the current row is an object and the user presses `Ctrl+I`
- **THEN** a new child is inserted at row zero of that object

#### Scenario: Smart insert at the front of an array
- **WHEN** the current row is an array and the user presses `Ctrl+I`
- **THEN** a new child is inserted at index zero of that array

#### Scenario: Smart insert on the root
- **WHEN** the current row is the container root and the user presses `Ctrl+I`
- **THEN** a new child is inserted at the front of the root

### Requirement: Alt+I inserts after a scalar or at the end of a container

The system SHALL route `Alt+I` by the current node's type. On a scalar node it SHALL insert a sibling immediately after the current row. On an object or array node it SHALL append a new child at the end of that container. When the current row is the container root, it SHALL append a child at the end of the root.

#### Scenario: Alt+I after a scalar
- **WHEN** the current row is a scalar and the user presses `Alt+I`
- **THEN** a new sibling is inserted immediately after the current row

#### Scenario: Alt+I at the end of an object
- **WHEN** the current row is an object and the user presses `Alt+I`
- **THEN** a new child is inserted after the last existing child of that object

#### Scenario: Alt+I at the end of an array
- **WHEN** the current row is an array and the user presses `Alt+I`
- **THEN** a new child is appended after the last existing element of that array

#### Scenario: Alt+I on the root
- **WHEN** the current row is the container root and the user presses `Alt+I`
- **THEN** a new child is appended at the end of the root

### Requirement: Explicit insert-before and insert-after shortcuts

The system SHALL bind `Ctrl+Shift+I` to insert a sibling before the current row and `Alt+Shift+I` to insert a sibling after it, regardless of whether the current node is a scalar or a container. Both actions SHALL do nothing when the current row is the root or no insertion target exists. `Ctrl+Alt+I` SHALL NOT be used.

#### Scenario: Insert before a container
- **WHEN** the current row is an object or array and the user presses `Ctrl+Shift+I`
- **THEN** a new sibling is inserted before the current row, not a child

#### Scenario: Insert after a scalar
- **WHEN** the current row is a scalar and the user presses `Alt+Shift+I`
- **THEN** a new sibling is inserted after the current row

#### Scenario: Insert before a scalar
- **WHEN** the current row is a scalar and the user presses `Ctrl+Shift+I`
- **THEN** a new sibling is inserted before the current row

#### Scenario: Insert on the root
- **WHEN** the current row is the root and the user presses `Ctrl+Shift+I` or `Alt+Shift+I`
- **THEN** no row is inserted

#### Scenario: Ctrl+Alt+I is unbound
- **WHEN** the tree has focus and the user presses `Ctrl+Alt+I`
- **THEN** no insert action runs

### Requirement: Insert as Child remains a context-menu-only action

The dedicated Insert as Child action SHALL remain available in the tree context menu and SHALL NOT be assigned a keyboard shortcut. It SHALL insert a new child at the front of the selected container. The separate smart `Ctrl+I` and `Alt+I` behaviors for containers SHALL NOT remove or rename the context-menu action.

#### Scenario: Insert as Child in the context menu
- **WHEN** the user opens the context menu on an object or array
- **THEN** Insert as Child is available and has no shortcut label

#### Scenario: Insert as Child inserts a first child
- **WHEN** the user chooses Insert as Child on a container
- **THEN** a new child is inserted at row zero of that container

### Requirement: Insert Child at End is a context-menu action on Alt+I

The tree context menu SHALL provide an Insert Child at End action for object and array nodes. It SHALL append a new child after the last existing child and SHALL display `Alt+I` as its shortcut. It SHALL NOT appear in the Actions menu.

#### Scenario: Insert Child at End in the context menu
- **WHEN** the user opens the context menu on an object or array
- **THEN** Insert Child at End is available with the `Alt+I` shortcut label

#### Scenario: Insert Child at End appends a child
- **WHEN** the user chooses Insert Child at End on a container
- **THEN** a new child is inserted after the last existing child

### Requirement: Insert labels and shortcut labels match the new key map

The context menu SHALL label Insert (smart) with `Ctrl+I`, Insert Before with `Ctrl+Shift+I`, Insert After with `Alt+Shift+I`, Insert Child at End with `Alt+I`, and Insert as Child with no shortcut. The Actions menu SHALL show the same labels for the actions it exposes. The README and shortcut tests SHALL reflect these labels.

#### Scenario: Context menu insert labels
- **WHEN** the user opens the context menu on a row
- **THEN** the insert actions show the new shortcut labels

#### Scenario: Actions menu insert labels
- **WHEN** the user opens the Actions menu
- **THEN** the insert actions show the same shortcut labels as the context menu

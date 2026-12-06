# node-selectors Specification

## Purpose
Defines the canonical zero-based selector for a tree node and the copy actions that expose it from the tree and the navbar.

## Requirements

### Requirement: Selectors are canonical and zero-based

A selector SHALL identify a node relative to the document root as `$` followed by object and array steps: `.name` for identifier names, `["escaped"]` for other names, and `[index]` for array positions. Array positions SHALL be zero-based. Selectors SHALL NOT depend on the array index display preference, and SHALL escape backslashes and double quotes inside bracketed names.

#### Scenario: Root selector
- **WHEN** the selector for the document root is copied
- **THEN** it is `$`

#### Scenario: Nested object and array steps
- **WHEN** a node is the `b` key of the second object in array `a`
- **THEN** its selector is `$.a[1].b`

#### Scenario: Non-identifier name
- **WHEN** an object key contains a space
- **THEN** that step is written as `["the key"]`

#### Scenario: Escaped name
- **WHEN** an object key contains a backslash or double quote
- **THEN** that character is escaped inside the bracketed step

#### Scenario: Display base does not affect selectors
- **WHEN** the array index display base is `1-based`
- **THEN** the first array child still has selector `[0]`

### Requirement: Copy Selector is available from the tree context menu

The tree context menu SHALL offer Copy Selector when at least one row is selected. A single selection SHALL copy that row's selector. A multi-row selection SHALL copy one selector per line in source order. The action SHALL NOT modify the document or the selection.

#### Scenario: Copy one row
- **WHEN** one row is selected and the user chooses Copy Selector
- **THEN** the clipboard contains that row's canonical selector

#### Scenario: Copy multiple rows
- **WHEN** multiple rows are selected and the user chooses Copy Selector
- **THEN** the clipboard contains one canonical selector per line in source order

#### Scenario: No selection
- **WHEN** no row is selected
- **THEN** the Copy Selector action is not offered

### Requirement: Copy Selector is available on navbar items

Every navbar item menu, including an item revealed through overflow, SHALL offer Copy Selector for that item. Choosing it SHALL copy the item's canonical selector. The action SHALL be disabled when the item has no path.

#### Scenario: Copy from a visible navbar item
- **WHEN** the user chooses Copy Selector on a visible navbar item
- **THEN** the clipboard contains that item's selector

#### Scenario: Copy from a compacted navbar item
- **WHEN** the user opens the overflow menu and chooses Copy Selector on a hidden item
- **THEN** the clipboard contains that hidden item's selector

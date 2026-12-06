# Spec Delta

## MODIFIED Requirements

### Requirement: Array index display base

Array indices SHALL display in the configured base in the tree Name column, the navbar (including an item menu's Prev and Next labels), and the array child picker's field label, range, default and target preview, using `#N` for tree rows and `[N]` for navbar and picker labels. The base SHALL be `0` or `1` and default to `1`. Selectors and stored paths SHALL remain zero-based; the picker SHALL convert between the display base and zero-based positions.

#### Scenario: One-based display
- **WHEN** the base is `1-based` and the first child of an array is shown
- **THEN** the tree Name column reads `#1` and the navbar item reads `[1]`

#### Scenario: Zero-based display
- **WHEN** the base is `0-based` and the first child of an array is shown
- **THEN** the tree Name column reads `#0` and the navbar item reads `[0]`

#### Scenario: Selectors remain zero-based
- **WHEN** the display base is `1-based` and a selector is copied for the first array child
- **THEN** the copied selector contains `[0]`, not `[1]`

#### Scenario: Go-to-child input follows the display base
- **WHEN** the display base is `1-based` and the user opens the array child picker for an array with three children
- **THEN** the picker labels the field `1-based`, offers the range `1` to `3`, and preselects `1`

#### Scenario: Go-to-child input remains zero-based
- **WHEN** the display base is `1-based` and the user chooses `1` in the array child picker
- **THEN** the picker returns the zero-based position `0`

#### Scenario: Go-to-child preview follows the display base
- **WHEN** the display base is `1-based` and the array child picker targets the first child
- **THEN** the target preview reads `[1]`, matching the tree Name column and the navbar

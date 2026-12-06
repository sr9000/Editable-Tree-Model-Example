# display-preferences Specification

## Purpose
Defines the persisted display preferences exposed from the View menu and how changes to them affect the tree, the navbar and open tabs.

## Requirements

### Requirement: Display options live in the View menu

The View menu SHALL contain a `Display Options` submenu with `Base64 inference minimum bytes...`, `Max navigation items...` and an exclusive `Array indices` choice between `0-based` and `1-based`. The base64 inference control SHALL NOT remain under File > Edit Warning Limits, which SHALL keep the four edit-warning limits. Each entry SHALL show its current value or checked state.

#### Scenario: Display Options contains the three controls
- **WHEN** the user opens View > Display Options
- **THEN** the submenu lists Base64 inference minimum bytes, Max navigation items and the Array indices choice

#### Scenario: Base64 inference leaves Edit Warning Limits
- **WHEN** the user opens File > Edit Warning Limits
- **THEN** the base64 inference minimum action is absent and the four edit-warning limits remain

#### Scenario: Current values are shown
- **WHEN** the Display Options submenu opens
- **THEN** the base64 entry shows the current minimum, the navigation entry shows the current limit and the array-index choice shows the current base

### Requirement: Display options persist across restarts

Each display option SHALL persist across restarts. Missing or invalid saved values SHALL fall back to the defaults: `7` navigation items, `1-based` array indices and the configured default base64 inference minimum.

#### Scenario: Settings survive restart
- **WHEN** the user changes the navigation limit or array index base and restarts the application
- **THEN** the Display Options menu and both display surfaces use the saved values

#### Scenario: Invalid saved values fall back
- **WHEN** a saved navigation limit is below the minimum or a saved index base is not `0` or `1`
- **THEN** the default value is used for that setting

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

### Requirement: Max navigation items controls compaction

The `Max navigation items` preference SHALL set the total number of navbar items rendered, with a default of `7` and a minimum of `3`. When the path is longer than the limit, the first two and the last `N - 2` items SHALL remain visible and the middle SHALL be compacted. The active parent item SHALL remain visible even when it falls in the hidden middle. Values below the minimum SHALL be rejected or clamped to `3`.

#### Scenario: Default compaction keeps the default shape
- **WHEN** the limit is the default `7` and the path has more than seven items
- **THEN** the first two and the last five items are visible and the middle is compacted

#### Scenario: A smaller limit compacts earlier
- **WHEN** the user sets the limit to `4` and the path has more than four items
- **THEN** the first two and the last two items are visible

#### Scenario: Active item stays visible
- **WHEN** the keyboard parent mode is active on a navbar item that would otherwise be hidden
- **THEN** that item remains visible in addition to the limit

#### Scenario: Minimum is enforced
- **WHEN** the user enters a navigation limit below `3`
- **THEN** the value is rejected or clamped to `3`

### Requirement: Display option changes apply to open tabs

A change to `Max navigation items` or the array index base SHALL update every open tab without reloading the document. The tree Name column and the navbar SHALL re-render, and the change SHALL NOT alter the selection, navigation history or document data. A change to the base64 inference minimum SHALL affect subsequent inference attempts.

#### Scenario: Index base change reaches open tabs
- **WHEN** the user switches the array index base while several tabs are open
- **THEN** every tab's tree and navbar re-render in the new base

#### Scenario: Navigation limit change reaches open tabs
- **WHEN** the user changes the navigation item limit
- **THEN** every open tab rebuilds its navbar with the new limit

#### Scenario: Changing a display option preserves state
- **WHEN** a display option changes while a row is selected
- **THEN** the selected row, expansion state and navigation history remain unchanged

#### Scenario: New inference minimum applies next time
- **WHEN** the user changes the base64 inference minimum
- **THEN** subsequent type inference uses the new minimum without reloading the document

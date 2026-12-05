# Spec Delta

## ADDED Requirements

### Requirement: Date values classify month boundaries and leap day

Dates SHALL classify as `1st <Month> date` when the day is 1, `<Month> last date` when the day is the last date of its month, and `leap day date` when the date is 29 February. `leap day date` SHALL take precedence over `<Month> last date`. Other dates SHALL keep the `date` family label. Month names SHALL be the English names January through December.

#### Scenario: First date of a month
- **WHEN** `2024-06-01` is shown
- **THEN** its Type cell reads `1st June date`

#### Scenario: Last date of a month
- **WHEN** `2024-06-30` is shown
- **THEN** its Type cell reads `June last date`

#### Scenario: Leap day takes precedence over the last date
- **WHEN** `2024-02-29` is shown
- **THEN** its Type cell reads `leap day date` and not `February last date`

#### Scenario: Last date of February in a non-leap year
- **WHEN** `2023-02-28` is shown
- **THEN** its Type cell reads `February last date`

#### Scenario: Ordinary date keeps the family label
- **WHEN** `2024-06-18` is shown
- **THEN** its Type cell reads `date`

#### Scenario: Month names span the year
- **WHEN** `2024-01-01` and `2024-12-31` are shown
- **THEN** their Type cells read `1st January date` and `December last date`

## MODIFIED Requirements

### Requirement: The subtype menu lists applicable targets

`Alt+T` SHALL open a menu for the current row containing only targets applicable to its type. The menu SHALL be flat except for the date family, whose `1st` and `Last day` targets SHALL expand into month submenus. State targets SHALL form one exclusive set across the menu and its submenus: at most one is current, rendered with a radio indicator where the active style supports it, and with a leading `✔` on bare labels where it does not. Action targets SHALL remain plain and SHALL NOT show a state marker. The menu SHALL NOT open for a read-only row, an open inline editor, the document root, or a row with no applicable target. The menu SHALL NOT move the current cell and SHALL remain available while the filter is active.

#### Scenario: Integer targets
- **WHEN** `Alt+T` is pressed on an integer row
- **THEN** the menu lists zero, negate and null

#### Scenario: Percent targets
- **WHEN** `Alt+T` is pressed on a percent row
- **THEN** the menu lists zero, inverse, the 18 fractions and null

#### Scenario: Text targets
- **WHEN** `Alt+T` is pressed on a text row
- **THEN** the menu lists empty and null

#### Scenario: Container targets
- **WHEN** `Alt+T` is pressed on a container
- **THEN** the menu lists clear and null

#### Scenario: Date month submenus
- **WHEN** `Alt+T` is pressed on a date row
- **THEN** `1st` and `Last day` are submenus listing January through December, while `Leap day` and `Null` stay top-level

#### Scenario: State targets are exclusive
- **WHEN** the menu opens on a row whose current target is `Zero`
- **THEN** `Zero` is the only selected state target and every other state target is unselected

#### Scenario: Radio indicator
- **WHEN** the active style supports exclusive menu indicators
- **THEN** the selected state target uses a radio indicator rather than a checkbox

#### Scenario: Fallback marker
- **WHEN** the active style cannot render an exclusive indicator
- **THEN** the current state label starts with `✔` and no checkbox is drawn

#### Scenario: Actions stay plain
- **WHEN** the menu lists `Negate`, `Inverse`, `Round negative` or `Leap day`
- **THEN** those entries are not checkable and show no state marker

#### Scenario: Disagreement selects nothing
- **WHEN** a multi-selection holds different values for a state target
- **THEN** no state target is marked current

#### Scenario: No-target row
- **WHEN** `Alt+T` is pressed on a row with no applicable target
- **THEN** no menu opens

#### Scenario: Read-only row
- **WHEN** `Alt+T` is pressed on a read-only row
- **THEN** no menu opens

#### Scenario: Open editor
- **WHEN** an inline editor is open and `Alt+T` is pressed
- **THEN** no menu opens and the editor receives the key

#### Scenario: Root row
- **WHEN** the document root is current and `Alt+T` is pressed
- **THEN** no menu opens

#### Scenario: Filter active
- **WHEN** the filter contains text and the current visible row is editable
- **THEN** `Alt+T` opens the menu for that row

#### Scenario: No cell move
- **WHEN** `Alt+T` is pressed while the value cell is current
- **THEN** the value cell remains current

### Requirement: Date targets

The date menu SHALL offer a `1st` submenu and a `Last day` submenu, each listing January through December, plus a `Leap day` action and `Null`. A month under `1st` SHALL set the first day of that month; a month under `Last day` SHALL set the last date of that month. Both SHALL preserve the row's year. `Leap day` SHALL set 29 February, SHALL be offered only when every selected row's year is a leap year, and SHALL be a plain action that never shows a checked state. On leap years, `February` in the `Last day` submenu SHALL carry a `leap day` annotation. A month entry SHALL be checked only when every selected row already equals that entry's result.

#### Scenario: First of the month
- **WHEN** `1st` then `June` is chosen on `2024-03-18`
- **THEN** the date becomes `2024-06-01`

#### Scenario: Last day of a 30-day month
- **WHEN** `Last day` then `June` is chosen on `2024-06-18`
- **THEN** the date becomes `2024-06-30`

#### Scenario: Last day of February
- **WHEN** `Last day` then `February` is chosen on `2024-02-10`
- **THEN** the date becomes `2024-02-29`

#### Scenario: February carries the leap-day annotation
- **WHEN** the `Last day` submenu opens on a row whose year is a leap year
- **THEN** the `February` entry is annotated `leap day`

#### Scenario: February has no leap-day annotation on a non-leap year
- **WHEN** the `Last day` submenu opens on a row whose year is not a leap year
- **THEN** the `February` entry carries no `leap day` annotation

#### Scenario: Leap day on a leap year
- **WHEN** `Leap day` is chosen on `2024-06-18`
- **THEN** the date becomes `2024-02-29`

#### Scenario: Leap day on a non-leap year
- **WHEN** the current year is not a leap year
- **THEN** `Leap day` is omitted or disabled

#### Scenario: Leap day is a plain action
- **WHEN** the date is `2024-02-29` and the menu opens
- **THEN** `Last day` then `February` is checked and `Leap day` shows no checked state

#### Scenario: Current month entry is checked
- **WHEN** the date is `2024-06-01`
- **THEN** `1st` then `June` is checked

#### Scenario: Multi-row month targets preserve each year
- **WHEN** `2023-01-05` and `2024-08-09` are selected and `1st` then `June` is chosen
- **THEN** the dates become `2023-06-01` and `2024-06-01`

#### Scenario: Mixed leap years resolve February per row
- **WHEN** `2023-01-05` and `2024-08-09` are selected and `Last day` then `February` is chosen
- **THEN** the dates become `2023-02-28` and `2024-02-29`, the entry carries no annotation and `Leap day` is not offered

# Spec Delta

## ADDED Requirements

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

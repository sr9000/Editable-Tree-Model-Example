# Spec Delta

## ADDED Requirements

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

# Spec Delta

## ADDED Requirements

### Requirement: Selectors can be parsed into steps

The system SHALL parse a canonical selector consisting of `$` followed by zero or more steps: `.name` for an identifier key, `["name"]` for any key with backslash and double-quote escapes, and `[index]` for a zero-based array position. Surrounding whitespace SHALL be ignored. Any other syntax SHALL be rejected with an error that identifies the input as an invalid selector.

#### Scenario: Root selector parses to no steps
- **WHEN** the input is `$`
- **THEN** parsing succeeds with no steps

#### Scenario: Identifier key step
- **WHEN** the input is `$.a.b`
- **THEN** parsing produces two key steps, `a` and `b`

#### Scenario: Quoted key step
- **WHEN** the input is `$["the key"]`
- **THEN** parsing produces one key step whose name is `the key`

#### Scenario: Escaped quoted key
- **WHEN** the input is `$["back\\slash"]` or `$["quote\"key"]`
- **THEN** parsing unescapes the backslash or double quote in the key name

#### Scenario: Zero-based array step
- **WHEN** the input is `$.a[0].b`
- **THEN** parsing produces key `a`, array position `0`, and key `b`

#### Scenario: Missing root marker
- **WHEN** the input does not begin with `$`
- **THEN** parsing fails with an invalid-selector error

#### Scenario: Unterminated quoted key
- **WHEN** the input contains an opening `["` without a closing `"]`
- **THEN** parsing fails with an invalid-selector error

#### Scenario: Negative or non-integer array step
- **WHEN** the input contains `[-1]` or `[abc]`
- **THEN** parsing fails with an invalid-selector error

#### Scenario: Trailing garbage
- **WHEN** the input has unexpected characters after a valid step
- **THEN** parsing fails with an invalid-selector error

### Requirement: Selectors resolve to node paths

The system SHALL resolve a parsed selector against the document root by matching key steps to object keys and index steps to array positions. Resolution SHALL fail with an error when a step addresses the wrong container type, a key is missing, or an index is outside the array. The resolved path SHALL be zero-based.

#### Scenario: Nested object and array
- **WHEN** the document contains `{"a": [{"b": 1}]}` and the selector is `$.a[0].b`
- **THEN** resolution returns the zero-based path to that node

#### Scenario: Root resolves to the document root
- **WHEN** the selector is `$`
- **THEN** resolution returns the empty path

#### Scenario: Missing key
- **WHEN** a key step names a key absent from the current object
- **THEN** resolution fails with an error naming the missing key

#### Scenario: Index out of range
- **WHEN** an index step is negative or at least the array's child count
- **THEN** resolution fails with an error reporting the invalid index

#### Scenario: Wrong container type
- **WHEN** a key step is applied to an array or an index step to an object
- **THEN** resolution fails with an error reporting the type mismatch

# clipboard-text-format Specification

## Purpose
Defines how selected tree data becomes human-readable clipboard text, including the JSON/YAML format preference and the guarantee that object key order matches the document.

## Requirements

### Requirement: Clipboard text preserves object key order

When copying object data as human-readable text, the system SHALL emit keys in the same order the document presents them, for both JSON and YAML formats. Serialization MUST NOT reorder keys alphabetically or by any order other than the document's own child order.

#### Scenario: YAML copy keeps document order

- **WHEN** the clipboard format is YAML and the user copies an object whose keys appear as `b`, then `a`
- **THEN** the copied text lists `b` before `a`

#### Scenario: JSON copy keeps document order

- **WHEN** the clipboard format is JSON and the user copies an object whose keys appear as `b`, then `a`
- **THEN** the copied text lists `b` before `a`

#### Scenario: Nested objects keep their own order

- **WHEN** the user copies an object containing a nested object whose keys are not alphabetical
- **THEN** both the outer and nested key sequences match the document

#### Scenario: Order survives the non-representable-value fallback

- **WHEN** a copied value is normalized because it has no direct YAML representation
- **THEN** the normalized YAML text still lists object keys in document order

#### Scenario: Multi-selection merge follows row order

- **WHEN** the user copies several named sibling objects and the clipboard merges them into one mapping
- **THEN** the merged keys follow the source row order

### Requirement: Clipboard text format is selectable

The system SHALL serialize human-readable clipboard text using the configured format, defaulting to JSON and switching to YAML when the user enables YAML copy. Changing the format MUST NOT alter the application's internal clipboard payload used for paste.

#### Scenario: Default clipboard format is JSON

- **WHEN** no clipboard format has been configured
- **THEN** copied human-readable text is JSON

#### Scenario: User enables YAML copy

- **WHEN** the user enables YAML copy
- **THEN** subsequent human-readable clipboard text is YAML

#### Scenario: Format choice does not affect paste metadata

- **WHEN** the user copies data in either format
- **THEN** the application-internal clipboard payload remains available for paste and is unchanged by the text format

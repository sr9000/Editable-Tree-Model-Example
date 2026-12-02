# binary-data-types Specification

## Purpose
Defines how the application recognises binary payloads encoded as standard or URL-safe base64, including wrapped input and the compressed variants, and how those values are decoded, re-encoded and presented consistently across the interface.

## Requirements

### Requirement: Binary detection requires strict classes and a canonical payload

A candidate SHALL be classified as binary only when both checks pass after whitespace normalisation. The strict check requires at least one lowercase letter, one uppercase letter, one digit and one symbol (`+`, `/`, `=`). The canonical check requires that decoding the payload and re-encoding it without padding reproduces the normalised symbols exactly. The minimum size gate SHALL be measured in decoded bytes. Explicitly pinned types SHALL bypass detection.

#### Scenario: Long letters-only token stays text

- **WHEN** a long CamelCase identifier composed only of letters is loaded and its decoded size clears the gate
- **THEN** its inferred type is `string`, not `bytes`, because the strict check fails

#### Scenario: Lowercase hex digest stays text

- **WHEN** a lowercase hex digest is loaded
- **THEN** its inferred type is `string`

#### Scenario: Dashless UUID stays text

- **WHEN** a UUID string with no hyphens is loaded
- **THEN** its inferred type is `string`

#### Scenario: Base32 token stays text

- **WHEN** a token using the Base32 alphabet (uppercase letters, digits, `=` padding) is loaded
- **THEN** its inferred type is `string`

#### Scenario: Digits-only token stays text

- **WHEN** a decimal token is loaded
- **THEN** its inferred type is `string`

#### Scenario: Non-canonical padding is rejected

- **WHEN** a payload decodes but its final symbol carries non-zero padding bits, so re-encoding produces different symbols
- **THEN** its inferred type is `string`

#### Scenario: Canonical payload without strict evidence stays text

- **WHEN** a payload round-trips exactly but contains no digit and no `+`, `/` or `=`
- **THEN** its inferred type is `string`

#### Scenario: Payload passing both checks is binary

- **WHEN** a payload meets the strict class check and the canonical round-trip check and its decoded size clears the gate
- **THEN** its inferred type is `bytes`, or the matching compressed type if it decompresses

#### Scenario: Gate counts decoded bytes

- **WHEN** a payload meeting both checks decodes to fewer than the configured number of bytes
- **THEN** its inferred type is `string`

#### Scenario: Gate boundary is inclusive

- **WHEN** a payload meeting both checks decodes to exactly the configured number of bytes
- **THEN** its inferred type is binary

#### Scenario: Padded and unpadded forms agree

- **WHEN** the same payload is presented once with trailing `=` padding and once without it
- **THEN** both forms infer the same binary type

#### Scenario: Explicit pinning is unaffected

- **WHEN** a value is explicitly pinned to `string` and its content matches base64 syntax
- **THEN** the pinned type is kept

### Requirement: Whitespace-wrapped payloads are normalised before classification

The system SHALL remove whitespace from a candidate payload before the strict check, the canonical check, the size gate and decoding. Payloads wrapped with LF, CRLF, spaces, tabs or indentation SHALL classify exactly as their unwrapped equivalents. The size gate SHALL measure decoded payload bytes, never raw or normalised character counts.

#### Scenario: LF-wrapped payload is binary

- **WHEN** a valid base64 payload is wrapped at 76 columns with newlines
- **THEN** its inferred type is `bytes`

#### Scenario: CRLF-wrapped payload is binary

- **WHEN** the same payload is wrapped with CRLF line endings
- **THEN** its inferred type is `bytes`

#### Scenario: Space- or tab-separated payload is binary

- **WHEN** a valid payload is split into groups separated by spaces or tabs on one line
- **THEN** its inferred type is `bytes`

#### Scenario: Indented payload is binary

- **WHEN** each line of a wrapped payload is prefixed with indentation
- **THEN** its inferred type is `bytes`

#### Scenario: Trailing newline is ignored

- **WHEN** a payload has a single trailing newline
- **THEN** its inferred type is the same as without the newline

#### Scenario: Wrapped compressed payload is recognised

- **WHEN** a wrapped payload decompresses to zlib or gzip
- **THEN** its inferred type is the matching compressed binary type

#### Scenario: Gate uses decoded byte length

- **WHEN** a wrapped payload decodes to fewer than the configured number of bytes
- **THEN** its inferred type remains text regardless of how many characters the wrapping adds

#### Scenario: PEM container stays text

- **WHEN** a payload is presented inside PEM header and footer lines
- **THEN** its inferred type remains multiline text

### Requirement: URL-safe base64 has distinct binary subtypes

The system SHALL provide the selectable subtypes `bytes (url)`, `zlib (url)` and `gzip (url)` for payloads using the URL-safe alphabet (`-`, `_`). Detection SHALL attempt standard base64 first and URL-safe base64 second, and URL-safe candidates SHALL satisfy the same strict, canonical and size checks as standard payloads.

#### Scenario: URL-safe payload is detected

- **WHEN** a valid URL-safe payload containing `-` or `_` is loaded
- **THEN** its inferred type is `bytes (url)`

#### Scenario: URL-safe compressed payloads are detected

- **WHEN** a URL-safe payload decompresses to zlib or gzip
- **THEN** its inferred type is `zlib (url)` or `gzip (url)` respectively

#### Scenario: Standard payload keeps the standard subtype

- **WHEN** a payload that also decodes as URL-safe is valid standard base64
- **THEN** its inferred type is `bytes`, not `bytes (url)`

#### Scenario: URL-safe payload below the gate stays text

- **WHEN** a valid URL-safe payload decodes to fewer than the configured number of bytes
- **THEN** its inferred type is `string`

#### Scenario: URL-safe payload failing either check stays text

- **WHEN** a URL-safe candidate fails the strict check or the canonical check
- **THEN** its inferred type is `string`

### Requirement: Binary subtypes decode and re-encode with their own alphabet

The system SHALL decode each binary subtype with its matching alphabet and decompress compressed subtypes. It SHALL re-encode with that same alphabet when the user edits a value, attaches a file, or switches between binary subtypes. Whitespace-wrapped input SHALL be written back as a single normalised line.

#### Scenario: Attaching a file produces URL-safe text

- **WHEN** a file is attached to a `bytes (url)` value
- **THEN** the resulting value uses the URL-safe alphabet

#### Scenario: Saving decodes URL-safe text

- **WHEN** Save as is used on a `bytes (url)` value
- **THEN** the written bytes equal the original decoded bytes

#### Scenario: Editing re-encodes with the subtype alphabet

- **WHEN** a `bytes (url)` value is edited and committed
- **THEN** the stored text is URL-safe encoded

#### Scenario: Switching subtypes preserves content

- **WHEN** a value is switched from `bytes` to `gzip (url)` and back
- **THEN** the decoded bytes are preserved and each stored form uses the target subtype's alphabet and compression

#### Scenario: Wrapped input is saved unwrapped

- **WHEN** a wrapped payload is detected as binary and then edited
- **THEN** the stored text contains no whitespace

### Requirement: Binary subtypes are consistent across the interface

All six binary types SHALL be user-selectable, SHALL be displayed using the same decoded preview as their standard counterparts, SHALL report their decoded size in the status bar, and SHALL enable the Attach from and Save as actions.

#### Scenario: Type combobox lists URL-safe subtypes

- **WHEN** the type combobox is opened
- **THEN** it offers `bytes (url)`, `zlib (url)` and `gzip (url)` in addition to the existing binary types

#### Scenario: URL-safe values show a decoded preview

- **WHEN** a `bytes (url)` value is painted
- **THEN** the preview shows the decoded content

#### Scenario: Status bar reports decoded size

- **WHEN** a URL-safe binary value is selected
- **THEN** the status bar reports its decoded byte count

#### Scenario: File actions are enabled

- **WHEN** the context menu is opened on a URL-safe binary value
- **THEN** Attach from and Save as are enabled

### Requirement: The inference fixture corpus defines expected behaviour

The repository SHALL include a fixture corpus covering true positives (standard and URL-safe), false positives, whitespace-wrapped inputs, intentional strict misses, gate-dependent and ambiguous inputs, and the automated suite SHALL assert the inferred type of every non-ambiguous entry.

#### Scenario: True positives stay binary

- **WHEN** the suite runs against the true-positive entries
- **THEN** each entry infers the expected binary subtype

#### Scenario: False positives stay text

- **WHEN** the suite runs against the false-positive entries
- **THEN** each entry infers a text type

#### Scenario: False negatives become binary

- **WHEN** the suite runs against the false-negative entries
- **THEN** each entry infers the expected binary subtype

#### Scenario: Intentional misses stay text

- **WHEN** the suite runs against an entry that is canonical base64 but lacks a symbol
- **THEN** its inferred type is text, recording the deliberate strict trade-off

#### Scenario: Ambiguous entries are tracked

- **WHEN** the suite runs against an ambiguous entry
- **THEN** its recorded classification is asserted so a future change to it is visible

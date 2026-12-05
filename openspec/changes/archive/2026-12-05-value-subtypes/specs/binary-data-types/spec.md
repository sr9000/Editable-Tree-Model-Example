# Spec Delta

## ADDED Requirements

### Requirement: Binary is one bytes type with derived facets

The system SHALL expose one user-selectable `bytes` type. Each bytes value SHALL carry a content facet of `bytes`, `zlib` or `gzip` and an encoding facet of `base64` or `urlsafe`. Both facets SHALL be derived from the value and SHALL NOT be stored in the document.

#### Scenario: Type selector offers one bytes entry
- **WHEN** the full type selector opens
- **THEN** it lists `bytes` once

#### Scenario: Raw standard payload
- **WHEN** a standard base64 payload that does not decompress is classified
- **THEN** its type is `bytes`, its content is `bytes` and its encoding is `base64`

#### Scenario: Zlib standard payload
- **WHEN** a standard base64 payload decompresses with zlib
- **THEN** its type is `bytes`, its content is `zlib` and its encoding is `base64`

#### Scenario: Gzip standard payload
- **WHEN** a standard base64 payload decompresses with gzip
- **THEN** its type is `bytes`, its content is `gzip` and its encoding is `base64`

#### Scenario: URL-safe raw payload
- **WHEN** a URL-safe base64 payload that does not decompress is classified
- **THEN** its type is `bytes`, its content is `bytes` and its encoding is `urlsafe`

#### Scenario: URL-safe compressed payload
- **WHEN** a URL-safe base64 payload decompresses with zlib or gzip
- **THEN** its type is `bytes` and its encoding is `urlsafe`

### Requirement: Binary content inference tries zlib, then gzip, then raw

After a payload passes the strict class, canonical and size checks, the system SHALL attempt zlib decompression, then gzip decompression, and classify the content as raw `bytes` when neither succeeds. The encoding facet SHALL be `urlsafe` when the URL-safe alphabet was required and `base64` otherwise.

#### Scenario: Zlib wins first
- **WHEN** a decoded payload decompresses with zlib
- **THEN** the content facet is `zlib`

#### Scenario: Gzip is tried second
- **WHEN** a decoded payload does not decompress with zlib but decompresses with gzip
- **THEN** the content facet is `gzip`

#### Scenario: Raw fallback
- **WHEN** a decoded payload decompresses with neither zlib nor gzip
- **THEN** the content facet is `bytes`

#### Scenario: Standard encoding
- **WHEN** a payload is valid standard base64 and also valid URL-safe base64
- **THEN** the encoding facet is `base64`

#### Scenario: URL-safe encoding
- **WHEN** a payload requires the URL-safe alphabet
- **THEN** the encoding facet is `urlsafe`

### Requirement: Raw re-encode for undecodable bytes

When a bytes value cannot be decoded, the system SHALL offer a raw re-encode operation. It SHALL encode the current text as UTF-8 bytes and store those bytes as base64, with content `bytes` and encoding `base64`.

#### Scenario: Re-encode plain text
- **WHEN** raw re-encode is applied to `hello`
- **THEN** the stored value is `aGVsbG8=` with content `bytes` and encoding `base64`

#### Scenario: Facets become valid
- **WHEN** raw re-encode completes
- **THEN** the value decodes successfully and normal content and encoding targets are available

#### Scenario: Undecodable value is not changed otherwise
- **WHEN** an undecodable bytes value is opened in the subtype menu
- **THEN** no content or encoding target is offered until raw re-encode is applied

## MODIFIED Requirements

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
- **THEN** its inferred type is `bytes`, with content `zlib` or `gzip` when it decompresses and `bytes` otherwise

#### Scenario: Gate counts decoded bytes

- **WHEN** a payload meeting both checks decodes to fewer than the configured number of bytes
- **THEN** its inferred type is `string`

#### Scenario: Gate boundary is inclusive

- **WHEN** a payload meeting both checks decodes to exactly the configured number of bytes
- **THEN** its inferred type is binary

#### Scenario: Padded and unpadded forms agree

- **WHEN** the same payload is presented once with trailing `=` padding and once without it
- **THEN** both forms infer the same binary type and content facet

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
- **THEN** its type is `bytes` with content `zlib` or `gzip`

#### Scenario: Gate uses decoded byte length

- **WHEN** a wrapped payload decodes to fewer than the configured number of bytes
- **THEN** its inferred type remains text regardless of how many characters the wrapping adds

#### Scenario: PEM container stays text

- **WHEN** a payload is presented inside PEM header and footer lines
- **THEN** its inferred type remains multiline text

### Requirement: Binary subtypes decode and re-encode with their own alphabet

The system SHALL decode a bytes value with the alphabet of its encoding facet and decompress it when its content facet is `zlib` or `gzip`. It SHALL re-encode using the current alphabet and content facet when the user edits a value, attaches a file, or changes a facet. Whitespace-wrapped input SHALL be written back as a single normalised line.

#### Scenario: Attaching a file produces URL-safe text

- **WHEN** a file is attached to a bytes value whose encoding facet is `urlsafe`
- **THEN** the resulting value uses the URL-safe alphabet

#### Scenario: Saving decodes URL-safe text

- **WHEN** Save as is used on a URL-safe bytes value
- **THEN** the written bytes equal the original decoded bytes

#### Scenario: Editing re-encodes with the subtype alphabet

- **WHEN** a URL-safe bytes value is edited and committed
- **THEN** the stored text is URL-safe encoded

#### Scenario: Switching subtypes preserves content

- **WHEN** a value is switched from `bytes` to `gzip` and back
- **THEN** the decoded bytes are preserved and each stored form uses the target content facet

#### Scenario: Switching content preserves decoded bytes

- **WHEN** content is changed from `bytes` to `gzip` and back
- **THEN** the decoded bytes are preserved and each stored form uses the target content

#### Scenario: Switching encoding preserves decoded bytes

- **WHEN** encoding is changed from `base64` to `urlsafe`
- **THEN** the decoded bytes are preserved and the stored text uses the URL-safe alphabet

#### Scenario: Wrapped input is saved unwrapped

- **WHEN** a wrapped payload is detected as binary and then edited
- **THEN** the stored text contains no whitespace

### Requirement: Binary subtypes are consistent across the interface

The `bytes` type SHALL be user-selectable, SHALL be displayed with the decoded preview, SHALL report its decoded size in the status bar, and SHALL enable Attach from and Save as for every content and encoding combination.

#### Scenario: Type combobox lists URL-safe subtypes

- **WHEN** the type combobox is opened
- **THEN** it offers one `bytes` entry and no separate zlib, gzip or URL-safe entries

#### Scenario: URL-safe values show a decoded preview

- **WHEN** a URL-safe bytes value is painted
- **THEN** the preview shows the decoded content

#### Scenario: Status bar reports decoded size

- **WHEN** a bytes value is selected
- **THEN** the status bar reports its decoded byte count

#### Scenario: File actions are enabled

- **WHEN** the context menu is opened on a bytes value
- **THEN** Attach from and Save as are enabled

### Requirement: The inference fixture corpus defines expected behaviour

The repository SHALL include a fixture corpus covering true positives (standard and URL-safe), false positives, whitespace-wrapped inputs, intentional strict misses, gate-dependent and ambiguous inputs, and the automated suite SHALL assert the inferred type and facets of every non-ambiguous entry.

#### Scenario: True positives stay binary

- **WHEN** the suite runs against the true-positive entries
- **THEN** each entry infers `bytes` with the expected content and encoding facets

#### Scenario: False positives stay text

- **WHEN** the suite runs against the false-positive entries
- **THEN** each entry infers a text type

#### Scenario: False negatives become binary

- **WHEN** the suite runs against the false-negative entries
- **THEN** each entry infers `bytes` with the expected content and encoding facets

#### Scenario: Intentional misses stay text

- **WHEN** the suite runs against an entry that is canonical base64 but lacks a symbol
- **THEN** its inferred type is text, recording the deliberate strict trade-off

#### Scenario: Ambiguous entries are tracked

- **WHEN** the suite runs against an ambiguous entry
- **THEN** its recorded classification and facets are asserted so a future change to them is visible

## REMOVED Requirements

### Requirement: URL-safe base64 has distinct binary subtypes

**Reason**: The six-type model is replaced by one `bytes` type with a derived encoding facet.

**Migration**: Use `bytes` and choose `urlsafe` from the subtype menu. `bytes (url)` becomes `bytes` with `urlsafe` encoding; `zlib (url)` becomes `bytes` with `zlib` content and `urlsafe` encoding; `gzip (url)` becomes `bytes` with `gzip` content and `urlsafe` encoding.

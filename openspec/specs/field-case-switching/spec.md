# field-case-switching Specification

## Purpose
Convert object field names between identifier-shaped naming styles and space-separated prose
casing, with whole-document, selection, and recursive scopes.

## Requirements

### Requirement: Switch Case menu groups styles into families

The Switch Case submenus SHALL present styles in four groups separated by visual separators:
a snake family, a kebab family, a camel/Pascal family, and a space-joined word family. The
Actions menu and the context menu SHALL use the same group order: `snake_case`,
`SNAKE_CASE_UPPER`, `kebab-case`, `KEBAB-CASE-UPPER`, `camelCase`, `PascalCase`,
`lowercase words`, `Sentence case`, `Title Case`, `UPPERCASE WORDS`.

#### Scenario: Actions menu shows four groups
- **WHEN** the Switch Case submenu in the Actions menu is opened
- **THEN** the ten styles appear in four groups with a separator between each group

#### Scenario: Context menu shows the same grouping
- **WHEN** the Switch Case or Switch Case (Recursive) submenu in the context menu is opened
- **THEN** the ten styles appear in the same four groups and order as the Actions menu

### Requirement: Lowercase and uppercase word styles join words with spaces

The `lowercase words` and `UPPERCASE WORDS` styles SHALL lower-case or upper-case every word of
the field name and join the words with spaces, treating `_` and `-` as word boundaries.

#### Scenario: Lowercase words
- **WHEN** `lowercase words` is applied to `someHTTPField-id`
- **THEN** the key becomes `some http field id`

#### Scenario: Uppercase words
- **WHEN** `UPPERCASE WORDS` is applied to `someHTTPField-id`
- **THEN** the key becomes `SOME HTTP FIELD ID`

### Requirement: Sentence case capitalises the first word of the whole key

`Sentence case` SHALL lower-case every word and capitalise only the first word of the entire key.
The whole key SHALL be treated as one sentence even when it contains non-standard separators such
as `.`, `:`, or `/`.

#### Scenario: Sentence case on a plain key
- **WHEN** `Sentence case` is applied to `someHTTPField-id`
- **THEN** the key becomes `Some http field id`

#### Scenario: Sentence case across dotted segments
- **WHEN** `Sentence case` is applied to `api.v1_field-name`
- **THEN** the key becomes `Api.v1 field name`

#### Scenario: Sentence case with a leading digit
- **WHEN** `Sentence case` is applied to `3d_model`
- **THEN** the key becomes `3d model`

### Requirement: Title Case capitalises every word

`Title Case` SHALL capitalise every word of the field name and lower-case the remaining letters.
Words SHALL be identified by the same boundaries as the other word styles, and small words SHALL be
capitalised too, with no article or preposition exceptions.

#### Scenario: Title Case on a snake key
- **WHEN** `Title Case` is applied to `state_of_the_art`
- **THEN** the key becomes `State Of The Art`

#### Scenario: Title Case across dotted segments
- **WHEN** `Title Case` is applied to `api.v1_field-name`
- **THEN** the key becomes `Api.V1 Field Name`

### Requirement: Word styles preserve non-standard separators

The four word styles SHALL preserve separators other than `_` and `-` verbatim, including `.`,
`:`, `/`, and existing runs of spaces. Only `_` and `-` boundaries SHALL be rendered as spaces.

#### Scenario: Dot is preserved
- **WHEN** a word style is applied to `api.v1_field-name`
- **THEN** the `.` remains in the result

#### Scenario: Existing space run is preserved
- **WHEN** `lowercase words` is applied to `foo  bar`
- **THEN** the key becomes `foo  bar` with both spaces unchanged

### Requirement: Identifier styles treat spaces as word boundaries

The identifier-shaped styles (`snake_case`, `SNAKE_CASE_UPPER`, `kebab-case`,
`KEBAB-CASE-UPPER`, `camelCase`, `PascalCase`) SHALL split runs of whitespace as word boundaries
and render the resulting words in that style's shape (separator-joined, or camel/Pascal
capitalisation), so a key produced by a word style can be converted back to an identifier shape.

#### Scenario: Sentence case back to kebab
- **WHEN** `kebab-case` is applied to `Some http field id`
- **THEN** the key becomes `some-http-field-id`

#### Scenario: Sentence case back to PascalCase
- **WHEN** `PascalCase` is applied to `Some http field id`
- **THEN** the key becomes `SomeHttpFieldId`

#### Scenario: Space runs collapse for identifier styles
- **WHEN** `snake_case` is applied to `Some  http field`
- **THEN** the key becomes `some_http_field`

#### Scenario: CamelCase joins a word and a number
- **WHEN** `camelCase` is applied to `some level 2`
- **THEN** the key becomes `someLevel2`

#### Scenario: PascalCase joins a word and a number
- **WHEN** `PascalCase` is applied to `some level 2`
- **THEN** the key becomes `SomeLevel2`

#### Scenario: Reverse conversion keeps trailing digits attached
- **WHEN** `snake_case` is applied to `someLevel2`
- **THEN** the key becomes `some_level2`

### Requirement: Lossy conversions warn without blocking

A conversion SHALL be considered lossy when the source name and the rendered result tokenize to
different word lists. The conversion SHALL still apply, and a single invocation SHALL report every
lossy rename in one warning, including selection, recursive, and whole-document scopes. Reversible
conversions SHALL NOT warn.

#### Scenario: Single lossy rename warns
- **WHEN** `camelCase` is applied to `level-1`
- **THEN** the key becomes `level1`
- **AND** one warning lists `level-1 -> level1`

#### Scenario: Recursive batch aggregates lossy keys
- **WHEN** `Switch Case (Recursive)` applies `camelCase` to a container holding `x1 123` and `some level 2`
- **THEN** the key names become `x1123` and `someLevel2`
- **AND** one warning lists both affected keys

#### Scenario: Reversible conversion does not warn
- **WHEN** `camelCase` is applied to `some_http_field`
- **THEN** the key becomes `someHttpField`
- **AND** no lossy warning is shown

### Requirement: Word styles operate on object keys within the existing scopes

The word styles SHALL rename only keys of object members. They SHALL be available for the whole
document from the Actions menu, for the selection from the context menu, and recursively under
selected containers from the context menu. Array elements and the document root SHALL NOT be
renamed.

#### Scenario: Whole-document conversion
- **WHEN** `Title Case` is chosen from the Actions menu
- **THEN** every object key in the open document is converted

#### Scenario: Selection conversion
- **WHEN** `Sentence case` is chosen from the context menu on selected rows
- **THEN** only the selected object keys are converted

#### Scenario: Recursive conversion
- **WHEN** `UPPERCASE WORDS` is chosen from Switch Case (Recursive) on a selected container
- **THEN** every object key in that container's subtree is converted

#### Scenario: Array elements are skipped
- **WHEN** a word style is applied to a selection containing an array
- **THEN** the array's elements are not renamed

### Requirement: Word-style renames are atomic and undoable

A word-style conversion SHALL reject the entire operation when it would create duplicate sibling
names. One invocation SHALL be undone as one step, and names that do not change SHALL NOT create
an undo entry.

#### Scenario: Duplicate collision rejects the batch
- **WHEN** converting both `foo_bar` and `foo bar` to `lowercase words` in the same object
- **THEN** no key is renamed

#### Scenario: One undo restores all keys
- **WHEN** a multi-key word-style conversion is undone once
- **THEN** every key returns to its previous name in one step

#### Scenario: No-op conversion adds no undo entry
- **WHEN** `lowercase words` is applied to keys already in that form
- **THEN** no undo entry is created

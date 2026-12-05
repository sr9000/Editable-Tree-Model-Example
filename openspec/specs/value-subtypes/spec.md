# value-subtypes Specification

## Purpose

Defines how a value's shape is interpreted as a derived subtype, how quiet defaults are presented, and how keyboard and context-menu targets mutate a value into a chosen subtype.

## Requirements

### Requirement: Value subtypes are derived, not stored

The system SHALL derive a value's subtype from its current type and value on demand. Subtype state SHALL NOT be stored in the document, serialized, or exposed as an independent editable field. Loading, editing, undoing or changing a type SHALL recompute the subtype from the resulting value.

#### Scenario: Derived on load
- **WHEN** a document containing the fraction `1/3` is loaded as a percent
- **THEN** its subtype is the close fraction `percent ~1/3`

#### Scenario: Recomputed after an edit
- **WHEN** a zero integer is edited to `-4`
- **THEN** its subtype becomes the negative integer and it is no longer muted

#### Scenario: Recomputed after undo
- **WHEN** a value is edited to zero and the edit is undone
- **THEN** the previous value's subtype is restored from the restored value

#### Scenario: Not serialized
- **WHEN** a document is saved
- **THEN** no subtype field is written and the value is saved in its normal representation

### Requirement: Whole-value default subtypes use the null style

The system SHALL render null, empty text, empty array, empty object, zero integer, zero float, false boolean and zero percent with the theme's null foreground and italic. Only the value cell SHALL be affected.

#### Scenario: Null value
- **WHEN** a null value is painted
- **THEN** its value cell uses the null style

#### Scenario: Empty string
- **WHEN** an empty string is painted
- **THEN** its value cell uses the null style

#### Scenario: Empty array
- **WHEN** an empty array is painted
- **THEN** its value cell uses the null style and displays `[]`

#### Scenario: Empty object
- **WHEN** an empty object is painted
- **THEN** its value cell uses the null style and displays `{}`

#### Scenario: Zero integer
- **WHEN** an integer with value `0` is painted
- **THEN** its value cell uses the null style

#### Scenario: Zero float
- **WHEN** a float with value `0.0` is painted
- **THEN** its value cell uses the null style

#### Scenario: False boolean
- **WHEN** a boolean with value `false` is painted
- **THEN** its value cell uses the null style

#### Scenario: Zero percent
- **WHEN** a percent with value `0` is painted
- **THEN** its value cell uses the null style

#### Scenario: Other columns are unaffected
- **WHEN** a muted value is painted
- **THEN** its name and type cells keep their normal styles

### Requirement: Muted appearance yields to selection and validation

A selected row SHALL use the selection foreground instead of the muted foreground. A validation error or warning foreground and badge SHALL override the muted appearance.

#### Scenario: Selection unmutes
- **WHEN** a muted value row is selected
- **THEN** its value uses the selection foreground

#### Scenario: Validation wins
- **WHEN** a muted value has a validation error or warning
- **THEN** the validation foreground and badge are shown instead of the muted appearance

#### Scenario: Read-only rows still mute
- **WHEN** a read-only row contains a muted value
- **THEN** the value is muted and the row remains read-only

### Requirement: Empty containers render as literals

The value cell of an empty array SHALL display `[]`; the value cell of an empty object SHALL display `{}`. Non-empty containers SHALL keep their child count and preview.

#### Scenario: Empty array literal
- **WHEN** an array with no children is painted
- **THEN** its value cell displays `[]`

#### Scenario: Empty object literal
- **WHEN** an object with no children is painted
- **THEN** its value cell displays `{}`

#### Scenario: Non-empty array keeps its count
- **WHEN** an array with three children is painted
- **THEN** its value cell shows `[3 items]` and the preview

#### Scenario: Non-empty object keeps its count
- **WHEN** an object with three children is painted
- **THEN** its value cell shows `{3 keys}` and the preview

### Requirement: Round floats mute only the trailing .0

A float whose fractional part is zero SHALL keep the float style for its digits and SHALL mute only the trailing `.0`. This SHALL apply to positive, negative and exponent forms. A zero float SHALL use the whole-value null style instead.

#### Scenario: Positive round float
- **WHEN** `42.0` is painted
- **THEN** only `.0` uses the null foreground

#### Scenario: Negative round float
- **WHEN** `-42.0` is painted
- **THEN** only `.0` uses the null foreground

#### Scenario: Exponent round float
- **WHEN** `1.0e6` is painted
- **THEN** only `.0` uses the null foreground

#### Scenario: Zero float uses whole-value muting
- **WHEN** `0.0` is painted
- **THEN** the whole value uses the null style

#### Scenario: Non-round float is not muted
- **WHEN** `3.5` is painted
- **THEN** no part of the value is muted

### Requirement: Datetime subtypes partition by midnight and offset

A zoned datetime SHALL be classified as `dt+utc_timezone` when its time is non-midnight and its offset is zero, `dt+timezone` when its time is non-midnight and its offset is non-zero, `dt+midnight_tz` when its time is midnight and its offset is non-zero, and `dt+utc_midnight` when both are zero. Midnight SHALL mean exactly `00:00:00.000000000`.

#### Scenario: Non-midnight UTC offset
- **WHEN** a zoned datetime shows a non-midnight time and `+00:00`
- **THEN** its subtype is `dt+utc_timezone`

#### Scenario: Non-midnight non-zero offset
- **WHEN** a zoned datetime shows a non-midnight time and `+05:30`
- **THEN** its subtype is `dt+timezone`

#### Scenario: Midnight with a non-zero offset
- **WHEN** a zoned datetime shows `00:00:00` and `+05:30`
- **THEN** its subtype is `dt+midnight_tz`

#### Scenario: Midnight at UTC
- **WHEN** a zoned datetime shows `00:00:00` and `+00:00`
- **THEN** its subtype is `dt+utc_midnight`

#### Scenario: Fractional seconds are not midnight
- **WHEN** a datetime shows `00:00:00.5`
- **THEN** it is not classified as a midnight subtype

### Requirement: Datetime component muting is limited to the classified span

For `dt+utc_timezone`, only the timezone offset SHALL be muted. For
`dt+midnight_tz` and a naive datetime at midnight, only the midnight component
(`T00:00:00` or ` 00:00:00` according to the separator) SHALL be muted. For
`dt+utc_midnight` and `midnight utc`, the span from `T` to the end SHALL be
muted. `dt+timezone` SHALL NOT be muted: a non-zero offset carries real
information. The rest of the value SHALL keep the datetime style, and a
non-midnight UTC datetime SHALL not be muted.

#### Scenario: Offset-only muting
- **WHEN** `2024-06-01T12:34:56+05:30` is painted
- **THEN** the offset stays visible and no part of the value is muted, because a non-zero offset carries information

#### Scenario: UTC offset-only muting
- **WHEN** `2024-06-01T12:34:56+00:00` is painted
- **THEN** only `+00:00` is muted

#### Scenario: Midnight-with-offset muting
- **WHEN** `2024-06-01T00:00:00+05:30` is painted
- **THEN** only `T00:00:00` is muted

#### Scenario: UTC-midnight muting
- **WHEN** `2024-06-01T00:00:00+00:00` is painted
- **THEN** the span from `T` to the end is muted

#### Scenario: Naive midnight muting
- **WHEN** a naive datetime at `00:00:00` is painted
- **THEN** only the midnight component is muted

#### Scenario: Non-midnight UTC datetime is not muted
- **WHEN** a UTC datetime with a non-midnight time is painted
- **THEN** no part of the value is muted

### Requirement: Percent close fractions use a 1/100th window

A percent SHALL be classified as an exact catalog fraction only when it equals a
terminating catalog fraction (denominator 2, 4, 5, 8 or 10). A repeating catalog
fraction (denominator 3, 6, 7 or 9) SHALL never be exact: JSON, YAML and the
numeric editors use finite decimal representations, so the fraction is an
interpretation of the value, not an assignment that can be stored. A percent SHALL be classified as
close when the absolute difference from a catalog fraction is at most `1/100`;
the nearest catalog fraction SHALL win. Exact and close fractions SHALL keep the
percent style and SHALL NOT be muted. Labels SHALL use the catalog glyph: exact
`percent ½`, approximate `percent ~⅓`, and no match keeps `percent`.

#### Scenario: Exact half
- **WHEN** a percent has value `0.5`
- **THEN** its subtype is the exact fraction `½` and its Type cell reads `percent ½`

#### Scenario: Exact two-fifths
- **WHEN** a percent has value `0.4`
- **THEN** its subtype is the exact fraction `⅖` and its Type cell reads `percent ⅖`

#### Scenario: Close third
- **WHEN** a percent has value `0.33`
- **THEN** its subtype is the close fraction `~⅓`

#### Scenario: Long close third
- **WHEN** a percent has value `0.3333`
- **THEN** its subtype is the close fraction `~⅓`

#### Scenario: Boundary close half
- **WHEN** a percent has value `0.51`
- **THEN** its subtype is the close fraction `~½`, because the `1/100th` window is inclusive

#### Scenario: Just outside the window
- **WHEN** a percent has value `0.52`
- **THEN** no catalog fraction is within the `1/100th` window

#### Scenario: No close fraction
- **WHEN** a percent has value `0.42`
- **THEN** no catalog fraction is within the `1/100th` window

#### Scenario: Negative percent is not muted
- **WHEN** a percent has a negative value
- **THEN** its value is not muted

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

### Requirement: Choosing a target mutates through undo

Choosing a target SHALL perform a normal undoable value or type edit through the document's edit path. A single row SHALL produce one undo command; a multi-row action SHALL produce one compound command. Undo SHALL restore the previous type and value.

#### Scenario: Single-row undo
- **WHEN** a target is applied to one row and then undone
- **THEN** the previous type and value are restored

#### Scenario: Multi-row undo
- **WHEN** a target is applied to several rows and then undone once
- **THEN** every selected row returns to its previous type and value

#### Scenario: Null undo
- **WHEN** a row is set to null and the edit is undone
- **THEN** the previous type and value are restored

#### Scenario: Clear undo
- **WHEN** a container is cleared and the edit is undone
- **THEN** its children are restored

### Requirement: Negate and inverse are actions

Integer and float menus SHALL offer `Negate`, which toggles the sign. Zero SHALL have no negate target. Percent menus SHALL offer `Inverse`, which replaces the value with `1 - value` and is offered only for values in `0..100%`. `Negate`, `Inverse` and `Round negative` SHALL be plain action entries and SHALL NOT show a checked state.

#### Scenario: Negate a positive value
- **WHEN** `Negate` is chosen on `4`
- **THEN** the value becomes `-4`

#### Scenario: Negate a negative value
- **WHEN** `Negate` is chosen on `-4`
- **THEN** the value becomes `4`

#### Scenario: Zero has no negate target
- **WHEN** `Alt+T` is pressed on `0`
- **THEN** `Negate` is not offered

#### Scenario: Inverse a percent
- **WHEN** `Inverse` is chosen on `33%`
- **THEN** the value becomes `67%`

#### Scenario: Inverse outside the range
- **WHEN** `Alt+T` is pressed on a percent outside `0..100%`
- **THEN** `Inverse` is not offered

#### Scenario: Actions are unchecked
- **WHEN** the menu opens on any integer, float or percent row
- **THEN** `Negate`, `Inverse` and `Round negative` have no checkmark and no state marker

### Requirement: Zero and round targets

Integer, float and percent menus SHALL offer `Zero`. Float menus SHALL offer `Round`, which truncates the fractional part toward zero, and `Round negative`, which makes the value negative and truncates its fraction. `Round negative` SHALL be a first-class target and a plain action. `Zero` and `Round` states SHALL be checked when current.

#### Scenario: Zero integer
- **WHEN** `Zero` is chosen on an integer
- **THEN** the value becomes `0`

#### Scenario: Zero float
- **WHEN** `Zero` is chosen on a float
- **THEN** the value becomes `0.0`

#### Scenario: Round a positive float
- **WHEN** `Round` is chosen on `3.7`
- **THEN** the value becomes `3.0`

#### Scenario: Round a negative float
- **WHEN** `Round` is chosen on `-3.7`
- **THEN** the value becomes `-3.0`

#### Scenario: Round negative
- **WHEN** `Round negative` is chosen on `3.7`
- **THEN** the value becomes `-3.0`

#### Scenario: Round state is checked
- **WHEN** the menu opens on `3.0`
- **THEN** `Round` is checked

### Requirement: Percent fraction targets and rounding

The percent menu SHALL offer the 18 catalog fractions in ascending value order. A fraction with a terminating decimal SHALL be stored exactly; a fraction with a repeating decimal (denominator 3, 6, 7 or 9) SHALL be rounded to two decimal places of percentage. Fractions SHALL remain available outside `0..100%`.

#### Scenario: Exact half
- **WHEN** `1/2` is chosen
- **THEN** the stored value is exactly `0.5`

#### Scenario: Rounded third
- **WHEN** `1/3` is chosen
- **THEN** the stored value is `0.3333` and the tree shows `33.33%`

#### Scenario: Rounded sixth
- **WHEN** `1/6` is chosen
- **THEN** the stored value is `0.1667`

#### Scenario: Rounded seventh
- **WHEN** `1/7` is chosen
- **THEN** the stored value is `0.1429`

#### Scenario: Rounded ninth
- **WHEN** `1/9` is chosen
- **THEN** the stored value is `0.1111`

#### Scenario: Fractions outside the range
- **WHEN** the current percent is `150%`
- **THEN** the fraction targets are still offered

### Requirement: Percent fraction menu presentation

Percent fraction entries SHALL use glyph labels. The featured set `1/10`, `1/9`, `1/7`, `1/5`, `1/3`, `2/5`, `3/5`, `2/3` and `4/5` SHALL be bold. Fractions with denominators 2, 4 and 8 SHALL carry `half`, `quarter` and `eighth` annotations. The current exact or close fraction SHALL be checked, and a close fraction SHALL be annotated `percent ~<fraction>`.

#### Scenario: Featured entries are bold
- **WHEN** the fraction menu opens
- **THEN** the featured set is rendered in bold

#### Scenario: Simple fractions are annotated
- **WHEN** the fraction menu opens
- **THEN** `1/2`, `1/4` and `1/8` carry half, quarter and eighth annotations

#### Scenario: Exact fraction is checked
- **WHEN** the current value is exactly `1/2`
- **THEN** the `1/2` entry is checked

#### Scenario: Close fraction is checked and annotated
- **WHEN** the current value is `33%`
- **THEN** the `1/3` entry is checked and annotated `percent ~1/3`

#### Scenario: No fraction is checked
- **WHEN** the current value is `40%`
- **THEN** no fraction entry is checked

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

### Requirement: Time targets

The time menu SHALL offer `Midnight`, `Noon` and `Zero sub-second`. Midnight SHALL set `00:00:00.000000000`; noon SHALL set `12:00:00.000000000`; zero sub-second SHALL set seconds and nanoseconds to zero while preserving hours and minutes.

#### Scenario: Midnight
- **WHEN** `Midnight` is chosen on `14:37:12`
- **THEN** the time becomes `00:00:00.000000000`

#### Scenario: Noon
- **WHEN** `Noon` is chosen on `14:37:12`
- **THEN** the time becomes `12:00:00.000000000`

#### Scenario: Zero sub-second
- **WHEN** `Zero sub-second` is chosen on `14:37:12.5`
- **THEN** the time becomes `14:37:00.000000000`

### Requirement: Datetime targets use wall-clock flags

The datetime menu SHALL offer wall-clock targets. A naive datetime SHALL offer `Midnight`. A zoned datetime SHALL offer `Midnight`, `UTC timezone` and `Midnight UTC`. A UTC datetime SHALL offer `Midnight UTC`. `Midnight` SHALL set the time to `00:00` without changing the date or offset; `UTC timezone` SHALL set the offset to `+00:00` without changing the date or wall-clock time; `Midnight UTC` SHALL set both.

#### Scenario: Naive midnight
- **WHEN** `Midnight` is chosen on a naive datetime
- **THEN** its time becomes `00:00` and its date is unchanged

#### Scenario: Zoned midnight
- **WHEN** `Midnight` is chosen on a zoned datetime
- **THEN** its time becomes `00:00`, its date and offset are unchanged

#### Scenario: UTC timezone
- **WHEN** `UTC timezone` is chosen on `2024-06-01T12:34:56+05:30`
- **THEN** the value becomes `2024-06-01T12:34:56+00:00`

#### Scenario: Midnight UTC on a zoned datetime
- **WHEN** `Midnight UTC` is chosen on `2024-06-01T12:34:56+05:30`
- **THEN** the value becomes `2024-06-01T00:00:00+00:00`

#### Scenario: Midday UTC stays midday UTC
- **WHEN** `UTC timezone` is chosen on a UTC datetime with a non-midnight time
- **THEN** the time and date are unchanged and the value remains UTC

### Requirement: Text and boolean targets

Every text type SHALL offer `Empty`, which sets an empty string and allows the empty or whitespace pseudo-type to be derived. Boolean SHALL offer `False`, which sets the value to `false`.

#### Scenario: Empty a string
- **WHEN** `Empty` is chosen on a string
- **THEN** the value becomes an empty string

#### Scenario: Empty multiline text
- **WHEN** `Empty` is chosen on multiline text
- **THEN** the value becomes empty and the empty-multiline subtype is derived

#### Scenario: Empty unicode, text and secret values
- **WHEN** `Empty` is chosen on a unicode, text or secret text value
- **THEN** the value becomes an empty string

#### Scenario: Set boolean false
- **WHEN** `False` is chosen on `true`
- **THEN** the value becomes `false`

### Requirement: Null target and lossy container guard

Every row type SHALL offer `Null`, which sets the type to null and the value to null. A multi-selection may null leaves across families; a container may be nulled only when selected alone, and the system SHALL ask for confirmation when it has children. The root row SHALL NOT offer null.

#### Scenario: Null a leaf
- **WHEN** `Null` is chosen on a leaf
- **THEN** the row becomes a null value

#### Scenario: Null mixed leaves
- **WHEN** leaves of several families are selected and `Null` is chosen
- **THEN** every leaf becomes null in one undo step

#### Scenario: Null an empty container
- **WHEN** `Null` is chosen on an empty container selected alone
- **THEN** the container becomes null

#### Scenario: Null a non-empty container
- **WHEN** `Null` is chosen on a container with children selected alone
- **THEN** a confirmation is requested before the children are dropped

#### Scenario: Null multiple containers
- **WHEN** more than one container is selected
- **THEN** null is not offered

#### Scenario: Null on the root
- **WHEN** the document root is current
- **THEN** null is not offered

### Requirement: Clear target for containers

Arrays and objects SHALL offer `Clear`, which removes all children while keeping the container type. Clear SHALL be disabled when the container is already empty. When one or more selected containers are non-empty, the system SHALL ask once before clearing; empty containers SHALL be no-ops. Clear SHALL produce one compound undo command. The root row SHALL NOT offer Clear.

#### Scenario: Clear an array
- **WHEN** `Clear` is chosen on an array with children
- **THEN** the array loses all children and keeps its type

#### Scenario: Clear an object
- **WHEN** `Clear` is chosen on an object with children
- **THEN** the object loses all children and keeps its type

#### Scenario: Clear is disabled when empty
- **WHEN** the menu opens on an already-empty container
- **THEN** `Clear` is disabled

#### Scenario: One prompt for multiple containers
- **WHEN** several non-empty containers are selected and `Clear` is chosen
- **THEN** one confirmation is shown for the whole selection

#### Scenario: Empty containers are no-ops
- **WHEN** a selection mixes empty and non-empty containers and `Clear` is chosen
- **THEN** only the non-empty containers change

#### Scenario: Clear undo
- **WHEN** `Clear` is applied and undone
- **THEN** the removed children are restored

#### Scenario: Clear on the root
- **WHEN** the document root is current
- **THEN** clear is not offered

### Requirement: Multi-select rules

A target SHALL apply to all selected rows only when every row shares an underground: integer, float, percent, text, date, time, datetime family, or bytes. Null is the exception for leaves across families. Affix numbers SHALL not participate. A multi-row action SHALL produce one compound undo command, and a checkmark SHALL appear only when every selected row matches that target.

#### Scenario: Same family applies
- **WHEN** several integers are selected and `Negate` is chosen
- **THEN** every integer is negated in one undo step

#### Scenario: Mixed families are rejected
- **WHEN** an integer and a string are selected
- **THEN** no shared target menu is offered

#### Scenario: Percent is its own family
- **WHEN** percent and integer rows are selected together
- **THEN** no shared target menu is offered

#### Scenario: Bytes is its own family
- **WHEN** bytes and string rows are selected together
- **THEN** no shared target menu is offered

#### Scenario: Datetime family shares targets
- **WHEN** naive, zoned and UTC datetime rows are selected together
- **THEN** the shared datetime targets are offered

#### Scenario: Affix numbers are excluded
- **WHEN** currency and units rows are selected
- **THEN** no numeric target menu is offered

#### Scenario: Null crosses leaf families
- **WHEN** leaves from several families are selected
- **THEN** null is offered

#### Scenario: Checkmark requires full agreement
- **WHEN** selected rows hold different values for the same target
- **THEN** that target is not checked

### Requirement: Bytes content and encoding targets

The bytes menu SHALL offer content targets `bytes`, `zlib` and `gzip` and encoding targets `base64` and `urlsafe`. Changing content SHALL preserve the decoded bytes and re-encode with the current encoding; changing encoding SHALL preserve the decoded bytes and the current content. The current content and encoding SHALL each be checked.

#### Scenario: Change content
- **WHEN** `gzip` is chosen on a zlib payload
- **THEN** the decoded bytes are preserved and the stored text is gzip-compressed in the same encoding

#### Scenario: Change encoding
- **WHEN** `urlsafe` is chosen on a standard payload
- **THEN** the decoded bytes are preserved and the stored text uses the URL-safe alphabet

#### Scenario: Content and encoding are independent
- **WHEN** content is changed and then encoding is changed
- **THEN** both facets end at the chosen values with the same decoded bytes

#### Scenario: Current facets are checked
- **WHEN** the bytes menu opens on a zlib URL-safe value
- **THEN** `zlib` and `urlsafe` are checked

#### Scenario: Bytes multi-select
- **WHEN** several bytes rows are selected and a content target is chosen
- **THEN** every row is re-encoded in one undo step

### Requirement: Bytes raw re-encode for undecodable values

When a bytes value cannot be decoded, the menu SHALL offer `Raw re-encode`. It SHALL encode the current text as UTF-8 bytes, then encode those bytes as base64, set content to `bytes`, and set encoding to `base64`. Content and encoding targets SHALL not be offered for an undecodable value.

#### Scenario: Raw re-encode text
- **WHEN** `Raw re-encode` is chosen on the text `hello`
- **THEN** the value becomes `aGVsbG8=` with content `bytes` and encoding `base64`

#### Scenario: Undecodable value menu
- **WHEN** the menu opens on an undecodable bytes value
- **THEN** only `Raw re-encode` and `Null` are offered

#### Scenario: Invalid state is cleared
- **WHEN** `Raw re-encode` is applied
- **THEN** the value decodes successfully and the normal content and encoding targets become available

### Requirement: Right-click Subtype submenu

The tree context menu SHALL include a `Subtype` submenu after the Paste group for editable name and value cells. It SHALL list the same targets and follow the same applicability, checkmark, multi-select and guard rules as `Alt+T`.

#### Scenario: Submenu placement
- **WHEN** the context menu opens on an editable name or value cell
- **THEN** `Subtype` appears after the Paste group

#### Scenario: Target applies to the selection
- **WHEN** a target is chosen from the `Subtype` submenu
- **THEN** it applies to the current selection under the same rules as `Alt+T`

#### Scenario: Read-only row
- **WHEN** the context menu opens on a read-only row
- **THEN** the `Subtype` submenu is absent or disabled

#### Scenario: Type-cell menu is unaffected
- **WHEN** the context menu opens on the type cell
- **THEN** it opens the type selector and does not show the `Subtype` submenu

### Requirement: Excluded values and theme fallback

Whitespace-only strings, zero currency or units numbers, and raw numeric values
SHALL NOT be muted by the whole-value rules. When the active theme has no null
foreground, muted text SHALL use the palette's base foreground. Date text
formats SHALL NOT change; percent previews SHALL follow the percent preview
precision rule.

#### Scenario: Whitespace-only string
- **WHEN** a whitespace-only string is painted
- **THEN** it keeps its normal text style and whitespace preview

#### Scenario: Zero currency
- **WHEN** a zero currency value is painted
- **THEN** it is not muted

#### Scenario: Raw numeric value
- **WHEN** a raw numeric value is painted
- **THEN** it is not muted

#### Scenario: Missing null foreground
- **WHEN** the active theme defines no null foreground
- **THEN** muted text uses the palette's base foreground

#### Scenario: Percent format is unchanged
- **WHEN** a percent value is painted
- **THEN** it renders as a percentage under the percent preview precision rule

#### Scenario: Date format is unchanged
- **WHEN** a date value is painted
- **THEN** it still renders in its existing ISO form

### Requirement: Empty text renders as a quoted empty string

The value cell of an empty string or empty multiline value SHALL display `""`
instead of a placeholder such as `<empty>`. Whitespace-only text previews SHALL
remain unchanged.

#### Scenario: Empty single-line string
- **WHEN** an empty string value is painted
- **THEN** its value cell displays `""` and uses the whole-value muted style

#### Scenario: Empty multiline text
- **WHEN** an empty multiline value is painted
- **THEN** its value cell displays `""` and uses the whole-value muted style

#### Scenario: Whitespace-only text is unchanged
- **WHEN** a whitespace-only string is painted
- **THEN** its value cell keeps the whitespace preview and is not rendered as `""`

#### Scenario: Empty type names are preserved
- **WHEN** an empty single-line or empty multiline row is shown
- **THEN** its Type cell still reads `empty string` or `empty multiline`

### Requirement: Derived subtypes supply a Type-column display label

The classification that drives a value's styling SHALL also supply an optional
Type-column display label. When a subtype has a label, the Type cell SHALL show
that label; otherwise it SHALL show the row's family label. The label is
presentation only: the stored `JsonType`, the type combo and saved output SHALL
remain unchanged.

#### Scenario: Round float label
- **WHEN** a positive float with a zero fraction is shown
- **THEN** its Type cell reads `round float`

#### Scenario: Negative numeric labels
- **WHEN** `-4`, `-3.5` or `-42.0` is shown as an integer or float
- **THEN** its Type cell reads `negative integer`, `negative float` or `negative round`

#### Scenario: Time labels
- **WHEN** a time is exactly `00:00:00.000000000` or `12:00:00.000000000`
- **THEN** its Type cell reads `midnight time` or `noontime`

#### Scenario: Empty container labels
- **WHEN** an empty array or empty object is shown
- **THEN** its Type cell reads `empty array` or `empty object`

#### Scenario: Zero and false labels
- **WHEN** a zero integer, zero float, zero percent or false boolean is shown
- **THEN** its Type cell reads `zero integer`, `zero float`, `zero percent` or `false boolean`

#### Scenario: Exact fraction label
- **WHEN** a percent equals a terminating catalog fraction, such as `0.5`
- **THEN** its Type cell reads the fraction glyph, for example `percent ½`

#### Scenario: Close fraction label
- **WHEN** a percent is close to a catalog fraction, such as `33%`, `33.33%` or `51%`
- **THEN** its Type cell reads the approximation, for example `percent ~⅓` or `percent ~½`

#### Scenario: Unmatched percent keeps the family label
- **WHEN** a percent matches no catalog fraction, such as `42%`
- **THEN** its Type cell reads `percent`

#### Scenario: Naive midnight datetime label
- **WHEN** a naive datetime is exactly at midnight
- **THEN** its Type cell reads `midnight date`

#### Scenario: Zoned datetime labels
- **WHEN** a zoned datetime is shown
- **THEN** its Type cell reads `dt+timezone` for a non-midnight non-zero offset, `dt+utc_timezone` for a non-midnight zero offset, `dt+midnight_tz` for a midnight non-zero offset, or `dt+utc_midnight` for a midnight zero offset

#### Scenario: UTC midnight datetime label
- **WHEN** a datetime UTC value is exactly at midnight
- **THEN** its Type cell reads `midnight utc`

#### Scenario: Bytes facet labels
- **WHEN** a bytes value has content `bytes`, `zlib` or `gzip` and encoding `base64` or `urlsafe`
- **THEN** its Type cell reads `bytes`, `zlib`, `gzip`, `bytes (url)`, `zlib (url)` or `gzip (url)` respectively

#### Scenario: Ordinary values keep the family label
- **WHEN** a plain positive integer, positive non-round float, string, null or non-midnight datetime is shown
- **THEN** its Type cell reads the family label such as `integer`, `float`, `string`, `null`, `datetime` or `datetime utc`

#### Scenario: Type editing is unaffected
- **WHEN** the Type cell of a `round float` row is opened
- **THEN** the combo reports the stored type `float`, and choosing a type commits that type normally

#### Scenario: Label is not serialized
- **WHEN** a document containing a labelled subtype is saved
- **THEN** only the ordinary value is written and no subtype label appears in the output

### Requirement: Negative numeric values are named subtypes

A negative integer SHALL be classified as `negative integer`, a negative float
with a fractional part as `negative float`, and a negative float with a zero
fractional part as `negative round`. The first two SHALL keep the normal family
style, and `negative round` SHALL mute only the trailing `.0`. Zero SHALL remain
`zero integer` or `zero float` and keep whole-value muting.

#### Scenario: Negative integer
- **WHEN** `-4` is shown as an integer
- **THEN** its Type cell reads `negative integer` and its value keeps the normal integer style

#### Scenario: Negative float
- **WHEN** `-3.5` is shown as a float
- **THEN** its Type cell reads `negative float` and no part of the value is muted

#### Scenario: Negative round float
- **WHEN** `-42.0` is shown as a float
- **THEN** its Type cell reads `negative round` and only `.0` is muted

#### Scenario: Negative exponent round float
- **WHEN** `-1.0e6` is shown as a float
- **THEN** its Type cell reads `negative round` and only `.0` is muted

#### Scenario: Negative zero is still zero
- **WHEN** `-0.0` is shown as a float
- **THEN** its Type cell reads `zero float` and the whole value is muted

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

### Requirement: Time values classify midnight and noon

A time SHALL be classified as `midnight time` when its hour, minute, second and
sub-second are all zero, and as `noontime` when its hour is 12 and every other
component is zero. Otherwise it keeps the `time` family label. `midnight time`
SHALL use the whole-value null style; `noontime` SHALL keep the normal time
style.

#### Scenario: Midnight time
- **WHEN** a time value is midnight, for example `00:00` or `00:00:00.000000000`
- **THEN** its Type cell reads `midnight time` and the whole value is muted

#### Scenario: Noontime
- **WHEN** a time value is noon, for example `12:00` or `12:00:00.000000000`
- **THEN** its Type cell reads `noontime` and no part of the value is muted

#### Scenario: Fractional seconds are neither midnight nor noon
- **WHEN** a time value is `00:00:00.5` or `12:00:00.5`
- **THEN** its Type cell keeps the `time` family label and is not muted

#### Scenario: Ordinary time keeps the family label
- **WHEN** a time value is `14:37:12`
- **THEN** its Type cell reads `time`

### Requirement: Percent and float values are finite decimals

A float or percent value SHALL be stored as a finite decimal rational. Read,
write and edit paths SHALL not leave an infinite-decimal rational such as `1/3`
in memory; repeating catalog fractions are interpretations of finite decimal
approximations.

#### Scenario: Fraction target stores a finite decimal
- **WHEN** `1/3` is chosen from `Alt+T`
- **THEN** the stored value is `0.3333`, not an exact `1/3`

#### Scenario: Save keeps a finite decimal
- **WHEN** a value near `1/3` is saved as JSON or YAML and reloaded
- **THEN** it round-trips as the finite decimal that was stored and never becomes an exact `1/3`

### Requirement: Numeric editors reject rational text

The FLOAT and PERCENT editors SHALL accept decimal or scientific text only and
SHALL reject rational `a/b` text.

#### Scenario: Decimal input is accepted
- **WHEN** `33.33` is entered in a percent field
- **THEN** the stored value is `0.3333`

#### Scenario: Rational input is rejected
- **WHEN** `1/3` or `100/3` is entered in a float or percent field
- **THEN** the value is unchanged and no rational value is committed

### Requirement: Float preview preserves every stored digit

A float preview SHALL render every digit of the stored finite decimal. It SHALL
NOT round to a fixed number of decimal places or significant digits. Exact
exponent notation MAY be used.

#### Scenario: Long finite float
- **WHEN** `123456789.123456789` is painted as a float
- **THEN** the preview contains all of its stored digits

#### Scenario: Exact exponent form
- **WHEN** a float is so large or small that exponent notation is used
- **THEN** the exponent form is exact and no stored digit is dropped

#### Scenario: Round float keeps its fraction
- **WHEN** `42.0` is painted as a float
- **THEN** it shows `42.0` and only `.0` is muted

### Requirement: Percent preview rounds only at or above one percent

A percent preview SHALL show at most two decimal places when the absolute
percentage is at least `1%`, trimming trailing zeros. Below `1%`, it SHALL show
the full stored fractional part in plain decimal notation without rounding or
exponent notation. Zero SHALL render as `0%`.

#### Scenario: Integer percent
- **WHEN** a percent has value `0.5`
- **THEN** the preview is `50%`

#### Scenario: Two-decimal percent
- **WHEN** a percent has value `0.3333`
- **THEN** the preview is `33.33%`

#### Scenario: Rounded large percent
- **WHEN** a percent has value `1.23456789`
- **THEN** the preview is `123.46%`

#### Scenario: One decimal is kept
- **WHEN** a percent has value `0.505`
- **THEN** the preview is `50.5%`

#### Scenario: Below one percent shows the full fraction
- **WHEN** a percent has value `0.000123456789`
- **THEN** the preview is `0.0123456789%`

#### Scenario: Below one percent avoids exponent notation
- **WHEN** a percent has value `0.000000123`
- **THEN** the preview is `0.0000123%`, not `1.23e-05%`

#### Scenario: Zero percent
- **WHEN** a percent has value `0`
- **THEN** the preview is `0%`

#### Scenario: Negative percent below one percent
- **WHEN** a percent has value `-0.005`
- **THEN** the preview is `-0.5%`

### Requirement: Numeric editors show the full stored value

The FLOAT and PERCENT editors SHALL render the full stored finite decimal and
SHALL NOT apply the preview's rounding. The percent editor SHALL show percentage
points with every stored digit.

#### Scenario: Percent editor keeps every digit
- **WHEN** a percent value `0.123456789` is opened for editing
- **THEN** the editor shows `12.3456789%` even though the preview shows `12.35%`

#### Scenario: Float editor keeps every digit
- **WHEN** a float `123456789.123456789` is opened for editing
- **THEN** the editor shows all of its stored digits

#### Scenario: Preview rounding never reaches the editor
- **WHEN** a preview is shortened to two decimals
- **THEN** opening the editor restores the full stored fraction

### Requirement: Partially muted values keep native text geometry

A value painted with muted spans SHALL use the same text rectangle, horizontal
inset and vertical baseline as the native item-view text painting. Adding a
span SHALL NOT shift the visible text.

#### Scenario: Round float alignment
- **WHEN** `3.0` with a muted `.0` is painted beside a plain `3.5` in an equal cell
- **THEN** both texts start at the same horizontal position and share the same baseline

#### Scenario: Datetime offset alignment
- **WHEN** a datetime with a muted offset is painted beside a plain datetime
- **THEN** both texts start at the same horizontal position and share the same baseline

#### Scenario: Selection does not shift text
- **WHEN** a spanned value row is selected
- **THEN** its text does not move horizontally or vertically

#### Scenario: Elided spanned value alignment
- **WHEN** a spanned value is elided because the column is narrow
- **THEN** its visible text keeps the same left inset as an elided plain value

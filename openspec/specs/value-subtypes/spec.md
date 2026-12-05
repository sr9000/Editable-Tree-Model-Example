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

For `dt+timezone` and `dt+utc_timezone`, only the timezone offset SHALL be muted. For `dt+midnight_tz` and a naive datetime at midnight, only `T00:00:00` SHALL be muted. For `dt+utc_midnight`, the span from `T` to the end SHALL be muted. The rest of the value SHALL keep the datetime style, and a non-midnight UTC datetime SHALL not be muted.

#### Scenario: Offset-only muting
- **WHEN** `2024-06-01T12:34:56+05:30` is painted
- **THEN** only `+05:30` is muted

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
- **THEN** only `T00:00:00` is muted

#### Scenario: Non-midnight UTC datetime is not muted
- **WHEN** a UTC datetime with a non-midnight time is painted
- **THEN** no part of the value is muted

### Requirement: Percent close fractions use a 1/100th window

A percent SHALL be classified as an exact catalog fraction when it equals one, and as a close fraction when the absolute difference from a catalog fraction is less than `1/100`. The nearest catalog fraction SHALL win. Exact and close fractions SHALL keep the percent style and SHALL NOT be muted.

#### Scenario: Close third
- **WHEN** a percent has value `0.33`
- **THEN** its subtype is `percent ~1/3`

#### Scenario: Exact half
- **WHEN** a percent has value `0.5`
- **THEN** its subtype is the exact fraction `1/2`

#### Scenario: No close fraction
- **WHEN** a percent has value `0.4`
- **THEN** no catalog fraction is within the 1/100th window

#### Scenario: Negative percent is not muted
- **WHEN** a percent has a negative value
- **THEN** its value is not muted

### Requirement: The subtype menu lists applicable targets

`Alt+T` SHALL open a flat menu for the current row containing only targets applicable to its type. The current target SHALL be checked. The menu SHALL NOT open for a read-only row, an open inline editor, the document root, or a row with no applicable target. The menu SHALL NOT move the current cell and SHALL remain available while the filter is active.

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

Integer and float menus SHALL offer `Negate`, which toggles the sign. Zero SHALL have no negate target. Percent menus SHALL offer `Inverse`, which replaces the value with `1 - value` and is offered only for values in `0..100%`. Negate and inverse SHALL NOT show a checked state.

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
- **THEN** `Negate` and `Inverse` have no checkmark

### Requirement: Zero and round targets

Integer, float and percent menus SHALL offer `Zero`. Float menus SHALL offer `Round`, which truncates the fractional part toward zero, and `Round negative`, which makes the value negative and truncates its fraction. `Round negative` SHALL be a first-class target. Zero and round states SHALL be checked when current.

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

The date menu SHALL offer `1st`, `Last day` and `Leap day`. `1st` SHALL set the day of month to 1; `Last day` SHALL set it to the last day of the current month; `Leap day` SHALL set it to 29 February when the current year is a leap year and SHALL be disabled or omitted otherwise.

#### Scenario: First of the month
- **WHEN** `1st` is chosen on `2024-06-18`
- **THEN** the date becomes `2024-06-01`

#### Scenario: Last day of a 30-day month
- **WHEN** `Last day` is chosen on `2024-06-18`
- **THEN** the date becomes `2024-06-30`

#### Scenario: Last day of February
- **WHEN** `Last day` is chosen on `2024-02-10`
- **THEN** the date becomes `2024-02-29`

#### Scenario: Leap day on a leap year
- **WHEN** `Leap day` is chosen on `2024-06-18`
- **THEN** the date becomes `2024-02-29`

#### Scenario: Leap day on a non-leap year
- **WHEN** the current year is not a leap year
- **THEN** `Leap day` is disabled or omitted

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

Whitespace-only strings, zero currency or units numbers, and raw numeric values SHALL NOT be muted by the whole-value rules. When the active theme has no null foreground, muted text SHALL use the palette's base foreground. Date and percent text formats SHALL NOT change.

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
- **THEN** it still renders as a percentage such as `50%`

#### Scenario: Date format is unchanged
- **WHEN** a date value is painted
- **THEN** it still renders in its existing ISO form

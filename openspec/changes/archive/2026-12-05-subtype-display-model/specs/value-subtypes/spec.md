# Spec Delta

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: The subtype menu lists applicable targets

`Alt+T` SHALL open a flat menu for the current row containing only targets applicable to its type. State targets SHALL form one exclusive set: at most one is current, rendered with a radio indicator where the active style supports it, and with a leading `✔` on bare labels where it does not. Action targets SHALL remain plain and SHALL NOT show a state marker. The menu SHALL NOT open for a read-only row, an open inline editor, the document root, or a row with no applicable target. The menu SHALL NOT move the current cell and SHALL remain available while the filter is active.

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

- **WHEN** the menu lists `Negate`, `Inverse` or `Round negative`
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

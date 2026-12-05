"""Pure derived value subtypes.

A subtype is an interpretation of ``(JsonType, value)`` recomputed on demand.
Nothing here is persisted, and nothing here imports presentation code.
"""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Any

from gmpy2 import mpq
from pandas import Timestamp

from core.datetime_parsing.enums import DateTimeCategory
from core.datetime_parsing.nano_time import NanoTime
from core.datetime_parsing.regex import parse_datetime_text
from core.safe_mpq import safe_mpq_from_any
from tree.codecs.bytes_codec import detect_binary_facets
from tree.types import EMPTY_FAMILY, TEXT_FAMILY, TEXT_MULTI_FAMILY, BinaryEncoding, JsonType

# Fixed English month names shared by the Type column and the subtype menu.
# ``calendar.month_name`` is deliberately avoided because it follows the
# process locale, which would make labels environment-dependent.
MONTH_NAMES: tuple[str, ...] = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


class ValueSubtype(StrEnum):
    OTHER = "other"
    NULL = "null"
    EMPTY_TEXT = "empty_text"
    EMPTY_ARRAY = "empty_array"
    EMPTY_OBJECT = "empty_object"
    ZERO_INTEGER = "zero_integer"
    ZERO_FLOAT = "zero_float"
    NEGATIVE_INTEGER = "negative_integer"
    NEGATIVE_FLOAT = "negative_float"
    NEGATIVE_ROUND = "negative_round"
    FALSE = "false"
    ZERO_PERCENT = "zero_percent"
    ROUND_FLOAT = "round_float"
    TIME_MIDNIGHT = "time_midnight"
    TIME_NOON = "time_noon"
    DATE_FIRST = "date_first"
    DATE_LAST = "date_last"
    DATE_LEAP_DAY = "date_leap_day"
    PERCENT = "percent"
    PERCENT_EXACT = "percent_exact"
    PERCENT_CLOSE = "percent_close"
    DT_PLAIN = "datetime"
    DT_NAIVE_MIDNIGHT = "dt_naive_midnight"
    DT_UTC_TIMEZONE = "dt+utc_timezone"
    DT_TIMEZONE = "dt+timezone"
    DT_MIDNIGHT_TZ = "dt+midnight_tz"
    DT_UTC_MIDNIGHT = "dt+utc_midnight"
    BYTES = "bytes"


# Subtypes that suppress the whole value with the null style.
MUTED_SUBTYPES: frozenset[ValueSubtype] = frozenset(
    {
        ValueSubtype.NULL,
        ValueSubtype.EMPTY_TEXT,
        ValueSubtype.EMPTY_ARRAY,
        ValueSubtype.EMPTY_OBJECT,
        ValueSubtype.ZERO_INTEGER,
        ValueSubtype.ZERO_FLOAT,
        ValueSubtype.FALSE,
        ValueSubtype.ZERO_PERCENT,
        ValueSubtype.TIME_MIDNIGHT,
    }
)


_TYPE_GLYPHS: dict[tuple[int, int], str] = {
    (1, 10): "\u2152",
    (1, 9): "\u2151",
    (1, 8): "\u215b",
    (1, 7): "\u2150",
    (1, 6): "\u2159",
    (1, 5): "\u2155",
    (1, 4): "\u00bc",
    (1, 3): "\u2153",
    (3, 8): "\u215c",
    (2, 5): "\u2156",
    (1, 2): "\u00bd",
    (3, 5): "\u2157",
    (5, 8): "\u215d",
    (2, 3): "\u2154",
    (3, 4): "\u00be",
    (4, 5): "\u2158",
    (5, 6): "\u215a",
    (7, 8): "\u215e",
}


@dataclass(frozen=True)
class FractionSpec:
    """One entry in the fixed percent-fraction catalog."""

    numerator: int
    denominator: int
    featured: bool = False
    annotation: str | None = None

    @property
    def value(self) -> mpq:
        return mpq(self.numerator, self.denominator)

    @property
    def glyph(self) -> str:
        return f"{self.numerator}/{self.denominator}"

    @property
    def type_glyph(self) -> str:
        """Unicode fraction used in the Type-column label."""
        return _TYPE_GLYPHS.get((self.numerator, self.denominator), self.glyph)

    @property
    def exact(self) -> bool:
        """True when the fraction terminates in decimal."""
        return self.denominator in (2, 4, 5, 8, 10)

    @property
    def stored_value(self) -> mpq:
        """The value a menu assignment stores.

        Repeating fractions are rounded to two decimal places of percentage
        (four decimal places of the 0..1 value).
        """
        if self.exact:
            return self.value
        return mpq(str(round(float(self.value), 4)))


# Ascending order.  The featured set is exactly the nine entries marked
# ``featured=True``; denominators 2, 4 and 8 carry simple-name annotations.
PERCENT_FRACTIONS: tuple[FractionSpec, ...] = (
    FractionSpec(1, 10, featured=True),
    FractionSpec(1, 9, featured=True),
    FractionSpec(1, 8, annotation="eighth"),
    FractionSpec(1, 7, featured=True),
    FractionSpec(1, 6),
    FractionSpec(1, 5, featured=True),
    FractionSpec(1, 4, annotation="quarter"),
    FractionSpec(1, 3, featured=True),
    FractionSpec(3, 8, annotation="three eighths"),
    FractionSpec(2, 5, featured=True),
    FractionSpec(1, 2, annotation="half"),
    FractionSpec(3, 5, featured=True),
    FractionSpec(5, 8, annotation="five eighths"),
    FractionSpec(2, 3, featured=True),
    FractionSpec(3, 4, annotation="three quarters"),
    FractionSpec(4, 5, featured=True),
    FractionSpec(5, 6),
    FractionSpec(7, 8, annotation="seven eighths"),
)

# Kept as a small public constant for menu tests and future callers.
FEATURED_FRACTIONS: frozenset[tuple[int, int]] = frozenset(
    (spec.numerator, spec.denominator) for spec in PERCENT_FRACTIONS if spec.featured
)

_CLOSE_WINDOW = mpq(1, 100)


@dataclass(frozen=True)
class FractionMatch:
    spec: FractionSpec
    exact: bool

    @property
    def annotation(self) -> str | None:
        if self.exact:
            return None
        return f"percent ~{self.spec.glyph}"


def _as_mpq(value: Any) -> mpq | None:
    return safe_mpq_from_any(value)


def match_percent_fraction(value: Any) -> FractionMatch | None:
    """Return the exact or nearest catalog fraction for a 0..1 value."""
    q = _as_mpq(value)
    if q is None:
        return None
    # Repeating fractions have no finite decimal spelling, so only a
    # terminating catalog entry can be an exact stored value.
    for spec in PERCENT_FRACTIONS:
        if spec.exact and q == spec.value:
            return FractionMatch(spec, exact=True)
    best: FractionSpec | None = None
    best_distance: mpq | None = None
    for spec in PERCENT_FRACTIONS:
        distance = abs(q - spec.value)
        if best_distance is None or distance < best_distance:
            best = spec
            best_distance = distance
    if best is not None and best_distance is not None and best_distance <= _CLOSE_WINDOW:
        return FractionMatch(best, exact=False)
    return None


_DATETIME_CATEGORIES = {
    JsonType.DATETIME: DateTimeCategory.DateTime,
    JsonType.DATETIMEZONE: DateTimeCategory.DateTimeWithTZ,
    JsonType.DATETIMEUTC: DateTimeCategory.DateTimeUTC,
}


def _datetime_subtype(json_type: JsonType, value: Any) -> ValueSubtype:
    category = _DATETIME_CATEGORIES.get(json_type)
    if category is None or not isinstance(value, str):
        return ValueSubtype.OTHER
    try:
        parsed = parse_datetime_text(value, category)
    except Exception:
        return ValueSubtype.OTHER
    if not isinstance(parsed, Timestamp):
        return ValueSubtype.OTHER

    midnight = (
        parsed.hour == 0
        and parsed.minute == 0
        and parsed.second == 0
        and parsed.microsecond == 0
        and parsed.nanosecond == 0
    )
    if json_type is JsonType.DATETIME:
        return ValueSubtype.DT_NAIVE_MIDNIGHT if midnight else ValueSubtype.DT_PLAIN

    offset = parsed.utcoffset()
    utc = offset == timedelta(0)
    if midnight and utc:
        return ValueSubtype.DT_UTC_MIDNIGHT
    if midnight:
        return ValueSubtype.DT_MIDNIGHT_TZ
    if utc:
        return ValueSubtype.DT_UTC_TIMEZONE
    return ValueSubtype.DT_TIMEZONE


def _time_subtype(value: Any) -> ValueSubtype:
    if not isinstance(value, str):
        return ValueSubtype.OTHER
    try:
        parsed = parse_datetime_text(value, DateTimeCategory.Time)
    except Exception:
        return ValueSubtype.OTHER
    if not isinstance(parsed, NanoTime):
        return ValueSubtype.OTHER

    quiet = parsed.minute == 0 and parsed.second == 0 and parsed.nanosecond == 0
    if parsed.hour == 0 and quiet:
        return ValueSubtype.TIME_MIDNIGHT
    if parsed.hour == 12 and quiet:
        return ValueSubtype.TIME_NOON
    return ValueSubtype.OTHER


def _date_value(value: Any) -> date | None:
    """Parse a DATE value without accepting a datetime for a date."""
    if isinstance(value, datetime):
        return None
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _date_subtype(value: Any) -> ValueSubtype:
    parsed = _date_value(value)
    if parsed is None:
        return ValueSubtype.OTHER
    if parsed.month == 2 and parsed.day == 29:
        return ValueSubtype.DATE_LEAP_DAY
    if parsed.day == 1:
        return ValueSubtype.DATE_FIRST
    if parsed.day == monthrange(parsed.year, parsed.month)[1]:
        return ValueSubtype.DATE_LAST
    return ValueSubtype.OTHER


def classify_subtype(json_type: JsonType | None, value: Any, child_count: int = 0) -> ValueSubtype:
    """Classify the current value into one derived subtype."""
    if json_type is None:
        return ValueSubtype.OTHER

    if json_type is JsonType.NULL:
        return ValueSubtype.NULL

    if json_type is JsonType.ARRAY:
        return ValueSubtype.EMPTY_ARRAY if child_count == 0 else ValueSubtype.OTHER
    if json_type is JsonType.OBJECT:
        return ValueSubtype.EMPTY_OBJECT if child_count == 0 else ValueSubtype.OTHER

    if json_type in TEXT_FAMILY:
        if isinstance(value, str) and value == "":
            return ValueSubtype.EMPTY_TEXT
        # Whitespace-only text keeps its normal style and preview.
        return ValueSubtype.OTHER

    if json_type is JsonType.BOOLEAN:
        return ValueSubtype.FALSE if value is False else ValueSubtype.OTHER

    if json_type is JsonType.INTEGER:
        q = _as_mpq(value)
        if q is None:
            return ValueSubtype.OTHER
        if q == 0:
            return ValueSubtype.ZERO_INTEGER
        return ValueSubtype.NEGATIVE_INTEGER if q < 0 else ValueSubtype.OTHER

    if json_type is JsonType.FLOAT:
        q = _as_mpq(value)
        if q is None:
            return ValueSubtype.OTHER
        if q == 0:
            return ValueSubtype.ZERO_FLOAT
        if q.denominator == 1:
            return ValueSubtype.NEGATIVE_ROUND if q < 0 else ValueSubtype.ROUND_FLOAT
        return ValueSubtype.NEGATIVE_FLOAT if q < 0 else ValueSubtype.OTHER

    if json_type is JsonType.PERCENT:
        q = _as_mpq(value)
        if q is None:
            return ValueSubtype.OTHER
        if q == 0:
            return ValueSubtype.ZERO_PERCENT
        match = match_percent_fraction(q)
        if match is not None:
            return ValueSubtype.PERCENT_EXACT if match.exact else ValueSubtype.PERCENT_CLOSE
        return ValueSubtype.PERCENT

    if json_type is JsonType.DATE:
        return _date_subtype(value)

    if json_type is JsonType.TIME:
        return _time_subtype(value)

    if json_type in (JsonType.DATETIME, JsonType.DATETIMEZONE, JsonType.DATETIMEUTC):
        return _datetime_subtype(json_type, value)

    if json_type is JsonType.BYTES:
        return ValueSubtype.BYTES

    # Empty-string pseudo types are also caught by the TEXT_FAMILY branch.
    if json_type in EMPTY_FAMILY:
        return ValueSubtype.EMPTY_TEXT

    return ValueSubtype.OTHER


def type_label(
    subtype: ValueSubtype,
    json_type: JsonType | None,
    value: Any,
    child_count: int = 0,
) -> str | None:
    """Return the Type-column label for *subtype*, or ``None`` for the family.

    The label is presentation-only; the stored ``JsonType`` is unchanged.
    """
    if subtype is ValueSubtype.EMPTY_TEXT:
        return "empty multiline" if json_type in TEXT_MULTI_FAMILY else "empty string"
    if subtype is ValueSubtype.EMPTY_ARRAY:
        return "empty array"
    if subtype is ValueSubtype.EMPTY_OBJECT:
        return "empty object"
    if subtype is ValueSubtype.ZERO_INTEGER:
        return "zero integer"
    if subtype is ValueSubtype.ZERO_FLOAT:
        return "zero float"
    if subtype is ValueSubtype.ZERO_PERCENT:
        return "zero percent"
    if subtype is ValueSubtype.FALSE:
        return "false boolean"
    if subtype is ValueSubtype.NEGATIVE_INTEGER:
        return "negative integer"
    if subtype is ValueSubtype.NEGATIVE_FLOAT:
        return "negative float"
    if subtype is ValueSubtype.NEGATIVE_ROUND:
        return "negative round"
    if subtype is ValueSubtype.ROUND_FLOAT:
        return "round float"
    if subtype is ValueSubtype.TIME_MIDNIGHT:
        return "midnight time"
    if subtype is ValueSubtype.TIME_NOON:
        return "noontime"
    if subtype is ValueSubtype.DATE_LEAP_DAY:
        return "leap day date"
    if subtype in (ValueSubtype.DATE_FIRST, ValueSubtype.DATE_LAST):
        parsed = _date_value(value)
        if parsed is None:
            return None
        month = MONTH_NAMES[parsed.month - 1]
        return f"1st {month} date" if subtype is ValueSubtype.DATE_FIRST else f"{month} last date"
    if subtype in (ValueSubtype.PERCENT_EXACT, ValueSubtype.PERCENT_CLOSE):
        match = match_percent_fraction(value)
        if match is None:
            return None
        prefix = "percent " if match.exact else "percent ~"
        return f"{prefix}{match.spec.type_glyph}"
    if subtype is ValueSubtype.DT_NAIVE_MIDNIGHT:
        return "midnight date"
    if subtype is ValueSubtype.DT_TIMEZONE:
        return "dt+timezone"
    if subtype is ValueSubtype.DT_UTC_TIMEZONE:
        return "datetime utc" if json_type is JsonType.DATETIMEUTC else "dt+utc_timezone"
    if subtype is ValueSubtype.DT_MIDNIGHT_TZ:
        return "dt+midnight_tz"
    if subtype is ValueSubtype.DT_UTC_MIDNIGHT:
        return "midnight utc" if json_type is JsonType.DATETIMEUTC else "dt+utc_midnight"
    if subtype is ValueSubtype.BYTES:
        if not isinstance(value, str):
            return "bytes"
        facets = detect_binary_facets(value)
        if facets is None:
            return "bytes"
        label = facets.content.value
        if facets.encoding is BinaryEncoding.URLSAFE:
            return f"{label} (url)"
        return label
    return None


__all__ = [
    "FEATURED_FRACTIONS",
    "FractionMatch",
    "FractionSpec",
    "MONTH_NAMES",
    "MUTED_SUBTYPES",
    "PERCENT_FRACTIONS",
    "ValueSubtype",
    "classify_subtype",
    "match_percent_fraction",
    "type_label",
]

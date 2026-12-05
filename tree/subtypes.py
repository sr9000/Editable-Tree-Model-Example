"""Pure derived value subtypes.

A subtype is an interpretation of ``(JsonType, value)`` recomputed on demand.
Nothing here is persisted, and nothing here imports presentation code.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from typing import Any

from gmpy2 import mpq
from pandas import Timestamp

from core.datetime_parsing.enums import DateTimeCategory
from core.datetime_parsing.regex import parse_datetime_text
from core.safe_mpq import safe_mpq_from_any
from tree.types import EMPTY_FAMILY, TEXT_FAMILY, JsonType


class ValueSubtype(StrEnum):
    OTHER = "other"
    NULL = "null"
    EMPTY_TEXT = "empty_text"
    EMPTY_ARRAY = "empty_array"
    EMPTY_OBJECT = "empty_object"
    ZERO_INTEGER = "zero_integer"
    ZERO_FLOAT = "zero_float"
    FALSE = "false"
    ZERO_PERCENT = "zero_percent"
    ROUND_FLOAT = "round_float"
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
    }
)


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
    for spec in PERCENT_FRACTIONS:
        if q == spec.value:
            return FractionMatch(spec, exact=True)
    best: FractionSpec | None = None
    best_distance: mpq | None = None
    for spec in PERCENT_FRACTIONS:
        distance = abs(q - spec.value)
        if best_distance is None or distance < best_distance:
            best = spec
            best_distance = distance
    if best is not None and best_distance is not None and best_distance < _CLOSE_WINDOW:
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
        return ValueSubtype.ZERO_INTEGER if value == 0 else ValueSubtype.OTHER

    if json_type is JsonType.FLOAT:
        q = _as_mpq(value)
        if q is None:
            return ValueSubtype.OTHER
        if q == 0:
            return ValueSubtype.ZERO_FLOAT
        if q.denominator == 1:
            return ValueSubtype.ROUND_FLOAT
        return ValueSubtype.OTHER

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

    if json_type in (JsonType.DATETIME, JsonType.DATETIMEZONE, JsonType.DATETIMEUTC):
        return _datetime_subtype(json_type, value)

    if json_type is JsonType.BYTES:
        return ValueSubtype.BYTES

    # Empty-string pseudo types are also caught by the TEXT_FAMILY branch.
    if json_type in EMPTY_FAMILY:
        return ValueSubtype.EMPTY_TEXT

    return ValueSubtype.OTHER


__all__ = [
    "FEATURED_FRACTIONS",
    "FractionMatch",
    "FractionSpec",
    "MUTED_SUBTYPES",
    "PERCENT_FRACTIONS",
    "ValueSubtype",
    "classify_subtype",
    "match_percent_fraction",
]

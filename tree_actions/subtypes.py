"""Derived subtype targets shared by ``Alt+T`` and the context submenu.

The catalog is data: each descriptor names an operation, a label and the
ordering/group used by the menu.  ``build_targets`` resolves a selection into
the applicable options and marks a target checked only when every selected row
matches it.  Mutation happens in the document controller, never here.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any, Iterable, Sequence

from gmpy2 import mpq
from pandas import Timestamp

from core.datetime_parsing.enums import DateTimeCategory
from core.datetime_parsing.nano_time import NanoTime
from core.datetime_parsing.regex import parse_datetime_text
from core.safe_mpq import safe_mpq_from_any
from tree.codecs.bytes_codec import decode_bytes, detect_binary_facets, encode_bytes
from tree.subtypes import MONTH_NAMES, PERCENT_FRACTIONS, FractionSpec, match_percent_fraction
from tree.types import SECRET_FAMILY, TEXT_FAMILY, BinaryContent, BinaryEncoding, JsonType


class TargetOperation(StrEnum):
    SET = "set"
    NULL = "null"
    CLEAR = "clear"
    NEGATE = "negate"
    INVERSE = "inverse"
    ROUND = "round"
    ROUND_NEGATIVE = "round_negative"
    FRACTION = "fraction"
    DATE_FIRST = "date_first"
    DATE_LAST = "date_last"
    DATE_LEAP = "date_leap"
    TIME_MIDNIGHT = "time_midnight"
    TIME_NOON = "time_noon"
    TIME_ZERO_SUBSECOND = "time_zero_subsecond"
    DT_MIDNIGHT = "dt_midnight"
    DT_UTC_TIMEZONE = "dt_utc_timezone"
    DT_MIDNIGHT_UTC = "dt_midnight_utc"
    BYTES_CONTENT = "bytes_content"
    BYTES_ENCODING = "bytes_encoding"
    BYTES_RAW = "bytes_raw"


@dataclass(frozen=True)
class SubtypeTarget:
    """One stable menu entry in the subtype catalog."""

    id: str
    label: str
    operation: TargetOperation
    group: str
    order: int
    value: Any = None
    fraction: FractionSpec | None = None
    content: BinaryContent | None = None
    encoding: BinaryEncoding | None = None
    checkable: bool = True
    bold: bool = False
    annotation: str | None = None
    month: int | None = None
    parent_id: str | None = None
    parent: str | None = None


@dataclass(frozen=True)
class SubmenuTarget:
    """A menu header whose leaves are separate catalog entries."""

    id: str
    label: str
    group: str
    order: int


@dataclass(frozen=True)
class TargetOption:
    """A catalog entry resolved for one selection."""

    target: SubtypeTarget
    checked: bool = False
    enabled: bool = True
    annotation: str | None = None

    @property
    def checkable(self) -> bool:
        return self.target.checkable

    @property
    def label(self) -> str:
        parts = [self.target.label]
        if self.target.annotation:
            parts.append(self.target.annotation)
        if self.annotation and self.annotation != self.target.annotation:
            parts.append(self.annotation)
        return "  ".join(parts)


CatalogEntry = SubtypeTarget | SubmenuTarget

_AFFIX_TYPES: frozenset[JsonType] = frozenset(
    {
        JsonType.INTEGER_CURRENCY,
        JsonType.FLOAT_CURRENCY,
        JsonType.INTEGER_UNITS,
        JsonType.FLOAT_UNITS,
    }
)
_CONTAINER_TYPES: frozenset[JsonType] = frozenset({JsonType.ARRAY, JsonType.OBJECT})
_DATETIME_TYPES: frozenset[JsonType] = frozenset({JsonType.DATETIME, JsonType.DATETIMEZONE, JsonType.DATETIMEUTC})

_DATETIME_CATEGORIES: dict[JsonType, DateTimeCategory] = {
    JsonType.DATETIME: DateTimeCategory.DateTime,
    JsonType.DATETIMEZONE: DateTimeCategory.DateTimeWithTZ,
    JsonType.DATETIMEUTC: DateTimeCategory.DateTimeUTC,
}

_TIME_MIDNIGHT = "00:00:00.000000000"
_TIME_NOON = "12:00:00.000000000"


def family_for(json_type: JsonType | None) -> str | None:
    """Return the shared target family for *json_type*, or ``None``.

    Booleans, nulls, raw numerics, affix numbers, colours and containers have
    no shared family.  Text includes secret text; datetime types share one
    family while date and time stay separate.
    """
    if json_type is JsonType.INTEGER:
        return "integer"
    if json_type is JsonType.FLOAT:
        return "float"
    if json_type is JsonType.PERCENT:
        return "percent"
    if json_type in TEXT_FAMILY or json_type in SECRET_FAMILY:
        return "text"
    if json_type is JsonType.DATE:
        return "date"
    if json_type is JsonType.TIME:
        return "time"
    if json_type in _DATETIME_TYPES:
        return "datetime"
    if json_type is JsonType.BYTES:
        return "bytes"
    return None


def _target(
    target_id: str,
    label: str,
    operation: TargetOperation,
    group: str,
    order: int,
    **kwargs,
) -> SubtypeTarget:
    return SubtypeTarget(target_id, label, operation, group, order, **kwargs)


_ZERO_INTEGER = _target("integer.zero", "Zero", TargetOperation.SET, "value", 10, value=0)
_NEGATE = _target(
    "number.negate",
    "Negate",
    TargetOperation.NEGATE,
    "action",
    40,
    checkable=False,
)
_ZERO_FLOAT = _target("float.zero", "Zero", TargetOperation.SET, "value", 10, value=mpq(0))
_ROUND = _target("float.round", "Round", TargetOperation.ROUND, "value", 20)
_ROUND_NEGATIVE = _target(
    "float.round_negative",
    "Round negative",
    TargetOperation.ROUND_NEGATIVE,
    "value",
    30,
    checkable=False,
)
_ZERO_PERCENT = _target("percent.zero", "Zero", TargetOperation.SET, "value", 10, value=mpq(0))
_INVERSE = _target(
    "percent.inverse",
    "Inverse",
    TargetOperation.INVERSE,
    "action",
    20,
    checkable=False,
)
_EMPTY_TEXT = _target("text.empty", "Empty", TargetOperation.SET, "value", 10, value="")
_FALSE = _target("boolean.false", "False", TargetOperation.SET, "value", 10, value=False)

_DATE_FIRST_HEADER = SubmenuTarget("date.first", "1st", "date", 10)
_DATE_FIRST_TARGETS: tuple[SubtypeTarget, ...] = tuple(
    _target(
        f"date.first.{month}",
        MONTH_NAMES[month - 1],
        TargetOperation.DATE_FIRST,
        "date.first",
        10 + month,
        month=month,
        parent_id=_DATE_FIRST_HEADER.id,
        parent=_DATE_FIRST_HEADER.label,
    )
    for month in range(1, 13)
)
_DATE_LAST_HEADER = SubmenuTarget("date.last", "Last day", "date", 30)
_DATE_LAST_TARGETS: tuple[SubtypeTarget, ...] = tuple(
    _target(
        f"date.last.{month}",
        MONTH_NAMES[month - 1],
        TargetOperation.DATE_LAST,
        "date.last",
        30 + month,
        month=month,
        parent_id=_DATE_LAST_HEADER.id,
        parent=_DATE_LAST_HEADER.label,
    )
    for month in range(1, 13)
)
_DATE_LEAP = _target("date.leap", "Leap day", TargetOperation.DATE_LEAP, "date", 50, checkable=False)

_TIME_MIDNIGHT_TARGET = _target("time.midnight", "Midnight", TargetOperation.TIME_MIDNIGHT, "time", 10)
_TIME_NOON_TARGET = _target("time.noon", "Noon", TargetOperation.TIME_NOON, "time", 20)
_TIME_ZERO_SUBSECOND_TARGET = _target(
    "time.zero_subsecond",
    "Zero sub-second",
    TargetOperation.TIME_ZERO_SUBSECOND,
    "time",
    30,
)

_DT_MIDNIGHT_TARGET = _target("datetime.midnight", "Midnight", TargetOperation.DT_MIDNIGHT, "datetime", 10)
_DT_UTC_TIMEZONE_TARGET = _target(
    "datetime.utc_timezone",
    "UTC timezone",
    TargetOperation.DT_UTC_TIMEZONE,
    "datetime",
    20,
)
_DT_MIDNIGHT_UTC_TARGET = _target(
    "datetime.midnight_utc",
    "Midnight UTC",
    TargetOperation.DT_MIDNIGHT_UTC,
    "datetime",
    30,
)

_CLEAR = _target("container.clear", "Clear", TargetOperation.CLEAR, "container", 10, checkable=False)
_NULL = _target("common.null", "Null", TargetOperation.NULL, "null", 1000)

_FRACTION_TARGETS: tuple[SubtypeTarget, ...] = tuple(
    _target(
        f"percent.fraction.{spec.numerator}_{spec.denominator}",
        spec.glyph,
        TargetOperation.FRACTION,
        "fractions",
        100 + index,
        value=spec.stored_value,
        fraction=spec,
        bold=spec.featured,
        annotation=spec.annotation,
    )
    for index, spec in enumerate(PERCENT_FRACTIONS)
)

_CONTENT_TARGETS: tuple[SubtypeTarget, ...] = (
    _target(
        "bytes.content.bytes",
        "bytes",
        TargetOperation.BYTES_CONTENT,
        "content",
        10,
        content=BinaryContent.BYTES,
    ),
    _target(
        "bytes.content.zlib",
        "zlib",
        TargetOperation.BYTES_CONTENT,
        "content",
        20,
        content=BinaryContent.ZLIB,
    ),
    _target(
        "bytes.content.gzip",
        "gzip",
        TargetOperation.BYTES_CONTENT,
        "content",
        30,
        content=BinaryContent.GZIP,
    ),
)
_ENCODING_TARGETS: tuple[SubtypeTarget, ...] = (
    _target(
        "bytes.encoding.base64",
        "base64",
        TargetOperation.BYTES_ENCODING,
        "encoding",
        40,
        encoding=BinaryEncoding.BASE64,
    ),
    _target(
        "bytes.encoding.urlsafe",
        "urlsafe",
        TargetOperation.BYTES_ENCODING,
        "encoding",
        50,
        encoding=BinaryEncoding.URLSAFE,
    ),
)
_RAW_REENCODE = _target(
    "bytes.raw_reencode",
    "Raw re-encode",
    TargetOperation.BYTES_RAW,
    "raw",
    60,
    checkable=False,
)


def _as_mpq(value: Any) -> mpq | None:
    return safe_mpq_from_any(value)


def _numeric_equal(value: Any, expected: Any) -> bool:
    if isinstance(expected, bool) or isinstance(value, bool):
        return value is expected
    if isinstance(expected, str):
        return value == expected
    left = _as_mpq(value)
    right = _as_mpq(expected)
    if left is None or right is None:
        return value == expected
    return left == right


def _item_type(item) -> JsonType | None:
    return item.json_type


def _item_child_count(item) -> int:
    try:
        return int(item.child_count())
    except Exception:
        return 0


def _is_container(item) -> bool:
    return _item_type(item) in _CONTAINER_TYPES


def _bytes_facets(item):
    value = item.value
    if not isinstance(value, str):
        return None
    return detect_binary_facets(value)


def _parse_date_value(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _parse_time_value(value: Any) -> NanoTime | None:
    if isinstance(value, NanoTime):
        return value
    if not isinstance(value, str):
        return None
    try:
        return NanoTime.fromisoformat(value)
    except ValueError:
        return None


def _parse_datetime_value(value: Any, json_type: JsonType) -> Timestamp | None:
    category = _DATETIME_CATEGORIES.get(json_type)
    if category is None or not isinstance(value, str):
        return None
    try:
        parsed = parse_datetime_text(value, category)
    except Exception:
        return None
    return parsed if isinstance(parsed, Timestamp) else None


def _datetime_is_midnight(value: Timestamp) -> bool:
    return (
        value.hour == 0 and value.minute == 0 and value.second == 0 and value.microsecond == 0 and value.nanosecond == 0
    )


def _format_datetime(value: Timestamp, json_type: JsonType) -> str:
    if json_type is JsonType.DATETIME:
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if json_type is JsonType.DATETIMEUTC:
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    offset = value.strftime("%z")
    if len(offset) == 5:
        offset = f"{offset[:3]}:{offset[3:]}"
    return value.strftime("%Y-%m-%dT%H:%M:%S") + offset


def _date_result(target: SubtypeTarget, value: Any) -> str | None:
    parsed = _parse_date_value(value)
    if parsed is None:
        return None
    operation = target.operation
    if operation is TargetOperation.DATE_FIRST:
        month = target.month or parsed.month
        return parsed.replace(month=month, day=1).isoformat()
    if operation is TargetOperation.DATE_LAST:
        month = target.month or parsed.month
        last = calendar.monthrange(parsed.year, month)[1]
        return parsed.replace(month=month, day=last).isoformat()
    if operation is TargetOperation.DATE_LEAP:
        if not calendar.isleap(parsed.year):
            return None
        return parsed.replace(month=2, day=29).isoformat()
    return None


def _time_result(operation: TargetOperation, value: Any) -> str | None:
    parsed = _parse_time_value(value)
    if parsed is None:
        return None
    if operation is TargetOperation.TIME_MIDNIGHT:
        return _TIME_MIDNIGHT
    if operation is TargetOperation.TIME_NOON:
        return _TIME_NOON
    if operation is TargetOperation.TIME_ZERO_SUBSECOND:
        return f"{parsed.hour:02d}:{parsed.minute:02d}:00.000000000"
    return None


def _datetime_result(operation: TargetOperation, item) -> str | None:
    json_type = _item_type(item)
    if json_type not in _DATETIME_TYPES:
        return None
    parsed = _parse_datetime_value(item.value, json_type)
    if parsed is None:
        return None
    if operation is TargetOperation.DT_MIDNIGHT:
        zeroed = parsed.replace(hour=0, minute=0, second=0, microsecond=0, nanosecond=0)
        return _format_datetime(zeroed, json_type)
    if operation is TargetOperation.DT_UTC_TIMEZONE:
        if json_type is JsonType.DATETIME:
            return None
        if json_type is JsonType.DATETIMEUTC:
            return _format_datetime(parsed.tz_convert("UTC"), JsonType.DATETIMEUTC)
        utc = parsed.tz_localize(None).tz_localize("UTC")
        return _format_datetime(utc, JsonType.DATETIMEZONE)
    if operation is TargetOperation.DT_MIDNIGHT_UTC:
        zeroed = parsed.replace(hour=0, minute=0, second=0, microsecond=0, nanosecond=0)
        utc = zeroed.tz_localize(None).tz_localize("UTC")
        target_type = JsonType.DATETIMEUTC if json_type is JsonType.DATETIMEUTC else JsonType.DATETIMEZONE
        return _format_datetime(utc, target_type)
    return None


def _bytes_result(target: SubtypeTarget, item) -> str | None:
    facets = _bytes_facets(item)
    if target.operation is TargetOperation.BYTES_RAW:
        value = item.value if isinstance(item.value, str) else str(item.value)
        return encode_bytes(value.encode("utf-8"), BinaryContent.BYTES, BinaryEncoding.BASE64)
    if facets is None:
        return None
    try:
        raw = decode_bytes(item.value, facets.content, facets.encoding)
    except Exception:
        return None
    if target.operation is TargetOperation.BYTES_CONTENT:
        content = target.content or facets.content
        return encode_bytes(raw, content, facets.encoding)
    if target.operation is TargetOperation.BYTES_ENCODING:
        encoding = target.encoding or facets.encoding
        return encode_bytes(raw, facets.content, encoding)
    return None


def new_value_for(target: SubtypeTarget, item) -> tuple[bool, Any]:
    """Return ``(ok, value)`` for a value-only target on *item*."""
    operation = target.operation
    if operation is TargetOperation.SET:
        return True, target.value
    if operation is TargetOperation.FRACTION:
        return True, target.value
    if operation is TargetOperation.NEGATE:
        q = _as_mpq(item.value)
        if q is None:
            return False, None
        if isinstance(item.value, int) and not isinstance(item.value, bool):
            return True, -item.value
        return True, -q
    if operation is TargetOperation.INVERSE:
        q = _as_mpq(item.value)
        if q is None:
            return False, None
        return True, mpq(1) - q
    if operation is TargetOperation.ROUND:
        q = _as_mpq(item.value)
        if q is None:
            return False, None
        return True, mpq(int(q))
    if operation is TargetOperation.ROUND_NEGATIVE:
        q = _as_mpq(item.value)
        if q is None:
            return False, None
        return True, mpq(-int(abs(q)))
    if operation in (TargetOperation.DATE_FIRST, TargetOperation.DATE_LAST, TargetOperation.DATE_LEAP):
        result = _date_result(target, item.value)
        return (result is not None), result
    if operation in (
        TargetOperation.TIME_MIDNIGHT,
        TargetOperation.TIME_NOON,
        TargetOperation.TIME_ZERO_SUBSECOND,
    ):
        result = _time_result(operation, item.value)
        return (result is not None), result
    if operation in (
        TargetOperation.DT_MIDNIGHT,
        TargetOperation.DT_UTC_TIMEZONE,
        TargetOperation.DT_MIDNIGHT_UTC,
    ):
        result = _datetime_result(operation, item)
        return (result is not None), result
    if operation in (
        TargetOperation.BYTES_CONTENT,
        TargetOperation.BYTES_ENCODING,
        TargetOperation.BYTES_RAW,
    ):
        result = _bytes_result(target, item)
        return (result is not None), result
    return False, None


def _matches(target: SubtypeTarget, item) -> bool:
    operation = target.operation
    json_type = _item_type(item)
    if operation is TargetOperation.NULL:
        return json_type is JsonType.NULL
    if operation is TargetOperation.CLEAR:
        return False
    if operation is TargetOperation.SET:
        return _numeric_equal(item.value, target.value)
    if operation is TargetOperation.FRACTION:
        match = match_percent_fraction(item.value)
        return match is not None and target.fraction is not None and match.spec == target.fraction
    if operation is TargetOperation.NEGATE or operation is TargetOperation.INVERSE:
        return False
    if operation is TargetOperation.ROUND:
        q = _as_mpq(item.value)
        return json_type is JsonType.FLOAT and q is not None and q.denominator == 1
    if operation is TargetOperation.ROUND_NEGATIVE:
        q = _as_mpq(item.value)
        return json_type is JsonType.FLOAT and q is not None and q < 0 and q.denominator == 1
    if operation in (TargetOperation.DATE_FIRST, TargetOperation.DATE_LAST, TargetOperation.DATE_LEAP):
        result = _date_result(target, item.value)
        return result is not None and item.value == result
    if operation is TargetOperation.TIME_MIDNIGHT:
        parsed = _parse_time_value(item.value)
        return (
            parsed is not None
            and parsed.hour == 0
            and parsed.minute == 0
            and parsed.second == 0
            and parsed.nanosecond == 0
        )
    if operation is TargetOperation.TIME_NOON:
        parsed = _parse_time_value(item.value)
        return (
            parsed is not None
            and parsed.hour == 12
            and parsed.minute == 0
            and parsed.second == 0
            and parsed.nanosecond == 0
        )
    if operation is TargetOperation.TIME_ZERO_SUBSECOND:
        parsed = _parse_time_value(item.value)
        return parsed is not None and parsed.second == 0 and parsed.nanosecond == 0
    if operation in (
        TargetOperation.DT_MIDNIGHT,
        TargetOperation.DT_UTC_TIMEZONE,
        TargetOperation.DT_MIDNIGHT_UTC,
    ):
        parsed = _parse_datetime_value(item.value, json_type)
        if parsed is None:
            return False
        midnight = _datetime_is_midnight(parsed)
        utc = parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0
        if operation is TargetOperation.DT_MIDNIGHT:
            return midnight
        if operation is TargetOperation.DT_UTC_TIMEZONE:
            return utc
        return midnight and utc
    if operation is TargetOperation.BYTES_CONTENT:
        facets = _bytes_facets(item)
        return facets is not None and facets.content is target.content
    if operation is TargetOperation.BYTES_ENCODING:
        facets = _bytes_facets(item)
        return facets is not None and facets.encoding is target.encoding
    if operation is TargetOperation.BYTES_RAW:
        return False
    return False


def _option(target: SubtypeTarget, items: Sequence, *, enabled: bool = True) -> TargetOption:
    checked = target.checkable and all(_matches(target, item) for item in items)
    annotation = None
    if target.operation is TargetOperation.FRACTION and checked:
        matches = [match_percent_fraction(item.value) for item in items]
        if any(match is not None and not match.exact for match in matches):
            annotation = f"percent ~{target.fraction.glyph}" if target.fraction is not None else None
    elif target.operation is TargetOperation.DATE_LAST and target.month == 2:
        years = [_parse_date_value(item.value) for item in items]
        if all(year is not None and calendar.isleap(year.year) for year in years):
            annotation = "leap day"
    return TargetOption(target, checked=checked, enabled=enabled, annotation=annotation)


def _numeric_targets(family: str, items: Sequence) -> list[SubtypeTarget]:
    if family == "integer":
        targets = [_ZERO_INTEGER]
        if any(_as_mpq(item.value) != 0 for item in items):
            targets.append(_NEGATE)
        return targets
    if family == "float":
        targets = [_ZERO_FLOAT, _ROUND, _ROUND_NEGATIVE]
        if any(_as_mpq(item.value) != 0 for item in items):
            targets.append(_NEGATE)
        return targets
    targets = [_ZERO_PERCENT]
    values = [_as_mpq(item.value) for item in items]
    if all(value is not None and 0 <= value <= 1 for value in values):
        targets.append(_INVERSE)
    targets.extend(_FRACTION_TARGETS)
    return targets


def _datetime_targets(items: Sequence) -> list[SubtypeTarget]:
    types = {_item_type(item) for item in items}
    if types == {JsonType.DATETIME}:
        return [_DT_MIDNIGHT_TARGET]
    if types == {JsonType.DATETIMEUTC}:
        return [_DT_MIDNIGHT_UTC_TARGET]
    if types and JsonType.DATETIME not in types:
        return [_DT_MIDNIGHT_TARGET, _DT_UTC_TIMEZONE_TARGET, _DT_MIDNIGHT_UTC_TARGET]
    # A mixed selection that includes a naive datetime can only share Midnight.
    return [_DT_MIDNIGHT_TARGET]


def _bytes_targets(items: Sequence) -> list[SubtypeTarget]:
    facets = [_bytes_facets(item) for item in items]
    if any(item is None for item in facets):
        return [_RAW_REENCODE]
    return [*_CONTENT_TARGETS, *_ENCODING_TARGETS]


def _family_targets(family: str, items: Sequence) -> list[CatalogEntry]:
    if family in ("integer", "float", "percent"):
        return _numeric_targets(family, items)
    if family == "text":
        return [_EMPTY_TEXT]
    if family == "date":
        targets: list[CatalogEntry] = [
            _DATE_FIRST_HEADER,
            *_DATE_FIRST_TARGETS,
            _DATE_LAST_HEADER,
            *_DATE_LAST_TARGETS,
        ]
        years = [_parse_date_value(item.value) for item in items]
        if all(year is not None and calendar.isleap(year.year) for year in years):
            targets.append(_DATE_LEAP)
        return targets
    if family == "time":
        return [_TIME_MIDNIGHT_TARGET, _TIME_NOON_TARGET, _TIME_ZERO_SUBSECOND_TARGET]
    if family == "datetime":
        return _datetime_targets(items)
    if family == "bytes":
        return _bytes_targets(items)
    return []


def _is_leaf_like(json_type: JsonType | None) -> bool:
    return json_type not in _CONTAINER_TYPES


def _options(
    targets: Iterable[CatalogEntry], items: Sequence, *, enabled=None
) -> tuple[TargetOption | SubmenuTarget, ...]:
    options: list[TargetOption | SubmenuTarget] = []
    for target in targets:
        if isinstance(target, SubmenuTarget):
            options.append(target)
            continue
        target_enabled = True if enabled is None else enabled(target)
        options.append(_option(target, items, enabled=target_enabled))
    return tuple(options)


def build_targets(items: Iterable) -> tuple[TargetOption | SubmenuTarget, ...]:
    """Return the applicable options for a homogeneous selection."""
    selection = tuple(items)
    if not selection:
        return ()

    types = [_item_type(item) for item in selection]
    if any(json_type in _AFFIX_TYPES for json_type in types):
        # Affix numbers do not participate in the subtype catalog.
        return ()

    containers = [item for item in selection if _is_container(item)]
    if containers:
        if len(selection) == 1:
            container = containers[0]
            return _options(
                [_CLEAR, _NULL],
                selection,
                enabled=lambda target: (_item_child_count(container) > 0 if target is _CLEAR else True),
            )
        if len(containers) == len(selection):
            empty = all(_item_child_count(item) == 0 for item in containers)
            return _options([_CLEAR], selection, enabled=lambda _target: not empty)
        # A container may be nulled only when selected alone.
        return ()

    families = [family_for(json_type) for json_type in types]
    if len(selection) == 1:
        item = selection[0]
        json_type = types[0]
        if json_type is JsonType.BOOLEAN:
            return _options([_FALSE, _NULL], selection)
        family = families[0]
        if family is None:
            return _options([_NULL], selection)
        return _options([*_family_targets(family, selection), _NULL], selection)

    family = families[0]
    if family is not None and all(candidate == family for candidate in families):
        return _options([*_family_targets(family, selection), _NULL], selection)

    # Across leaf families, Null is the only shared target.
    if all(_is_leaf_like(json_type) for json_type in types):
        return _options([_NULL], selection)
    return ()


__all__ = [
    "SubmenuTarget",
    "SubtypeTarget",
    "TargetOperation",
    "TargetOption",
    "build_targets",
    "family_for",
    "new_value_for",
]

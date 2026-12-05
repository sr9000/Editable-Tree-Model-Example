"""Type-column labels for derived value subtypes."""

from __future__ import annotations

import pytest
from gmpy2 import mpq
from PySide6.QtCore import QModelIndex, Qt

from tree.codecs.bytes_codec import encode_bytes
from tree.model import JsonTreeModel
from tree.subtypes import ValueSubtype, classify_subtype, type_label
from tree.types import BinaryContent, BinaryEncoding, JsonType

_BYTES_RAW = bytes([0xFB, 0xFF]) * 60


def _type_text(model: JsonTreeModel, row: int = 0) -> str:
    return model.data(model.index(row, 1, QModelIndex()), Qt.ItemDataRole.DisplayRole)


@pytest.mark.parametrize(
    "subtype,json_type,value,expected",
    [
        (ValueSubtype.EMPTY_TEXT, JsonType.EMPTY_STRING, "", "empty string"),
        (ValueSubtype.EMPTY_TEXT, JsonType.MULTILINE, "", "empty multiline"),
        (ValueSubtype.EMPTY_ARRAY, JsonType.ARRAY, [], "empty array"),
        (ValueSubtype.EMPTY_OBJECT, JsonType.OBJECT, {}, "empty object"),
        (ValueSubtype.ZERO_INTEGER, JsonType.INTEGER, 0, "zero integer"),
        (ValueSubtype.ZERO_FLOAT, JsonType.FLOAT, mpq(0), "zero float"),
        (ValueSubtype.ZERO_PERCENT, JsonType.PERCENT, mpq(0), "zero percent"),
        (ValueSubtype.FALSE, JsonType.BOOLEAN, False, "false boolean"),
        (ValueSubtype.NEGATIVE_INTEGER, JsonType.INTEGER, -4, "negative integer"),
        (ValueSubtype.NEGATIVE_FLOAT, JsonType.FLOAT, mpq("-7/2"), "negative float"),
        (ValueSubtype.NEGATIVE_ROUND, JsonType.FLOAT, mpq(-42), "negative round"),
        (ValueSubtype.ROUND_FLOAT, JsonType.FLOAT, mpq(42), "round float"),
        (ValueSubtype.TIME_MIDNIGHT, JsonType.TIME, "00:00", "midnight time"),
        (ValueSubtype.TIME_NOON, JsonType.TIME, "12:00", "noontime"),
        (ValueSubtype.PERCENT_EXACT, JsonType.PERCENT, mpq(1, 2), "percent \u00bd"),
        (ValueSubtype.PERCENT_CLOSE, JsonType.PERCENT, mpq("33/100"), "percent ~\u2153"),
        (ValueSubtype.PERCENT, JsonType.PERCENT, mpq("42/100"), None),
        (ValueSubtype.DATE_FIRST, JsonType.DATE, "2024-06-01", "1st June date"),
        (ValueSubtype.DATE_LAST, JsonType.DATE, "2024-06-30", "June last date"),
        (ValueSubtype.DATE_LEAP_DAY, JsonType.DATE, "2024-02-29", "leap day date"),
        (ValueSubtype.DATE_LAST, JsonType.DATE, "2023-02-28", "February last date"),
        (ValueSubtype.DATE_FIRST, JsonType.DATE, "2024-01-01", "1st January date"),
        (ValueSubtype.DATE_LAST, JsonType.DATE, "2024-12-31", "December last date"),
        (ValueSubtype.OTHER, JsonType.DATE, "2024-06-18", None),
        (ValueSubtype.DT_NAIVE_MIDNIGHT, JsonType.DATETIME, "2024-06-01 00:00:00", "midnight date"),
        (ValueSubtype.DT_TIMEZONE, JsonType.DATETIMEZONE, "2024-06-01T12:34:56+05:30", "dt+timezone"),
        (ValueSubtype.DT_UTC_TIMEZONE, JsonType.DATETIMEZONE, "x", "dt+utc_timezone"),
        (ValueSubtype.DT_UTC_TIMEZONE, JsonType.DATETIMEUTC, "x", "datetime utc"),
        (ValueSubtype.DT_MIDNIGHT_TZ, JsonType.DATETIMEZONE, "x", "dt+midnight_tz"),
        (ValueSubtype.DT_UTC_MIDNIGHT, JsonType.DATETIMEZONE, "x", "dt+utc_midnight"),
        (ValueSubtype.DT_UTC_MIDNIGHT, JsonType.DATETIMEUTC, "x", "midnight utc"),
        (ValueSubtype.DT_PLAIN, JsonType.DATETIME, "2024-06-01 12:00:00", None),
        (ValueSubtype.OTHER, JsonType.STRING, "text", None),
        (ValueSubtype.NULL, JsonType.NULL, None, None),
    ],
)
def test_type_label_map(subtype, json_type, value, expected):
    assert type_label(subtype, json_type, value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        ("2024-06-01", ValueSubtype.DATE_FIRST),
        ("2024-06-30", ValueSubtype.DATE_LAST),
        ("2024-02-29", ValueSubtype.DATE_LEAP_DAY),
        ("2023-02-28", ValueSubtype.DATE_LAST),
        ("2024-06-18", ValueSubtype.OTHER),
        ("2024-01-01", ValueSubtype.DATE_FIRST),
        ("2024-12-31", ValueSubtype.DATE_LAST),
        ("2024-06-31", ValueSubtype.OTHER),
        ("not-a-date", ValueSubtype.OTHER),
    ],
)
def test_date_classification(value, expected):
    assert classify_subtype(JsonType.DATE, value) is expected


def test_leap_day_classification_beats_last_day_and_is_not_muted():
    assert classify_subtype(JsonType.DATE, "2024-02-29") is ValueSubtype.DATE_LEAP_DAY
    assert classify_subtype(JsonType.STRING, "2024-06-01") is ValueSubtype.OTHER


@pytest.mark.parametrize(
    "content,encoding,expected",
    [
        (BinaryContent.BYTES, BinaryEncoding.BASE64, "bytes"),
        (BinaryContent.ZLIB, BinaryEncoding.BASE64, "zlib"),
        (BinaryContent.GZIP, BinaryEncoding.BASE64, "gzip"),
        (BinaryContent.BYTES, BinaryEncoding.URLSAFE, "bytes (url)"),
        (BinaryContent.ZLIB, BinaryEncoding.URLSAFE, "zlib (url)"),
        (BinaryContent.GZIP, BinaryEncoding.URLSAFE, "gzip (url)"),
    ],
)
def test_bytes_type_labels_follow_both_facets(content, encoding, expected):
    value = encode_bytes(_BYTES_RAW, content, encoding)
    assert type_label(ValueSubtype.BYTES, JsonType.BYTES, value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (-4, "negative integer"),
        (mpq("-7/2"), "negative float"),
        (mpq(-42), "negative round"),
        (mpq(42), "round float"),
        (0, "zero integer"),
        (mpq(0), "zero percent"),
        (False, "false boolean"),
        (mpq(1, 2), "percent \u00bd"),
        (mpq(2, 5), "percent \u2156"),
        (mpq("33/100"), "percent ~\u2153"),
        (mpq("42/100"), "percent"),
        ("00:00", "midnight time"),
        ("12:00", "noontime"),
        ("2024-06-01 00:00:00", "midnight date"),
        ("2024-06-01", "1st June date"),
        ("2024-06-30", "June last date"),
        ("2024-02-29", "leap day date"),
        ("2023-02-28", "February last date"),
        ("2024-06-18", "date"),
        ("2024-01-01", "1st January date"),
        ("2024-12-31", "December last date"),
        ("2024-06-01T12:34:56+05:30", "dt+timezone"),
        ("2024-06-01T12:34:56+00:00", "dt+utc_timezone"),
        ("2024-06-01T12:34:56Z", "datetime utc"),
        ("2024-06-01T00:00:00+05:30", "dt+midnight_tz"),
        ("2024-06-01T00:00:00+00:00", "dt+utc_midnight"),
        ("2024-06-01T00:00:00Z", "midnight utc"),
    ],
)
def test_type_cell_uses_the_subtype_label(qtbot, value, expected):
    model = JsonTreeModel({"v": value})
    assert _type_text(model) == expected


def test_empty_container_and_empty_text_labels(qtbot):
    model = JsonTreeModel({"arr": [], "obj": {}})
    assert _type_text(model, 0) == "empty array"
    assert _type_text(model, 1) == "empty object"

    model = JsonTreeModel({"s": ""})
    assert _type_text(model) == "empty string"
    type_index = model.index(0, 1, QModelIndex())
    assert model.setData(type_index, JsonType.MULTILINE, Qt.ItemDataRole.EditRole)
    assert _type_text(model) == "empty multiline"


def test_zero_float_type_label_from_the_model(qtbot):
    model = JsonTreeModel({"v": mpq(3)})
    type_index = model.index(0, 1, QModelIndex())
    assert _type_text(model) == "round float"
    assert model.setData(type_index, JsonType.FLOAT, Qt.ItemDataRole.EditRole)
    value_index = model.index(0, 2, QModelIndex())
    assert model.setData(value_index, mpq(0), Qt.ItemDataRole.EditRole)
    assert _type_text(model) == "zero float"


@pytest.mark.parametrize(
    "content,encoding,expected",
    [
        (BinaryContent.BYTES, BinaryEncoding.BASE64, "bytes"),
        (BinaryContent.ZLIB, BinaryEncoding.BASE64, "zlib"),
        (BinaryContent.GZIP, BinaryEncoding.BASE64, "gzip"),
        (BinaryContent.BYTES, BinaryEncoding.URLSAFE, "bytes (url)"),
        (BinaryContent.ZLIB, BinaryEncoding.URLSAFE, "zlib (url)"),
        (BinaryContent.GZIP, BinaryEncoding.URLSAFE, "gzip (url)"),
    ],
)
def test_bytes_type_cell_labels(qtbot, content, encoding, expected):
    value = encode_bytes(_BYTES_RAW, content, encoding)
    model = JsonTreeModel({"v": value})
    type_index = model.index(0, 1, QModelIndex())
    assert model.setData(type_index, JsonType.BYTES, Qt.ItemDataRole.EditRole)
    assert _type_text(model) == expected


def test_type_editing_still_uses_the_stored_json_type(qtbot):
    model = JsonTreeModel({"v": mpq(42)})
    type_index = model.index(0, 1, QModelIndex())

    assert _type_text(model) == "round float"
    assert model.data(type_index, Qt.ItemDataRole.EditRole) is JsonType.FLOAT
    assert model.setData(type_index, JsonType.INTEGER, Qt.ItemDataRole.EditRole)
    assert model.data(type_index, Qt.ItemDataRole.EditRole) is JsonType.INTEGER
    assert _type_text(model) == "integer"


def test_date_type_cell_label_keeps_the_stored_date_type(qtbot):
    model = JsonTreeModel({"v": "2024-06-01"})
    type_index = model.index(0, 1, QModelIndex())

    assert _type_text(model) == "1st June date"
    assert model.data(type_index, Qt.ItemDataRole.EditRole) is JsonType.DATE
    assert model.get_item(model.index(0, 0, QModelIndex())).json_type is JsonType.DATE


def test_subtype_label_is_never_serialized(qtbot):
    model = JsonTreeModel({"v": mpq(42)})
    item = model.get_item(model.index(0, 0, QModelIndex()))
    assert item.to_json() == mpq(42)

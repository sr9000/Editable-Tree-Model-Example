"""Table-driven tests for the pure value subtype classifier."""

from __future__ import annotations

import gzip
import zlib

import pytest
from gmpy2 import mpq

from core.raw_numeric import RawNumericValue
from tree.codecs.bytes_codec import encode_bytes
from tree.formatting.value_view import format_value
from tree.subtypes import (
    FEATURED_FRACTIONS,
    MUTED_SUBTYPES,
    PERCENT_FRACTIONS,
    ValueSubtype,
    classify_subtype,
    match_percent_fraction,
)
from tree.types import BinaryContent, BinaryEncoding, JsonType
from units.number_affix import AffixKind, NumberAffix


@pytest.mark.parametrize(
    "json_type,value,child_count,expected",
    [
        (JsonType.NULL, None, 0, ValueSubtype.NULL),
        (JsonType.STRING, "", 0, ValueSubtype.EMPTY_TEXT),
        (JsonType.MULTILINE, "", 0, ValueSubtype.EMPTY_TEXT),
        (JsonType.ARRAY, [], 0, ValueSubtype.EMPTY_ARRAY),
        (JsonType.OBJECT, {}, 0, ValueSubtype.EMPTY_OBJECT),
        (JsonType.ARRAY, [1], 1, ValueSubtype.OTHER),
        (JsonType.OBJECT, {"a": 1}, 1, ValueSubtype.OTHER),
        (JsonType.INTEGER, 0, 0, ValueSubtype.ZERO_INTEGER),
        (JsonType.INTEGER, 4, 0, ValueSubtype.OTHER),
        (JsonType.INTEGER, -4, 0, ValueSubtype.NEGATIVE_INTEGER),
        (JsonType.FLOAT, mpq(0), 0, ValueSubtype.ZERO_FLOAT),
        (JsonType.FLOAT, mpq(-0), 0, ValueSubtype.ZERO_FLOAT),
        (JsonType.FLOAT, mpq(42), 0, ValueSubtype.ROUND_FLOAT),
        (JsonType.FLOAT, mpq(-42), 0, ValueSubtype.NEGATIVE_ROUND),
        (JsonType.FLOAT, mpq("-7/2"), 0, ValueSubtype.NEGATIVE_FLOAT),
        (JsonType.FLOAT, mpq("7/2"), 0, ValueSubtype.OTHER),
        (JsonType.BOOLEAN, False, 0, ValueSubtype.FALSE),
        (JsonType.BOOLEAN, True, 0, ValueSubtype.OTHER),
        (JsonType.PERCENT, mpq(0), 0, ValueSubtype.ZERO_PERCENT),
        (JsonType.PERCENT, mpq(1, 2), 0, ValueSubtype.PERCENT_EXACT),
        (JsonType.PERCENT, mpq("33/100"), 0, ValueSubtype.PERCENT_CLOSE),
        (JsonType.PERCENT, mpq("42/100"), 0, ValueSubtype.PERCENT),
        (JsonType.PERCENT, mpq("-1/2"), 0, ValueSubtype.PERCENT),
        (JsonType.TIME, "00:00", 0, ValueSubtype.TIME_MIDNIGHT),
        (JsonType.TIME, "00:00:00.000000000", 0, ValueSubtype.TIME_MIDNIGHT),
        (JsonType.TIME, "12:00", 0, ValueSubtype.TIME_NOON),
        (JsonType.TIME, "12:00:00.000000000", 0, ValueSubtype.TIME_NOON),
        (JsonType.TIME, "00:00:00.5", 0, ValueSubtype.OTHER),
        (JsonType.TIME, "12:00:00.5", 0, ValueSubtype.OTHER),
        (JsonType.TIME, "14:37:12", 0, ValueSubtype.OTHER),
    ],
)
def test_classifier_families(json_type, value, child_count, expected):
    assert classify_subtype(json_type, value, child_count) is expected


@pytest.mark.parametrize(
    "json_type,value",
    [
        (JsonType.STRING, "   "),
        (JsonType.INTEGER_CURRENCY, NumberAffix(AffixKind.CURRENCY, "$", False, 0)),
        (JsonType.FLOAT_UNITS, NumberAffix(AffixKind.UNITS, "kg", True, mpq(0))),
        (JsonType.RAW_FLOAT, RawNumericValue("31e-327018450730")),
    ],
)
def test_excluded_values_are_not_muted(json_type, value):
    assert classify_subtype(json_type, value, 0) not in MUTED_SUBTYPES


@pytest.mark.parametrize(
    "text,expected",
    [
        ("2024-06-01T12:34:56+00:00", ValueSubtype.DT_UTC_TIMEZONE),
        ("2024-06-01T12:34:56+05:30", ValueSubtype.DT_TIMEZONE),
        ("2024-06-01T00:00:00+05:30", ValueSubtype.DT_MIDNIGHT_TZ),
        ("2024-06-01T00:00:00+00:00", ValueSubtype.DT_UTC_MIDNIGHT),
        ("2024-06-01T00:00:00.5+00:00", ValueSubtype.DT_UTC_TIMEZONE),
        ("2024-06-01 00:00:00", ValueSubtype.DT_NAIVE_MIDNIGHT),
        ("2024-06-01 12:34:56", ValueSubtype.DT_PLAIN),
    ],
)
def test_datetime_partition(text, expected):
    json_type = JsonType.DATETIME
    if text.endswith("Z"):
        json_type = JsonType.DATETIMEUTC
    elif "+" in text[19:]:
        json_type = JsonType.DATETIMEZONE
    assert classify_subtype(json_type, text, 0) is expected


def test_utc_z_suffix_is_utc_timezone():
    assert classify_subtype(JsonType.DATETIMEUTC, "2024-06-01T12:34:56Z", 0) is ValueSubtype.DT_UTC_TIMEZONE
    assert classify_subtype(JsonType.DATETIMEUTC, "2024-06-01T00:00:00Z", 0) is ValueSubtype.DT_UTC_MIDNIGHT


def test_percent_fraction_catalog_is_ascending_and_complete():
    assert len(PERCENT_FRACTIONS) == 18
    values = [spec.value for spec in PERCENT_FRACTIONS]
    assert values == sorted(values)
    assert len(FEATURED_FRACTIONS) == 9
    assert (1, 2) not in FEATURED_FRACTIONS
    assert (4, 5) in FEATURED_FRACTIONS


def test_percent_fraction_annotations():
    by_key = {(spec.numerator, spec.denominator): spec for spec in PERCENT_FRACTIONS}
    assert by_key[(1, 2)].annotation == "half"
    assert by_key[(1, 4)].annotation == "quarter"
    assert by_key[(1, 8)].annotation == "eighth"


def test_exact_and_close_fraction_match():
    exact = match_percent_fraction(mpq(1, 2))
    assert exact is not None and exact.exact is True and exact.spec.glyph == "1/2"

    exact_two_fifths = match_percent_fraction(mpq(2, 5))
    assert exact_two_fifths is not None and exact_two_fifths.exact is True
    assert exact_two_fifths.spec.type_glyph == "\u2156"

    # Repeating fractions only ever match as close interpretations.
    repeating = match_percent_fraction(mpq(1, 3))
    assert repeating is not None and repeating.exact is False
    assert repeating.spec.type_glyph == "\u2153"

    close = match_percent_fraction(mpq("33/100"))
    assert close is not None and close.exact is False
    assert close.spec.glyph == "1/3"
    assert close.annotation == "percent ~1/3"

    long_close = match_percent_fraction(mpq("3333/10000"))
    assert long_close is not None and long_close.exact is False

    # The 1/100th window is inclusive.
    boundary = match_percent_fraction(mpq("51/100"))
    assert boundary is not None and boundary.exact is False
    assert boundary.spec.glyph == "1/2"

    assert match_percent_fraction(mpq("52/100")) is None
    assert match_percent_fraction(mpq("42/100")) is None


def test_every_catalog_fraction_has_a_unicode_type_glyph():
    glyphs = {(spec.numerator, spec.denominator): spec.type_glyph for spec in PERCENT_FRACTIONS}
    assert len(set(glyphs.values())) == len(PERCENT_FRACTIONS)
    assert glyphs[(1, 2)] == "\u00bd"
    assert glyphs[(2, 5)] == "\u2156"
    assert glyphs[(7, 8)] == "\u215e"


def test_rounding_assignment_values():
    by_key = {(spec.numerator, spec.denominator): spec for spec in PERCENT_FRACTIONS}
    assert by_key[(1, 3)].stored_value == mpq("3333/10000")
    assert by_key[(1, 6)].stored_value == mpq("1667/10000")
    assert by_key[(1, 7)].stored_value == mpq("1429/10000")
    assert by_key[(1, 9)].stored_value == mpq("1111/10000")
    assert by_key[(1, 2)].stored_value == mpq(1, 2)


def test_bytes_classifier():
    raw = b"hello world" * 20
    for content in BinaryContent:
        value = encode_bytes(raw, content, BinaryEncoding.BASE64)
        assert classify_subtype(JsonType.BYTES, value, 0) is ValueSubtype.BYTES


def test_empty_containers_render_as_literals_and_mute():
    array = format_value([], JsonType.ARRAY)
    assert array.text == "[]"
    assert array.whole_muted

    obj = format_value({}, JsonType.OBJECT)
    assert obj.text == "{}"
    assert obj.whole_muted


@pytest.mark.parametrize(
    "value,json_type,span_text",
    [
        (mpq(42), JsonType.FLOAT, ".0"),
        (mpq(-42), JsonType.FLOAT, ".0"),
        (mpq(10**6), JsonType.FLOAT, ".0"),
        (mpq(-(10**6)), JsonType.FLOAT, ".0"),
    ],
)
def test_round_float_mutes_only_trailing_zero(value, json_type, span_text):
    formatted = format_value(value, json_type)
    assert len(formatted.spans) == 1
    span = formatted.spans[0]
    assert formatted.text[span.start : span.end] == span_text
    assert span_text in formatted.text


def test_non_round_float_has_no_spans():
    formatted = format_value(mpq(7, 2), JsonType.FLOAT)
    assert formatted.text == "3.5"
    assert formatted.spans == ()

    negative = format_value(mpq("-7/2"), JsonType.FLOAT)
    assert negative.text == "-3.5"
    assert negative.spans == ()


def test_negative_round_mutes_only_trailing_zero():
    formatted = format_value(mpq(-42), JsonType.FLOAT)
    assert formatted.text == "-42.0"
    assert len(formatted.spans) == 1
    span = formatted.spans[0]
    assert formatted.text[span.start : span.end] == ".0"


def test_zero_float_is_whole_muted():
    formatted = format_value(mpq(0), JsonType.FLOAT)
    assert formatted.whole_muted


@pytest.mark.parametrize(
    "text,whole_muted",
    [
        ("00:00", True),
        ("00:00:00.000000000", True),
        ("12:00", False),
        ("12:00:00.000000000", False),
        ("00:00:00.5", False),
        ("12:00:00.5", False),
        ("14:37:12", False),
    ],
)
def test_time_spans(text, whole_muted):
    formatted = format_value(text, JsonType.TIME)
    assert formatted.whole_muted is whole_muted
    if not whole_muted:
        assert formatted.spans == ()


@pytest.mark.parametrize(
    "text,json_type,expected_span",
    [
        # A meaningful non-zero offset carries information and stays unmuted.
        ("2024-06-01T12:34:56+05:30", JsonType.DATETIMEZONE, None),
        ("2024-06-01T12:34:56+00:00", JsonType.DATETIMEZONE, "+00:00"),
        ("2024-06-01T00:00:00+05:30", JsonType.DATETIMEZONE, "T00:00:00"),
        ("2024-06-01T00:00:00+00:00", JsonType.DATETIMEZONE, "T00:00:00+00:00"),
        ("2024-06-01 00:00:00", JsonType.DATETIME, " 00:00:00"),
        # Fractional seconds mean the time is not midnight; only the offset mutes.
        ("2024-06-01T00:00:00.5+00:00", JsonType.DATETIMEZONE, "+00:00"),
    ],
)
def test_datetime_spans(text, json_type, expected_span):
    formatted = format_value(text, json_type)
    if expected_span is None:
        assert formatted.spans == ()
        return
    assert len(formatted.spans) == 1
    span = formatted.spans[0]
    assert formatted.text[span.start : span.end] == expected_span


def test_naive_datetime_with_fractional_seconds_has_no_spans():
    formatted = format_value("2024-06-01 00:00:00.5", JsonType.DATETIME)
    assert formatted.spans == ()


def test_non_midnight_utc_is_not_muted():
    formatted = format_value("2024-06-01T12:34:56Z", JsonType.DATETIMEUTC)
    assert formatted.spans == ()


@pytest.mark.parametrize(
    "value,json_type,expected_text",
    [
        (mpq(1, 2), JsonType.PERCENT, "50%"),
        (mpq(1, 3), JsonType.PERCENT, "33.33%"),
        (mpq(0), JsonType.PERCENT, "0%"),
        ("2024-06-01", JsonType.DATE, "2024-06-01"),
        ("12:34:56", JsonType.TIME, "12:34:56"),
        ("2024-06-01 12:34:56", JsonType.DATETIME, "2024-06-01 12:34:56"),
        ("2024-06-01T12:34:56+05:30", JsonType.DATETIMEZONE, "2024-06-01T12:34:56+05:30"),
        ("2024-06-01T12:34:56Z", JsonType.DATETIMEUTC, "2024-06-01T12:34:56Z"),
    ],
)
def test_date_and_percent_text_format_is_unchanged(value, json_type, expected_text):
    assert format_value(value, json_type).text == expected_text


@pytest.mark.parametrize(
    "value,expected",
    [
        (mpq(1, 2), "50%"),
        (mpq("3333/10000"), "33.33%"),
        (mpq("1.23456789"), "123.46%"),
        (mpq("505/1000"), "50.5%"),
        (mpq("0.01"), "1%"),
        (mpq("0.000123456789"), "0.0123456789%"),
        (mpq("0.000000123"), "0.0000123%"),
        (mpq(0), "0%"),
        (mpq("-0.005"), "-0.5%"),
        (mpq("-1.23456789"), "-123.46%"),
    ],
)
def test_percent_preview_precision(value, expected):
    assert format_value(value, JsonType.PERCENT).text == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (mpq("123456789.123456789"), "123456789.123456789"),
        (mpq("1/8"), "0.125"),
        (mpq(10**6), "1.0E+6"),
        (mpq("0.000000123"), "1.23E-7"),
    ],
)
def test_float_preview_keeps_every_stored_digit(value, expected):
    assert format_value(value, JsonType.FLOAT).text == expected


def test_empty_text_renders_as_a_quoted_empty_string():
    for json_type in (JsonType.STRING, JsonType.MULTILINE, JsonType.EMPTY_STRING, JsonType.EMPTY_MULTILINE):
        formatted = format_value("", json_type)
        assert formatted.text == '""'
        assert formatted.whole_muted

    whitespace = format_value("   ", JsonType.WS_STRING)
    assert whitespace.text != '""'
    assert not whitespace.whole_muted

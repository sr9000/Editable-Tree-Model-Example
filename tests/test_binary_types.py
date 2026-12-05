"""Tests for the single binary type and its derived facets."""

from tree.types import (
    BINARY_FAMILY,
    USER_SELECTABLE_TYPES,
    BinaryContent,
    BinaryEncoding,
    BinaryFacets,
    JsonType,
    is_binary,
)


def test_bytes_is_the_only_binary_member():
    assert BINARY_FAMILY == frozenset({JsonType.BYTES})
    assert is_binary(JsonType.BYTES)
    for member in (JsonType.STRING, JsonType.INTEGER, JsonType.OBJECT, JsonType.ARRAY):
        assert not is_binary(member)


def test_legacy_binary_members_are_gone():
    for name in ("ZLIB", "GZIP", "BYTES_URL", "ZLIB_URL", "GZIP_URL"):
        assert name not in JsonType.__members__


def test_bytes_is_user_selectable_once():
    assert USER_SELECTABLE_TYPES.count(JsonType.BYTES) == 1


def test_facet_values_are_stable():
    assert BinaryContent.BYTES.value == "bytes"
    assert BinaryContent.ZLIB.value == "zlib"
    assert BinaryContent.GZIP.value == "gzip"
    assert BinaryEncoding.BASE64.value == "base64"
    assert BinaryEncoding.URLSAFE.value == "urlsafe"


def test_facets_are_hashable_and_comparable():
    a = BinaryFacets(BinaryContent.ZLIB, BinaryEncoding.URLSAFE)
    b = BinaryFacets(BinaryContent.ZLIB, BinaryEncoding.URLSAFE)
    assert a == b
    assert hash(a) == hash(b)

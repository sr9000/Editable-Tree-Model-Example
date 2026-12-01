"""Tests for the binary type model in tree/types.py."""

import pytest

from tree.types import (
    BINARY_FAMILY,
    USER_SELECTABLE_TYPES,
    JsonType,
    is_binary,
    is_compressed,
    is_urlsafe,
    standard_equivalent,
    urlsafe_equivalent,
)


def test_urlsafe_members_have_stable_labels():
    assert JsonType.BYTES_URL.value == "bytes (url)"
    assert JsonType.ZLIB_URL.value == "zlib (url)"
    assert JsonType.GZIP_URL.value == "gzip (url)"


def test_urlsafe_members_are_user_selectable():
    for member in (JsonType.BYTES_URL, JsonType.ZLIB_URL, JsonType.GZIP_URL):
        assert member in USER_SELECTABLE_TYPES


def test_binary_family_contains_all_six_types():
    assert BINARY_FAMILY == frozenset(
        {
            JsonType.BYTES,
            JsonType.ZLIB,
            JsonType.GZIP,
            JsonType.BYTES_URL,
            JsonType.ZLIB_URL,
            JsonType.GZIP_URL,
        }
    )
    for member in BINARY_FAMILY:
        assert is_binary(member)


def test_non_binary_types_are_not_binary():
    for member in (JsonType.STRING, JsonType.INTEGER, JsonType.OBJECT, JsonType.ARRAY):
        assert not is_binary(member)


@pytest.mark.parametrize("member", sorted(BINARY_FAMILY))
def test_every_binary_member_is_classified(member):
    """Guard: a newly added binary member must be handled by the helpers."""
    compressed = member in (JsonType.ZLIB, JsonType.GZIP, JsonType.ZLIB_URL, JsonType.GZIP_URL)
    assert is_compressed(member) is compressed
    assert is_urlsafe(member) is (member in (JsonType.BYTES_URL, JsonType.ZLIB_URL, JsonType.GZIP_URL))
    assert standard_equivalent(member) in BINARY_FAMILY
    assert urlsafe_equivalent(member) in BINARY_FAMILY


@pytest.mark.parametrize(
    "standard,urlsafe",
    [
        (JsonType.BYTES, JsonType.BYTES_URL),
        (JsonType.ZLIB, JsonType.ZLIB_URL),
        (JsonType.GZIP, JsonType.GZIP_URL),
    ],
)
def test_alphabet_equivalents_round_trip(standard, urlsafe):
    assert urlsafe_equivalent(standard) is urlsafe
    assert standard_equivalent(urlsafe) is standard
    assert standard_equivalent(standard) is standard
    assert urlsafe_equivalent(urlsafe) is urlsafe

"""Tests for the shared binary codec and inference helpers."""

import base64

import pytest

from tree.codecs.bytes_codec import decode_bytes, encode_bytes
from tree.inference_limits import canonical_core, canonical_round_trip, decode_core, normalize_encoded_text
from tree.item_coercion import compute_editable
from tree.types import JsonType


def test_normalize_removes_ascii_whitespace():
    assert normalize_encoded_text("QUJD\nREVG") == "QUJDREVG"
    assert normalize_encoded_text("QUJD\r\nREVG") == "QUJDREVG"
    assert normalize_encoded_text("QUJD REVG") == "QUJDREVG"
    assert normalize_encoded_text("  QUJD\tREVG \n") == "QUJDREVG"


def test_normalize_returns_same_object_when_clean():
    text = "QUJDREVG"
    assert normalize_encoded_text(text) is text


def test_normalize_keeps_non_ascii_separators():
    text = "QUJD\u00a0REVG"
    assert normalize_encoded_text(text) == text


def test_canonical_core_strips_trailing_padding_only():
    assert canonical_core("YQ==") == "YQ"
    assert canonical_core("YWI=") == "YWI"
    assert canonical_core("YWJj") == "YWJj"


@pytest.mark.parametrize("text", ["YQ==", "YQ", "YWI=", "YWI"])
def test_padded_and_unpadded_forms_are_canonical(text):
    assert canonical_round_trip(text) is True


def test_non_canonical_padding_bits_are_rejected():
    # "YR==" decodes to b"a" with non-zero trailing bits; re-encoding gives "YQ".
    assert canonical_round_trip("YR==") is False


def test_canonical_round_trip_rejects_invalid_characters():
    assert canonical_round_trip("QU!D") is False


def test_decode_core_rejects_length_mod_four_equal_to_one():
    with pytest.raises(ValueError):
        decode_core("QUJDR")


def test_urlsafe_canonical_round_trip():
    payload = base64.urlsafe_b64encode(b"\xfb\xff" * 40).decode("ascii")
    assert "-" in payload or "_" in payload
    assert canonical_round_trip(payload, urlsafe=True) is True
    assert canonical_round_trip(payload, urlsafe=False) is False


@pytest.mark.parametrize(
    "json_type",
    [
        JsonType.BYTES,
        JsonType.ZLIB,
        JsonType.GZIP,
        JsonType.BYTES_URL,
        JsonType.ZLIB_URL,
        JsonType.GZIP_URL,
    ],
)
def test_encode_decode_round_trip_for_every_binary_type(json_type):
    raw = b"binary payload " * 10
    encoded = encode_bytes(raw, json_type)
    assert decode_bytes(encoded, json_type) == raw


def test_standard_and_urlsafe_alphabets_are_distinct():
    raw = b"\xfb\xff" * 40
    standard = encode_bytes(raw, JsonType.BYTES)
    urlsafe = encode_bytes(raw, JsonType.BYTES_URL)
    assert "+" in standard and "/" in standard
    assert "-" in urlsafe and "_" in urlsafe
    assert decode_bytes(standard, JsonType.BYTES) == raw
    assert decode_bytes(urlsafe, JsonType.BYTES_URL) == raw


def test_decode_rejects_mismatched_alphabet():
    raw = b"\xfb\xff" * 40
    urlsafe = encode_bytes(raw, JsonType.BYTES_URL)
    with pytest.raises(ValueError):
        decode_bytes(urlsafe, JsonType.BYTES)


def test_decode_accepts_wrapped_and_unpadded_payloads():
    raw = b"a" * 40
    encoded = encode_bytes(raw, JsonType.BYTES)
    core = encoded.rstrip("=")
    wrapped = "\n".join(core[i : i + 20] for i in range(0, len(core), 20))
    assert decode_bytes(wrapped, JsonType.BYTES) == raw
    assert decode_bytes(core, JsonType.BYTES) == raw


def test_compressed_variants_decompress():
    raw = b"compressible data " * 20
    for json_type in (JsonType.ZLIB, JsonType.ZLIB_URL, JsonType.GZIP, JsonType.GZIP_URL):
        encoded = encode_bytes(raw, json_type)
        assert decode_bytes(encoded, json_type) == raw


class TestComputeEditable:
    def test_wrapped_payload_is_editable(self):
        raw = b"a" * 40
        core = encode_bytes(raw, JsonType.BYTES).rstrip("=")
        wrapped = "\n".join(core[i : i + 20] for i in range(0, len(core), 20))
        assert compute_editable(JsonType.BYTES, wrapped, 0) is True

    def test_unpadded_payload_is_editable(self):
        core = encode_bytes(b"a" * 40, JsonType.BYTES).rstrip("=")
        assert compute_editable(JsonType.BYTES, core, 0) is True

    def test_urlsafe_payload_is_editable(self):
        encoded = encode_bytes(b"\xfb\xff" * 40, JsonType.BYTES_URL)
        assert compute_editable(JsonType.BYTES_URL, encoded, 0) is True

    def test_malformed_payload_is_not_editable(self):
        assert compute_editable(JsonType.BYTES, "QU!D", 0) is False

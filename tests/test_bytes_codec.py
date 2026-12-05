"""Tests for the shared binary codec and inference helpers."""

import base64

import pytest

from tree.codecs.bytes_codec import decode_bytes, decode_detected, detect_binary_facets, encode_bytes
from tree.inference_limits import canonical_core, canonical_round_trip, decode_core, normalize_encoded_text
from tree.item_coercion import compute_editable
from tree.types import BinaryContent, BinaryEncoding, JsonType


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


@pytest.mark.parametrize("content", list(BinaryContent))
@pytest.mark.parametrize("encoding", list(BinaryEncoding))
def test_encode_decode_round_trip_for_every_facet_combination(content, encoding):
    raw = b"binary payload " * 10
    encoded = encode_bytes(raw, content, encoding)
    assert decode_bytes(encoded, content, encoding) == raw
    assert decode_detected(encoded) == raw


@pytest.mark.parametrize("content", list(BinaryContent))
@pytest.mark.parametrize("encoding", list(BinaryEncoding))
def test_detection_recovers_every_facet_combination(content, encoding):
    raw = b"compressible binary payload " * 20
    encoded = encode_bytes(raw, content, encoding)
    facets = detect_binary_facets(encoded)
    assert facets is not None
    assert facets.content is content
    # A URL-safe payload with no '-' or '_' is also valid standard base64;
    # detection intentionally prefers the standard alphabet there.
    if encoding is BinaryEncoding.URLSAFE and not any(ch in encoded for ch in "-_"):
        assert facets.encoding is BinaryEncoding.BASE64
    else:
        assert facets.encoding is encoding


def test_standard_and_urlsafe_alphabets_are_distinct():
    raw = b"\xfb\xff" * 40
    standard = encode_bytes(raw, BinaryContent.BYTES, BinaryEncoding.BASE64)
    urlsafe = encode_bytes(raw, BinaryContent.BYTES, BinaryEncoding.URLSAFE)
    assert "+" in standard and "/" in standard
    assert "-" in urlsafe and "_" in urlsafe
    assert decode_bytes(standard, BinaryContent.BYTES, BinaryEncoding.BASE64) == raw
    assert decode_bytes(urlsafe, BinaryContent.BYTES, BinaryEncoding.URLSAFE) == raw


def test_decode_rejects_mismatched_alphabet():
    raw = b"\xfb\xff" * 40
    urlsafe = encode_bytes(raw, BinaryContent.BYTES, BinaryEncoding.URLSAFE)
    with pytest.raises(ValueError):
        decode_bytes(urlsafe, BinaryContent.BYTES, BinaryEncoding.BASE64)


def test_decode_accepts_wrapped_and_unpadded_payloads():
    raw = b"a" * 40
    encoded = encode_bytes(raw, BinaryContent.BYTES, BinaryEncoding.BASE64)
    core = encoded.rstrip("=")
    wrapped = "\n".join(core[i : i + 20] for i in range(0, len(core), 20))
    assert decode_detected(wrapped) == raw
    assert decode_detected(core) == raw


def test_compressed_variants_decompress():
    raw = b"compressible data " * 20
    for content in (BinaryContent.ZLIB, BinaryContent.GZIP):
        encoded = encode_bytes(raw, content, BinaryEncoding.BASE64)
        assert decode_detected(encoded) == raw


class TestComputeEditable:
    def test_wrapped_payload_is_editable(self):
        raw = b"a" * 40
        core = encode_bytes(raw, BinaryContent.BYTES, BinaryEncoding.BASE64).rstrip("=")
        wrapped = "\n".join(core[i : i + 20] for i in range(0, len(core), 20))
        assert compute_editable(JsonType.BYTES, wrapped, 0) is True

    def test_unpadded_payload_is_editable(self):
        core = encode_bytes(b"a" * 40, BinaryContent.BYTES, BinaryEncoding.BASE64).rstrip("=")
        assert compute_editable(JsonType.BYTES, core, 0) is True

    def test_urlsafe_payload_is_editable(self):
        encoded = encode_bytes(b"\xfb\xff" * 40, BinaryContent.BYTES, BinaryEncoding.URLSAFE)
        assert compute_editable(JsonType.BYTES, encoded, 0) is True

    def test_malformed_payload_is_not_editable(self):
        assert compute_editable(JsonType.BYTES, "QU!D", 0) is False

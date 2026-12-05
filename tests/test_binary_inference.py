"""Behaviour tests for strict + canonical binary inference."""

import base64
import gzip
import string
import zlib

import pytest

import settings
from state.edit_limits import set_binary_inference_min_bytes
from tree.codecs.bytes_codec import detect_binary_facets
from tree.inference_limits import decode_base64_candidate
from tree.types import BinaryContent, BinaryEncoding, JsonType, _looks_like_base64, parse_json_type

_ALPHABET = string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/"


def _strict_raw(size: int) -> bytes:
    return bytes((i * 137 + 29) % 256 for i in range(size))


def _std(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii")


@pytest.fixture(autouse=True)
def _default_gate():
    set_binary_inference_min_bytes(settings.BINARY_INFERENCE_MIN_BYTES)
    yield
    set_binary_inference_min_bytes(settings.BINARY_INFERENCE_MIN_BYTES)


class TestStrictEvidence:
    @pytest.mark.parametrize(
        "value",
        [
            ("AlexanderHamilton" * 20)[:140],  # letters only, 105 decoded bytes
            ("abcdef0123456789" * 12)[:180],  # lowercase hex
            ("1234567890abcdef" * 12)[:192],  # dashless UUID shape
            "1234567890" * 20,  # digits only
            base64.b32encode(_strict_raw(150)).decode("ascii"),  # Base32
        ],
    )
    def test_text_shaped_candidates_stay_text(self, value):
        assert parse_json_type(value) is JsonType.STRING

    def test_strict_payload_is_binary(self):
        encoded = _std(_strict_raw(120))
        assert _looks_like_base64(encoded) is True
        assert parse_json_type(encoded) is JsonType.BYTES

    def test_canonical_but_symbol_free_payload_stays_text(self):
        encoded = base64.b64encode(b"a" * 150).decode("ascii")
        assert _looks_like_base64(encoded) is False
        assert parse_json_type(encoded) is JsonType.STRING

    def test_non_canonical_padding_bits_are_rejected(self):
        raw = _strict_raw(100)
        encoded = _std(raw)
        core = encoded.rstrip("=")
        last = core[-1]
        index = _ALPHABET.index(last)
        replacement = _ALPHABET[(index & ~3) | ((index + 1) & 3)]
        non_canonical = core[:-1] + replacement + encoded[len(core) :]
        assert base64.b64decode(non_canonical, validate=True) == raw
        assert parse_json_type(non_canonical) is JsonType.STRING


class TestBytesGate:
    def test_below_gate_stays_text(self):
        encoded = _std(_strict_raw(99))
        assert parse_json_type(encoded) is JsonType.STRING

    def test_at_gate_is_binary(self):
        encoded = _std(_strict_raw(100))
        assert parse_json_type(encoded) is JsonType.BYTES

    def test_gate_counts_decoded_bytes_not_characters(self):
        raw = _strict_raw(100)
        encoded = _std(raw)
        set_binary_inference_min_bytes(len(raw))
        assert parse_json_type(encoded) is JsonType.BYTES
        set_binary_inference_min_bytes(len(raw) + 1)
        assert parse_json_type(encoded) is JsonType.STRING


class TestWrappedPayloads:
    @pytest.mark.parametrize(
        "separator",
        ["\n", "\r\n", " ", "\t"],
    )
    def test_wrapped_payloads_are_binary(self, separator):
        encoded = _std(_strict_raw(150))
        wrapped = separator.join(encoded[i : i + 76] for i in range(0, len(encoded), 76))
        assert parse_json_type(wrapped) is JsonType.BYTES

    def test_indented_payload_is_binary(self):
        encoded = _std(_strict_raw(150))
        wrapped = "\n".join("    " + encoded[i : i + 72] for i in range(0, len(encoded), 72))
        assert parse_json_type(wrapped) is JsonType.BYTES

    def test_trailing_newline_is_ignored(self):
        encoded = _std(_strict_raw(120))
        assert parse_json_type(encoded + "\n") is JsonType.BYTES

    def test_wrapped_zlib_is_recognised(self):
        encoded = _std(zlib.compress(_strict_raw(200)))
        wrapped = "\n".join(encoded[i : i + 76] for i in range(0, len(encoded), 76))
        assert parse_json_type(wrapped) is JsonType.BYTES
        facets = detect_binary_facets(wrapped)
        assert facets is not None
        assert facets.content is BinaryContent.ZLIB

    def test_pem_container_stays_text(self):
        encoded = _std(_strict_raw(200))
        pem = (
            "-----BEGIN CERTIFICATE-----\n"
            + "\n".join(encoded[i : i + 64] for i in range(0, len(encoded), 64))
            + "\n-----END CERTIFICATE-----\n"
        )
        assert parse_json_type(pem) is JsonType.MULTILINE


class TestUrlSafe:
    def test_urlsafe_bytes_is_detected(self):
        encoded = _url(_strict_raw(150))
        assert parse_json_type(encoded) is JsonType.BYTES
        facets = detect_binary_facets(encoded)
        assert facets is not None
        assert facets.encoding is BinaryEncoding.URLSAFE

    def test_urlsafe_compressed_variants_are_detected(self):
        raw = _strict_raw(200)
        zlib_value = _url(zlib.compress(raw))
        gzip_value = _url(gzip.compress(raw))
        assert parse_json_type(zlib_value) is JsonType.BYTES
        assert parse_json_type(gzip_value) is JsonType.BYTES
        assert detect_binary_facets(zlib_value).content is BinaryContent.ZLIB
        assert detect_binary_facets(gzip_value).content is BinaryContent.GZIP

    def test_standard_payload_prefers_standard_type(self):
        encoded = _std(_strict_raw(150))
        assert parse_json_type(encoded) is JsonType.BYTES
        facets = detect_binary_facets(encoded)
        assert facets is not None
        assert facets.encoding is BinaryEncoding.BASE64

    def test_urlsafe_payload_below_gate_stays_text(self):
        encoded = _url(_strict_raw(40))
        assert parse_json_type(encoded) is JsonType.STRING

    def test_padded_and_unpadded_forms_agree(self):
        encoded = _url(_strict_raw(100))  # 100 % 3 == 1 -> padded
        core = encoded.rstrip("=")
        assert parse_json_type(encoded) is JsonType.BYTES
        assert parse_json_type(core) is JsonType.BYTES


def test_candidate_api_reports_alphabet():
    raw = _strict_raw(120)
    decoded, urlsafe = decode_base64_candidate(_url(raw), min_bytes=100)
    assert decoded == raw
    assert urlsafe is True

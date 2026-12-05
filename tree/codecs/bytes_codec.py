"""The single binary seam: base64 alphabets plus zlib/gzip content detection.

Values carry no stored subtype.  :func:`detect_binary_facets` derives the
``(content, encoding)`` pair from the text, and :func:`decode_bytes` /
:func:`encode_bytes` work with those explicit facets.
"""

from __future__ import annotations

import gzip
import zlib

from tree.inference_limits import canonical_core, decode_core, encode_core
from tree.types import BinaryContent, BinaryEncoding, BinaryFacets


def detect_encoding(text: str) -> BinaryEncoding:
    """Return the alphabet required by *text*.

    Standard base64 is preferred when both alphabets accept the payload.
    """
    core = canonical_core(text)
    if not core:
        raise ValueError("empty base64 payload")
    for encoding in (BinaryEncoding.BASE64, BinaryEncoding.URLSAFE):
        try:
            # Decode then re-encode with the same alphabet.  A payload that
            # only makes sense in the other alphabet fails here.
            raw = decode_core(core, urlsafe=encoding is BinaryEncoding.URLSAFE)
        except Exception:
            continue
        if encode_core(raw, urlsafe=encoding is BinaryEncoding.URLSAFE) == core:
            return encoding
    raise ValueError("payload is not valid base64 in either alphabet")


def detect_content(raw: bytes) -> BinaryContent:
    """Return ``zlib``, then ``gzip``, else raw ``bytes``."""
    try:
        zlib.decompress(raw)
        return BinaryContent.ZLIB
    except Exception:
        pass
    try:
        gzip.decompress(raw)
        return BinaryContent.GZIP
    except Exception:
        pass
    return BinaryContent.BYTES


def detect_content_prefix(raw: bytes) -> BinaryContent:
    """Best-effort content detection for a truncated prefix.

    Full detection decompresses the payload.  For a preview prefix the
    compressed stream is incomplete, so fall back to its magic header.
    """
    if raw.startswith(b"\x1f\x8b"):
        return BinaryContent.GZIP
    if len(raw) >= 2 and raw[0] & 0x0F == 8 and ((raw[0] << 8) | raw[1]) % 31 == 0:
        return BinaryContent.ZLIB
    return BinaryContent.BYTES


def detect_binary_facets(text: str) -> BinaryFacets | None:
    """Derive the content and encoding facets of *text*, or ``None``."""
    try:
        encoding = detect_encoding(text)
        raw = decode_core(canonical_core(text), urlsafe=encoding is BinaryEncoding.URLSAFE)
    except Exception:
        return None
    return BinaryFacets(content=detect_content(raw), encoding=encoding)


def decode_bytes(text: str, content: BinaryContent, encoding: BinaryEncoding) -> bytes:
    """Decode a binary value with explicit facets."""
    core = canonical_core(text) if text else ""
    raw = decode_core(core, urlsafe=encoding is BinaryEncoding.URLSAFE) if core else b""
    if content is BinaryContent.ZLIB:
        return zlib.decompress(raw)
    if content is BinaryContent.GZIP:
        return gzip.decompress(raw)
    return raw


def decode_detected(text: str) -> bytes:
    """Decode *text* using its derived facets, raising when undecodable."""
    facets = detect_binary_facets(text)
    if facets is None:
        raise ValueError("value is not valid base64 in either alphabet")
    return decode_bytes(text, facets.content, facets.encoding)


def encode_bytes(data: bytes, content: BinaryContent, encoding: BinaryEncoding) -> str:
    """Compress as requested and encode with the chosen alphabet."""
    if content is BinaryContent.ZLIB:
        data = zlib.compress(data)
    elif content is BinaryContent.GZIP:
        data = gzip.compress(data)
    encoder = encode_core(data, urlsafe=encoding is BinaryEncoding.URLSAFE)
    # Keep the conventional padding used by the application output.
    padding = "=" * (-len(encoder) % 4)
    return encoder + padding


def encode_detected(data: bytes, facets: BinaryFacets) -> str:
    """Encode *data* with an existing facet pair."""
    return encode_bytes(data, facets.content, facets.encoding)

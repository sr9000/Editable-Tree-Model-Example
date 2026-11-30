"""Length-gate helpers for expensive type inference.

Each ``*_inference_allowed`` helper returns ``True`` when the text is short
enough to run the corresponding expensive branch, or when ``allow_expensive``
is ``True`` (explicit user type change bypasses the gate).

``base64_syntax_valid`` is a content-based syntax check (not a length gate):
it returns ``True`` when the text has valid base64 structure (length mod 4
and alphabet-only characters). No bypass flag is needed because this is a
correctness check, not a performance gate.

``format_preview_decode_allowed`` caps paint-time decode work for display
previews. No bypass flag: previews are always capped.

This module imports only ``settings`` and standard-library modules.
"""

import base64
import binascii
import re

from settings import (
    FORMAT_PREVIEW_DECODE_LIMIT_BYTES,
    INFERENCE_MAX_AFFIX_CHARS,
    INFERENCE_MAX_COLOR_CHARS,
    INFERENCE_MAX_DATETIME_CHARS,
)

# Base64 alphabet regex: A-Z, a-z, 0-9, +, /, with optional = padding.
# The * quantifier allows empty strings (handled by len % 4 check).
_B64_ALPHABET_RE = re.compile(r"^[A-Za-z0-9+/]*={0,2}$")


def datetime_inference_allowed(text: str, *, allow_expensive: bool = False) -> bool:
    """Return True if datetime regex work is allowed for *text*.

    Returns True when ``len(text) <= INFERENCE_MAX_DATETIME_CHARS`` or
    ``allow_expensive`` is True.
    """
    if allow_expensive:
        return True
    return len(text) <= INFERENCE_MAX_DATETIME_CHARS


def affix_inference_allowed(text: str, *, allow_expensive: bool = False) -> bool:
    """Return True if number-affix regex work is allowed for *text*.

    Returns True when ``len(text) <= INFERENCE_MAX_AFFIX_CHARS`` or
    ``allow_expensive`` is True.
    """
    if allow_expensive:
        return True
    return len(text) <= INFERENCE_MAX_AFFIX_CHARS


def color_inference_allowed(text: str, *, allow_expensive: bool = False) -> bool:
    """Return True if color regex work is allowed for *text*.

    Returns True when ``len(text) <= INFERENCE_MAX_COLOR_CHARS`` or
    ``allow_expensive`` is True.
    """
    if allow_expensive:
        return True
    return len(text) <= INFERENCE_MAX_COLOR_CHARS


def base64_syntax_valid(text: str) -> bool:
    """Return True if *text* has valid base64 syntax.

    Checks:
    1. ``len(text) % 4 == 0`` (base64 encoding always produces length
       divisible by 4).
    2. Text matches the base64 alphabet regex
       ``^[A-Za-z0-9+/]*={0,2}$`` (no whitespace or other invalid chars).

    This is a content validation, not a length gate. No bypass flag.
    """
    if not text:
        return False
    if len(text) % 4 != 0:
        return False
    return _B64_ALPHABET_RE.fullmatch(text) is not None


def format_preview_decode_allowed(byte_count: int) -> bool:
    """Return True if decode work is allowed for a display preview.

    Returns True when ``byte_count <= FORMAT_PREVIEW_DECODE_LIMIT_BYTES``.
    No bypass flag: previews are always capped.
    """
    return byte_count <= FORMAT_PREVIEW_DECODE_LIMIT_BYTES


# ASCII whitespace only: this covers MIME wrapping and indentation without
# letting exotic Unicode separators manufacture a payload.
_ASCII_WHITESPACE = frozenset(" \t\r\n\f\v")
_ASCII_WHITESPACE_TABLE = {ord(ch): None for ch in _ASCII_WHITESPACE}
_URLSAFE_TO_STANDARD = str.maketrans("-_", "+/")


def normalize_encoded_text(text: str) -> str:
    """Remove ASCII whitespace from *text*, returning the original when clean."""
    if not text or not any(ch in _ASCII_WHITESPACE for ch in text):
        return text
    return text.translate(_ASCII_WHITESPACE_TABLE)


def canonical_core(text: str) -> str:
    """Return the normalised payload with trailing ``=`` padding removed."""
    return normalize_encoded_text(text).rstrip("=")


def decode_core(core: str, *, urlsafe: bool = False) -> bytes:
    """Decode a padding-free base64 core, validating the alphabet strictly."""
    if not core:
        raise ValueError("empty base64 payload")
    if len(core) % 4 == 1:
        raise ValueError("invalid base64 length")
    padded = core + "=" * (-len(core) % 4)
    if urlsafe:
        padded = padded.translate(_URLSAFE_TO_STANDARD)
    return base64.b64decode(padded, validate=True)


def encode_core(raw: bytes, *, urlsafe: bool = False) -> str:
    """Encode *raw* with the matching alphabet and strip padding."""
    encoder = base64.urlsafe_b64encode if urlsafe else base64.b64encode
    return encoder(raw).decode("ascii").rstrip("=")


def canonical_round_trip(text: str, *, urlsafe: bool = False) -> bool:
    """Return True when decoding then re-encoding reproduces the core exactly."""
    core = canonical_core(text)
    try:
        raw = decode_core(core, urlsafe=urlsafe)
    except (binascii.Error, ValueError):
        return False
    return encode_core(raw, urlsafe=urlsafe) == core

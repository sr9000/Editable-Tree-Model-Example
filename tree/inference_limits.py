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

# Base64 alphabet regexes. The core excludes padding; `base64_syntax_valid`
# validates the core and the padding count separately so padded and unpadded
# forms of the same payload are both accepted.
_SYNTAX_CORE_RE = re.compile(r"^[A-Za-z0-9+/]*$")
_SYNTAX_URL_CORE_RE = re.compile(r"^[A-Za-z0-9_-]*$")
_CANDIDATE_CHARS_RE = re.compile(r"[A-Za-z0-9+/=_\- \t\r\n\f\v]*\Z")
_STANDARD_SYMBOLS = "+/="
_URLSAFE_SYMBOLS = "-_="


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


def base64_syntax_valid(text: str, *, urlsafe: bool = False) -> bool:
    """Return True if *text* has valid base64 syntax.

    Checks the padding-free core against the matching alphabet, rejects a core
    whose length is 1 mod 4, and allows at most two trailing ``=`` characters.
    Padded and unpadded forms are both accepted; callers are expected to have
    normalised whitespace first.

    This is a content validation, not a length gate. No bypass flag.
    """
    if not text:
        return False
    core = text.rstrip("=")
    if not core:
        return False
    if len(text) - len(core) > 2:
        return False
    if len(core) % 4 == 1:
        return False
    core_re = _SYNTAX_URL_CORE_RE if urlsafe else _SYNTAX_CORE_RE
    return core_re.fullmatch(core) is not None


def base64_strict_classes(text: str, *, urlsafe: bool = False) -> bool:
    """Return True when *text* has one lowercase, one uppercase, one digit and one symbol."""
    core = text.rstrip("=")
    if not core:
        return False
    symbols = _URLSAFE_SYMBOLS if urlsafe else _STANDARD_SYMBOLS
    return (
        any(ch.islower() for ch in core)
        and any(ch.isupper() for ch in core)
        and any(ch.isdigit() for ch in core)
        and any(ch in symbols for ch in text)
    )


def decode_base64_candidate(text: str, *, min_bytes: int) -> tuple[bytes, bool] | None:
    """Return ``(decoded, urlsafe)`` for a binary-looking payload, else None.

    Applies, in order: the cheap alphabet-and-whitespace prefilter, whitespace
    normalisation, syntax, the strict class check, decoding, the decoded-byte
    gate, and the canonical round-trip check. Standard base64 is attempted
    before URL-safe base64.
    """
    if not text or _CANDIDATE_CHARS_RE.fullmatch(text) is None:
        return None
    normalized = normalize_encoded_text(text)
    for urlsafe in (False, True):
        if not base64_syntax_valid(normalized, urlsafe=urlsafe):
            continue
        if not base64_strict_classes(normalized, urlsafe=urlsafe):
            continue
        try:
            raw = decode_core(normalized.rstrip("="), urlsafe=urlsafe)
        except (binascii.Error, ValueError):
            continue
        if len(raw) < min_bytes:
            continue
        if not canonical_round_trip(normalized, urlsafe=urlsafe):
            continue
        return raw, urlsafe
    return None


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

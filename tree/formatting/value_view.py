"""Pure value formatting: text plus optional muted spans.

The model's ``DisplayRole`` and the value delegate both consume this module so
they cannot drift.  Nothing here imports Qt or presentation types.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from gmpy2 import mpq

from core.safe_mpq import safe_mpq_from_any
from mpq2py import mpq_serialization
from settings import FORMAT_PREVIEW_DECODE_LIMIT_BYTES, SECRET_MASK_CHAR, SECRET_MASK_GLYPHS
from tree.codecs.bytes_codec import decode_bytes, detect_binary_facets
from tree.inference_limits import decode_core, normalize_encoded_text
from tree.subtypes import MUTED_SUBTYPES, ValueSubtype, classify_subtype
from tree.types import (
    EMPTY_FAMILY,
    SECRET_FAMILY,
    TEXT_FAMILY,
    WS_FAMILY,
    BinaryContent,
    BinaryEncoding,
    JsonType,
    is_binary,
)
from units import format_bytes
from units.number_affix import NumberAffix, format_number_affix

_PREVIEW_LIMIT = 80
_PREVIEW_CHILDREN = 5
_MULTILINE_SEPARATOR = " | "
_SECRET_MASK = SECRET_MASK_CHAR * SECRET_MASK_GLYPHS

_ROUND_FLOAT_SPAN_RE = re.compile(r"\.0(?=[eE]|$)")
_OFFSET_SPAN_RE = re.compile(r"(?:[+-]\d{2}:\d{2}|Z)$")
_MIDNIGHT_TEXT = "T00:00:00"

# Whitespace preview map: every char that can appear in a WS_* value is rendered
# as a named escape so the user can see the actual shape of the data. Anything
# str.isspace()-true that isn't named below falls back to ``<??>``.
_WS_PREVIEW_MAP: dict[str, str] = {
    " ": "<SP>",
    "\t": "<TAB>",
    "\n": "<LF>",
    "\r": "<CR>",
    "\x0b": "<VT>",
    "\x0c": "<FF>",
    "\x85": "<NEL>",
    "\xa0": "<NBSP>",
    "\u1680": "<OGSP>",
    "\u2000": "<ENQ>",
    "\u2001": "<EMQ>",
    "\u2002": "<ENSP>",
    "\u2003": "<EMSP>",
    "\u2004": "<3MSP>",
    "\u2005": "<4MSP>",
    "\u2006": "<6MSP>",
    "\u2007": "<FIGSP>",
    "\u2008": "<PUNSP>",
    "\u2009": "<THINSP>",
    "\u200a": "<HAIRSP>",
    "\u2028": "<LS>",
    "\u2029": "<PS>",
    "\u202f": "<NNBSP>",
    "\u205f": "<MMSP>",
    "\u3000": "<IDSP>",
}


class SpanRole(StrEnum):
    MUTED = "muted"


MUTED = SpanRole.MUTED


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    role: SpanRole = MUTED

    @property
    def length(self) -> int:
        return self.end - self.start


@dataclass(frozen=True)
class FormattedValue:
    text: str
    spans: tuple[Span, ...] = ()

    def has_spans(self) -> bool:
        return bool(self.spans)

    @property
    def whole_muted(self) -> bool:
        return len(self.spans) == 1 and self.spans[0].start == 0 and self.spans[0].end == len(self.text)

    def clamp(self, length: int) -> "FormattedValue":
        """Clamp spans to a visible prefix of at most *length* characters."""
        if not self.spans:
            return self
        clamped = []
        for span in self.spans:
            start = min(span.start, length)
            end = min(span.end, length)
            if start < end:
                clamped.append(Span(start, end, span.role))
        return FormattedValue(self.text[:length], tuple(clamped))


@dataclass
class _Render:
    text: str
    subtype: ValueSubtype = ValueSubtype.OTHER
    spans: list[Span] = field(default_factory=list)


def _format_ws_preview(value: str) -> str:
    return "".join(_WS_PREVIEW_MAP.get(ch, "<??>") for ch in value)


def _single_line_preview_text(value: str) -> str:
    return value.replace("\r\n", "\n").replace("\r", "\n").replace("\n", _MULTILINE_SEPARATOR)


def format_default(value: object, *, max_text_len: int | None = 80) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, mpq):
        return str(mpq_serialization(value)[0])
    if isinstance(value, bytes):
        return f"<{format_bytes(len(value))}>"
    if isinstance(value, str) and max_text_len is not None and len(value) > max_text_len:
        return value[:max_text_len] + "…"
    return str(value)


def _format_number_affix_for_display(value: NumberAffix) -> str:
    try:
        return format_number_affix(value)
    except ValueError:
        # Type switching intentionally creates a temporary empty-affix wrapper
        # when no per-document MRU exists yet. The value editor will require a
        # valid affix before committing, but painting must remain non-throwing.
        if not value.affix:
            return format_default(value.number, max_text_len=None)
        return format_default(value, max_text_len=None)


def _elide(text: str, limit: int = _PREVIEW_LIMIT) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _container_meta(json_type: JsonType, count: int) -> str:
    if json_type is JsonType.ARRAY:
        noun = "item" if count == 1 else "items"
        return f"[{count} {noun}]"
    noun = "key" if count == 1 else "keys"
    return f"{{{count} {noun}}}"


def _container_child_preview(child) -> str:
    if child.json_type is JsonType.ARRAY:
        return "[...]"
    if child.json_type is JsonType.OBJECT:
        return "{...}"
    value = child.value
    if isinstance(value, str):
        value = _single_line_preview_text(value)
    return format_default(value, max_text_len=None)


def _format_container_preview(item, json_type: JsonType, *, show_preview: bool) -> str:
    count = item.child_count()
    if count == 0:
        return "[]" if json_type is JsonType.ARRAY else "{}"

    header = _container_meta(json_type, count)
    if not show_preview:
        return header

    children = item.child_items[:_PREVIEW_CHILDREN]
    if json_type is JsonType.ARRAY:
        preview = ", ".join(_container_child_preview(child) for child in children)
    else:
        preview = ", ".join(
            f"{child.name if child.name is not None else '<no name>'}: {_container_child_preview(child)}"
            for child in children
        )

    if not preview:
        return header

    if len(item.child_items) > _PREVIEW_CHILDREN:
        preview += "..."

    return _elide(f"{header}  {preview}")


def _format_binary(value: object) -> str:
    if isinstance(value, str):
        facets = detect_binary_facets(value)
        if facets is None:
            return format_default(value)
        normalized = normalize_encoded_text(value)
        core = normalized.rstrip("=")
        estimated_total = (len(core) * 3) // 4
        truncated = estimated_total > FORMAT_PREVIEW_DECODE_LIMIT_BYTES
        if truncated:
            max_core_chars = ((FORMAT_PREVIEW_DECODE_LIMIT_BYTES + 2) // 3) * 4
            prefix = decode_core(core[:max_core_chars], urlsafe=facets.encoding is BinaryEncoding.URLSAFE)
            if facets.content is BinaryContent.ZLIB:
                import zlib

                try:
                    prefix = zlib.decompress(prefix)
                except Exception:
                    pass
            elif facets.content is BinaryContent.GZIP:
                import gzip

                try:
                    prefix = gzip.decompress(prefix)
                except Exception:
                    pass
            raw = prefix
        else:
            raw = decode_bytes(value, facets.content, facets.encoding)
    else:
        raw = bytes(value)
        estimated_total = len(raw)
        truncated = len(raw) > FORMAT_PREVIEW_DECODE_LIMIT_BYTES

    preview_bytes = raw[:16]
    preview = " ".join(f"{byte:02X}" for byte in preview_bytes)
    if len(raw) > 20 or truncated:
        preview += "..."
    printable_str = "".join(chr(byte) if 32 <= byte <= 126 else "." for byte in preview_bytes)
    size_note = " (truncated preview)" if truncated else ""
    return f"<{format_bytes(estimated_total)}> | {preview} (`{printable_str}`){size_note}"


def _plain_decimal(value: mpq) -> str:
    """Render a non-negative terminating rational as plain decimal text."""
    numerator, denominator = value.as_integer_ratio()
    twos = fives = 0
    reduced = denominator
    while reduced % 2 == 0:
        reduced //= 2
        twos += 1
    while reduced % 5 == 0:
        reduced //= 5
        fives += 1
    if reduced != 1:
        # Stored percents are finite decimals; keep a safe fallback for a
        # non-terminating internal value.
        return format(float(value), "f")

    scale = max(twos, fives)
    scaled = numerator * 10**scale // denominator
    if scale == 0:
        return str(scaled)
    digits = str(scaled).rjust(scale + 1, "0")
    integer_part = digits[:-scale]
    fraction_part = digits[-scale:].rstrip("0")
    return f"{integer_part}.{fraction_part}" if fraction_part else integer_part


def _format_percent_preview(value: mpq) -> str:
    percentage = value * 100
    if percentage == 0:
        return "0%"
    sign = "-" if percentage < 0 else ""
    magnitude = abs(percentage)

    if magnitude >= 1:
        # Round to hundredths of a percent, half away from zero, using exact
        # integer arithmetic instead of a binary float.
        scaled = magnitude * 100
        points, remainder = divmod(scaled.numerator, scaled.denominator)
        if remainder * 2 >= scaled.denominator:
            points += 1
        whole, fraction = divmod(points, 100)
        if fraction == 0:
            text = str(whole)
        elif fraction % 10 == 0:
            text = f"{whole}.{fraction // 10}"
        else:
            text = f"{whole}.{fraction:02d}"
    else:
        # Below one percent keep every stored digit, in plain notation.
        text = _plain_decimal(magnitude)
    return f"{sign}{text}%"


def _render(value: Any, json_type: JsonType | None, *, item=None, show_preview: bool = True) -> _Render:
    child_count = item.child_count() if item is not None and json_type in (JsonType.ARRAY, JsonType.OBJECT) else 0
    subtype = classify_subtype(json_type, value, child_count)

    if item is not None and json_type in (JsonType.ARRAY, JsonType.OBJECT):
        return _Render(_format_container_preview(item, json_type, show_preview=show_preview), subtype)

    if json_type in SECRET_FAMILY:
        return _Render(_SECRET_MASK, subtype)

    if json_type in EMPTY_FAMILY or (json_type in TEXT_FAMILY and value == ""):
        return _Render('""', subtype)

    if json_type in WS_FAMILY and isinstance(value, str):
        return _Render(_elide(_format_ws_preview(value)), subtype)

    if json_type in (JsonType.MULTILINE, JsonType.TEXT) and isinstance(value, str):
        return _Render(format_default(_single_line_preview_text(value)), subtype)

    if json_type is JsonType.PERCENT:
        try:
            q = value if isinstance(value, mpq) else safe_mpq_from_any(value)
            if q is None:
                raise ValueError
            return _Render(_format_percent_preview(q), subtype)
        except (TypeError, ValueError):
            return _Render(format_default(value), subtype)

    if json_type in (
        JsonType.INTEGER_CURRENCY,
        JsonType.INTEGER_UNITS,
        JsonType.FLOAT_CURRENCY,
        JsonType.FLOAT_UNITS,
    ):
        if isinstance(value, NumberAffix):
            return _Render(_format_number_affix_for_display(value), subtype)
        return _Render(format_default(value), subtype)

    if is_binary(json_type):
        try:
            return _Render(_format_binary(value), subtype)
        except Exception:
            return _Render(format_default(value), subtype)

    return _Render(format_default(value), subtype)


def _spans_for(subtype: ValueSubtype, text: str) -> tuple[Span, ...]:
    if subtype in MUTED_SUBTYPES:
        return (Span(0, len(text)),) if text else ()

    if subtype in (ValueSubtype.ROUND_FLOAT, ValueSubtype.NEGATIVE_ROUND):
        match = _ROUND_FLOAT_SPAN_RE.search(text)
        if match is not None:
            return (Span(match.start(), match.end()),)
        return ()

    if subtype is ValueSubtype.DT_UTC_TIMEZONE:
        # A trailing ``Z`` is compact and carries meaning; the redundant
        # ``+00:00`` spelling is the part worth muting.
        if text.endswith("Z"):
            return ()
        match = _OFFSET_SPAN_RE.search(text)
        if match is not None:
            return (Span(match.start(), match.end()),)
        return ()

    if subtype in (ValueSubtype.DT_MIDNIGHT_TZ, ValueSubtype.DT_NAIVE_MIDNIGHT):
        marker = _MIDNIGHT_TEXT
        if subtype is ValueSubtype.DT_NAIVE_MIDNIGHT and marker not in text:
            # Naive datetimes preserve the conventional space separator.
            marker = " 00:00:00"
        start = text.find(marker)
        if start >= 0:
            return (Span(start, start + len(marker)),)
        return ()

    if subtype is ValueSubtype.DT_UTC_MIDNIGHT:
        start = text.find("T")
        if start >= 0:
            return (Span(start, len(text)),)
        return ()

    return ()


def format_value(
    value: Any,
    json_type: JsonType | None,
    *,
    item=None,
    show_preview: bool = True,
) -> FormattedValue:
    """Render *value* as text plus muted spans."""
    rendered = _render(value, json_type, item=item, show_preview=show_preview)
    return FormattedValue(rendered.text, _spans_for(rendered.subtype, rendered.text))


def format_with_type(value, json_type: JsonType | None, *, item=None, show_preview: bool = True) -> str:
    """Compatibility wrapper returning only the text."""
    return format_value(value, json_type, item=item, show_preview=show_preview).text


__all__ = [
    "FormattedValue",
    "MUTED",
    "Span",
    "SpanRole",
    "format_default",
    "format_value",
    "format_with_type",
]

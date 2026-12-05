"""Qt presentation helpers for the shared pure value formatter."""

from __future__ import annotations

from PySide6.QtGui import QBrush, QPalette
from PySide6.QtWidgets import QStyleOptionViewItem

from themes.spec import TypeStyle
from tree.formatting.value_view import (
    MUTED,
    FormattedValue,
    Span,
    SpanRole,
    format_default,
    format_value,
    format_with_type,
)

__all__ = [
    "FormattedValue",
    "MUTED",
    "Span",
    "SpanRole",
    "_apply_type_style",
    "format_default",
    "format_value",
    "format_with_type",
]


def _apply_type_style(
    option: QStyleOptionViewItem,
    style: TypeStyle,
    *,
    selected: bool,
    allow_background: bool,
) -> None:
    font = option.font
    font.setBold(style.bold)
    font.setItalic(style.italic)
    option.font = font

    if selected:
        return

    if style.fg is not None:
        option.palette.setColor(QPalette.ColorRole.Text, style.fg)
        option.palette.setColor(QPalette.ColorRole.WindowText, style.fg)

    if allow_background and style.bg is not None:
        option.backgroundBrush = QBrush(style.bg)

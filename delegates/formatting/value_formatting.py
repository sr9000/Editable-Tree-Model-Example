"""Qt presentation helpers for the shared pure value formatter."""

from __future__ import annotations

from PySide6.QtGui import QBrush, QColor, QPalette
from PySide6.QtWidgets import QStyleOptionViewItem

from themes.spec import TypeStyle, ValidationStyle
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
    "_apply_muted_style",
    "_apply_type_style",
    "_apply_validation_style",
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


def _set_foreground(option: QStyleOptionViewItem, color: QColor) -> None:
    option.palette.setColor(QPalette.ColorRole.Text, color)
    option.palette.setColor(QPalette.ColorRole.WindowText, color)


def _apply_muted_style(
    option: QStyleOptionViewItem,
    null_style: TypeStyle,
    *,
    selected: bool,
    base_fg: QColor,
) -> None:
    """Apply the null style to a whole-value muted cell.

    The null style supplies the font attributes and foreground; when the
    theme has no null foreground the palette's base foreground is used.
    Selection keeps the selection foreground but retains the null italic.
    """
    font = option.font
    font.setBold(null_style.bold)
    font.setItalic(null_style.italic)
    option.font = font

    if selected:
        return

    _set_foreground(option, null_style.fg or base_fg)


def _apply_validation_style(
    option: QStyleOptionViewItem,
    validation: ValidationStyle,
    severity: str | None,
    *,
    selected: bool,
) -> None:
    """Let a validation severity override the type or muted foreground."""
    if selected or severity is None:
        return

    if severity == "error":
        color = validation.error_fg
    elif severity == "warning":
        color = validation.warning_fg
    else:
        return

    if color is not None:
        _set_foreground(option, color)

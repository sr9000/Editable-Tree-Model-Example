"""Span-painting tests for the value delegate's ``QTextLayout`` path."""

from __future__ import annotations

import pytest
from gmpy2 import mpq
from PySide6.QtCore import QModelIndex, QRect, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPalette
from PySide6.QtWidgets import QApplication, QStyle, QStyleOptionViewItem

from delegates.value import ValueDelegate, _build_format_ranges, _elided_spans
from themes import LIGHT_DEFAULT
from tree.formatting.value_view import FormattedValue, Span
from tree.model import JsonTreeModel
from tree.types import JsonType

_BASE = QColor("#010203")
_MUTED = QColor("#040506")
_WHITE = QColor("#ffffff")


def _color_name(color: QColor) -> str:
    return color.name().lower()


def _prepared(json_type: JsonType, value):
    model = JsonTreeModel({"v": None})
    type_index = model.index(0, 1, QModelIndex())
    assert model.setData(type_index, json_type, Qt.ItemDataRole.EditRole)
    value_index = model.index(0, 2, QModelIndex())
    assert model.setData(value_index, value, Qt.ItemDataRole.EditRole)
    return model, model.index(0, 2, QModelIndex())


def _render(
    index,
    *,
    selected: bool = False,
    direction: Qt.LayoutDirection = Qt.LayoutDirection.LeftToRight,
    alignment: Qt.AlignmentFlag | None = None,
    width: int = 180,
    height: int = 44,
    point_size: int = 22,
) -> QImage:
    option = QStyleOptionViewItem()
    option.rect = QRect(0, 0, width, height)
    font = QFont()
    font.setPointSize(point_size)
    option.font = font
    option.palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#0a0b0c"))
    if selected:
        option.state |= QStyle.StateFlag.State_Selected
    option.direction = direction
    if alignment is not None:
        option.displayAlignment = alignment

    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(_WHITE)
    painter = QPainter(image)
    try:
        ValueDelegate(theme=LIGHT_DEFAULT).paint(painter, option, index)
    finally:
        painter.end()
    return image


def _painted_colors(image: QImage) -> dict[str, int]:
    counts: dict[str, int] = {}
    for y in range(image.height()):
        for x in range(image.width()):
            name = _color_name(image.pixelColor(x, y))
            counts[name] = counts.get(name, 0) + 1
    return counts


def _ink_bounds(image: QImage) -> tuple[int, int, int, int] | None:
    """Return the bounding box of pixels that differ from the background."""
    background = image.pixelColor(0, 0)
    xs: list[int] = []
    ys: list[int] = []
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixelColor(x, y) != background:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


# ---------------------------------------------------------------------------
# Format-run construction
# ---------------------------------------------------------------------------


def test_base_run_covers_text_and_muted_span_uses_null_color():
    ranges = _build_format_ranges(
        "42.0",
        (Span(2, 4),),
        base_brush=QBrush(_BASE),
        muted_color=_MUTED,
        selected=False,
    )

    assert len(ranges) == 2
    assert (ranges[0].start, ranges[0].length) == (0, 4)
    assert _color_name(ranges[0].format.foreground().color()) == _color_name(_BASE)
    assert (ranges[1].start, ranges[1].length) == (2, 2)
    assert _color_name(ranges[1].format.foreground().color()) == _color_name(_MUTED)


def test_selected_row_has_only_the_selection_foreground_run():
    ranges = _build_format_ranges(
        "42.0",
        (Span(2, 4),),
        base_brush=QBrush(QColor("#0a0b0c")),
        muted_color=_MUTED,
        selected=True,
    )

    assert len(ranges) == 1
    assert _color_name(ranges[0].format.foreground().color()) == "#0a0b0c"


# ---------------------------------------------------------------------------
# Elision maps spans onto the visible prefix
# ---------------------------------------------------------------------------


def test_visible_spans_are_unchanged_when_nothing_is_elided():
    formatted = FormattedValue("42.0", (Span(2, 4),))
    assert _elided_spans(formatted, "42.0", Qt.TextElideMode.ElideRight) == (Span(2, 4),)


def test_right_elision_drops_a_span_past_the_visible_prefix():
    formatted = FormattedValue("42.0", (Span(2, 4),))
    assert _elided_spans(formatted, "42\u2026", Qt.TextElideMode.ElideRight) == ()


def test_right_elision_clamps_a_partially_visible_span():
    formatted = FormattedValue("42.0", (Span(2, 4),))
    assert _elided_spans(formatted, "42.\u2026", Qt.TextElideMode.ElideRight) == (Span(2, 3),)


def test_left_and_middle_elision_drop_spans():
    formatted = FormattedValue("42.0", (Span(2, 4),))
    assert _elided_spans(formatted, "\u202642", Qt.TextElideMode.ElideLeft) == ()
    assert _elided_spans(formatted, "4\u20260", Qt.TextElideMode.ElideMiddle) == ()


# ---------------------------------------------------------------------------
# Paint-level behaviour
# ---------------------------------------------------------------------------


def test_partial_span_paints_digits_and_trailing_zero_in_different_colors(qapp):
    model, index = _prepared(JsonType.FLOAT, mpq(42))
    colors = _painted_colors(_render(index))

    base = _color_name(LIGHT_DEFAULT.types[JsonType.FLOAT].fg)
    muted = _color_name(LIGHT_DEFAULT.types[JsonType.NULL].fg)
    assert colors.get(base, 0) > 0
    assert colors.get(muted, 0) > 0


def test_no_span_value_paints_only_the_type_foreground(qapp):
    model, index = _prepared(JsonType.FLOAT, mpq(7, 2))
    colors = _painted_colors(_render(index))

    base = _color_name(LIGHT_DEFAULT.types[JsonType.FLOAT].fg)
    muted = _color_name(LIGHT_DEFAULT.types[JsonType.NULL].fg)
    assert colors.get(base, 0) > 0
    assert colors.get(muted, 0) == 0


def test_selected_row_paints_spans_with_the_selection_foreground(qapp):
    model, index = _prepared(JsonType.FLOAT, mpq(42))
    colors = _painted_colors(_render(index, selected=True))

    assert colors.get("#0a0b0c", 0) > 0
    assert colors.get(_color_name(LIGHT_DEFAULT.types[JsonType.NULL].fg), 0) == 0


def test_right_to_left_alignment_paints_the_spanned_value(qapp):
    model, index = _prepared(JsonType.FLOAT, mpq(42))
    colors = _painted_colors(
        _render(
            index,
            direction=Qt.LayoutDirection.RightToLeft,
            alignment=Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
        )
    )

    base = _color_name(LIGHT_DEFAULT.types[JsonType.FLOAT].fg)
    assert colors.get(base, 0) > 0
    assert sum(count for name, count in colors.items() if name != _color_name(_WHITE)) > 0


def test_elided_span_paint_does_not_crash_or_paint_an_unseen_span(qapp):
    model, index = _prepared(JsonType.FLOAT, mpq(42))
    # A very narrow cell elides to a prefix that excludes the trailing ``.0``.
    colors = _painted_colors(_render(index, width=22, point_size=18))

    muted = _color_name(LIGHT_DEFAULT.types[JsonType.NULL].fg)
    assert colors.get(muted, 0) == 0


# ---------------------------------------------------------------------------
# Spanned text uses the native text geometry
# ---------------------------------------------------------------------------


def test_round_float_span_uses_the_plain_text_geometry(qapp):
    _span_model, spanned = _prepared(JsonType.FLOAT, mpq(3))
    _plain_model, plain = _prepared(JsonType.FLOAT, mpq("3.5"))

    assert _ink_bounds(_render(spanned)) == _ink_bounds(_render(plain))


def test_datetime_offset_span_uses_the_plain_text_geometry(qapp):
    _span_model, spanned = _prepared(JsonType.DATETIMEZONE, "2024-06-01T12:34:56+00:00")
    _plain_model, plain = _prepared(JsonType.DATETIMEZONE, "2024-06-01T12:34:56+05:30")

    assert _ink_bounds(_render(spanned)) == _ink_bounds(_render(plain))


def test_selection_does_not_shift_spanned_text(qapp):
    _model, index = _prepared(JsonType.FLOAT, mpq(3))
    unselected = _ink_bounds(_render(index))
    selected = _ink_bounds(_render(index, selected=True))

    assert selected == unselected


@pytest.mark.parametrize(
    "direction,alignment",
    [
        (Qt.LayoutDirection.LeftToRight, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
        (Qt.LayoutDirection.RightToLeft, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
    ],
)
def test_rtl_spanned_text_matches_plain_geometry(qapp, direction, alignment):
    _span_model, spanned = _prepared(JsonType.FLOAT, mpq(3))
    _plain_model, plain = _prepared(JsonType.FLOAT, mpq("3.5"))

    assert _ink_bounds(_render(spanned, direction=direction, alignment=alignment)) == _ink_bounds(
        _render(plain, direction=direction, alignment=alignment)
    )


def test_elided_span_keeps_the_plain_left_inset(qapp):
    _span_model, spanned = _prepared(JsonType.FLOAT, mpq(1234))
    _plain_model, plain = _prepared(JsonType.FLOAT, mpq("1234.5"))

    span_bounds = _ink_bounds(_render(spanned, width=40, point_size=18))
    plain_bounds = _ink_bounds(_render(plain, width=40, point_size=18))
    assert span_bounds is not None
    assert plain_bounds is not None
    assert span_bounds[0] == plain_bounds[0]
    assert span_bounds[1] == plain_bounds[1]

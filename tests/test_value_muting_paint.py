"""Paint-level tests for whole-value muting and its precedence rules."""

from __future__ import annotations

from dataclasses import replace

import pytest
from gmpy2 import mpq
from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtGui import QImage, QPainter, QPalette
from PySide6.QtWidgets import QStyle, QStyleOptionViewItem

from core.raw_numeric import RawNumericValue
from delegates.value import ValueDelegate
from themes import LIGHT_DEFAULT, parse_theme_mapping
from themes.spec import TypeStyle
from tree.model import JsonTreeModel
from tree.types import JsonType
from units.number_affix import AffixKind, NumberAffix

_UNSET = object()


def _prepared(data, json_type: JsonType | None = None, value=_UNSET):
    model = JsonTreeModel(data)
    if json_type is not None:
        type_index = model.index(0, 1, QModelIndex())
        assert model.setData(type_index, json_type, Qt.ItemDataRole.EditRole)
        if value is not _UNSET:
            value_index = model.index(0, 2, QModelIndex())
            assert model.setData(value_index, value, Qt.ItemDataRole.EditRole)
    return model, model.index(0, 2, QModelIndex())


def _style_for(model: JsonTreeModel, delegate: ValueDelegate) -> QStyleOptionViewItem:
    option = QStyleOptionViewItem()
    delegate.initStyleOption(option, model.index(0, 2, QModelIndex()))
    return option


def _text_color(option: QStyleOptionViewItem):
    return option.palette.color(QPalette.ColorRole.Text)


MUTED_CASES = [
    ("null", lambda: _prepared({"v": None})),
    ("empty text", lambda: _prepared({"v": ""})),
    ("empty array", lambda: _prepared({"v": []})),
    ("empty object", lambda: _prepared({"v": {}})),
    ("zero integer", lambda: _prepared({"v": 0})),
    ("zero float", lambda: _prepared({"v": None}, JsonType.FLOAT, mpq(0))),
    ("false", lambda: _prepared({"v": False})),
    ("zero percent", lambda: _prepared({"v": None}, JsonType.PERCENT, mpq(0))),
]


@pytest.mark.parametrize("label,factory", MUTED_CASES, ids=[case[0] for case in MUTED_CASES])
def test_whole_value_muted_values_use_null_foreground_and_italic(label, factory, qapp):
    model, _index = factory()
    delegate = ValueDelegate(theme=LIGHT_DEFAULT)
    option = _style_for(model, delegate)

    null_style = LIGHT_DEFAULT.types[JsonType.NULL]
    assert null_style.fg is not None
    assert _text_color(option) == null_style.fg
    assert option.font.italic() is True


def test_missing_null_foreground_falls_back_to_palette_base_fg(qapp):
    theme = replace(
        LIGHT_DEFAULT,
        types={**LIGHT_DEFAULT.types, JsonType.NULL: TypeStyle(fg=None, italic=True)},
    )
    model, _index = _prepared({"v": None})
    option = _style_for(model, ValueDelegate(theme=theme))

    assert _text_color(option) == theme.palette.base_fg
    assert option.font.italic() is True


@pytest.mark.parametrize("label,factory", MUTED_CASES, ids=[case[0] for case in MUTED_CASES])
def test_selected_row_uses_selection_foreground_not_muted(label, factory, qapp):
    model, _index = factory()
    delegate = ValueDelegate(theme=LIGHT_DEFAULT)
    option = QStyleOptionViewItem()
    option.state |= QStyle.StateFlag.State_Selected
    delegate.initStyleOption(option, model.index(0, 2, QModelIndex()))

    null_style = LIGHT_DEFAULT.types[JsonType.NULL]
    assert _text_color(option) != null_style.fg


def test_validation_foreground_overrides_muted_value(qapp):
    model, value_index = _prepared({"v": 0})
    model.set_issue_index_provider(lambda _path: "error")
    delegate = ValueDelegate(theme=LIGHT_DEFAULT)
    option = QStyleOptionViewItem()
    delegate.initStyleOption(option, value_index)

    error_fg = LIGHT_DEFAULT.palette.validation.error_fg
    assert error_fg is not None
    assert _text_color(option) == error_fg
    # Validation wins over the muted appearance, including its italic.
    assert option.font.italic() is not True


def test_validation_badge_paints_with_validation_foreground(monkeypatch, qapp):
    model, value_index = _prepared({"v": None})
    model.set_issue_index_provider(lambda _path: "warning")
    delegate = ValueDelegate(theme=LIGHT_DEFAULT)

    seen: dict[str, object] = {}

    def _capture(painter, option, severity, theme):
        seen["severity"] = severity
        seen["color"] = option.palette.color(QPalette.ColorRole.Text)

    monkeypatch.setattr("delegates.value.draw_severity_badge", _capture)
    image = QImage(40, 20, QImage.Format.Format_ARGB32)
    painter = QPainter(image)
    try:
        delegate.paint(painter, QStyleOptionViewItem(), value_index)
    finally:
        painter.end()

    assert seen["severity"] == "warning"
    assert seen["color"] == LIGHT_DEFAULT.palette.validation.warning_fg


EXCLUDED_CASES = [
    ("whitespace-only string", lambda: _prepared({"v": "   "}), JsonType.WS_STRING),
    (
        "zero currency",
        lambda: _prepared(
            {"v": None},
            JsonType.INTEGER_CURRENCY,
            NumberAffix(AffixKind.CURRENCY, "$", False, 0),
        ),
        JsonType.INTEGER_CURRENCY,
    ),
    (
        "zero units",
        lambda: _prepared(
            {"v": None},
            JsonType.FLOAT_UNITS,
            NumberAffix(AffixKind.UNITS, "kg", True, mpq(0)),
        ),
        JsonType.FLOAT_UNITS,
    ),
    (
        "raw numeric",
        lambda: _prepared({"v": None}, JsonType.FLOAT, RawNumericValue("31e-327018450730")),
        JsonType.RAW_FLOAT,
    ),
]


@pytest.mark.parametrize(
    "label,factory,json_type",
    EXCLUDED_CASES,
    ids=[case[0] for case in EXCLUDED_CASES],
)
def test_excluded_values_keep_their_type_style(label, factory, json_type, qapp):
    model, _index = factory()
    delegate = ValueDelegate(theme=LIGHT_DEFAULT)
    option = _style_for(model, delegate)

    style = LIGHT_DEFAULT.types[json_type]
    assert style.fg is not None
    assert _text_color(option) == style.fg
    assert option.font.italic() is style.italic

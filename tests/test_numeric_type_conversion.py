"""Numeric type conversion and decimal-only editor behavior."""

from __future__ import annotations

import pytest
from gmpy2 import mpq
from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtWidgets import QStyleOptionViewItem, QWidget

from core.safe_mpq import parse_mpq, safe_mpq_from_text
from delegates.edit_context import DefaultEditContext
from delegates.value import ValueDelegate
from documents.controllers.number_types import would_drop_fraction_on_type_change
from documents.tab import JsonTab
from editors.factory import create_value_editor, set_value_editor_data, set_value_model_data
from editors.inline.mpq_spinbox import QMpqSpinBox
from themes import LIGHT_DEFAULT
from tree.item_coercion import coerce_value_for_type
from tree.model import JsonTreeModel
from tree.types import JsonType


def _coerce(target: JsonType, value, old_type: JsonType):
    ok, result = coerce_value_for_type(target, value, strict=False, old_type=old_type)
    assert ok, f"coercion {old_type!r} -> {target!r} failed for {value!r}"
    return result


def _item(value, json_type: JsonType):
    model = JsonTreeModel({"v": None})
    type_idx = model.index(0, 1, QModelIndex())
    value_idx = model.index(0, 2, QModelIndex())
    assert model.setData(type_idx, json_type, Qt.ItemDataRole.EditRole)
    assert model.setData(value_idx, value, Qt.ItemDataRole.EditRole)
    return model.get_item(model.index(0, 0, QModelIndex()))


def _has_only_two_and_five_factors(value: mpq) -> bool:
    denominator = value.denominator
    while denominator % 2 == 0:
        denominator //= 2
    while denominator % 5 == 0:
        denominator //= 5
    return denominator == 1


# ---------------------------------------------------------------------------
# 2.1  Numeric type conversion
# ---------------------------------------------------------------------------


def test_integer_to_percent_divides_by_100():
    assert _coerce(JsonType.PERCENT, 3, JsonType.INTEGER) == mpq("0.03")


def test_percent_to_integer_multiplies_and_truncates_toward_zero():
    assert _coerce(JsonType.INTEGER, mpq("0.03"), JsonType.PERCENT) == 3
    assert _coerce(JsonType.INTEGER, mpq("0.3333"), JsonType.PERCENT) == 33
    assert _coerce(JsonType.INTEGER, mpq("-0.3333"), JsonType.PERCENT) == -33


def test_float_and_percent_keep_the_value():
    assert _coerce(JsonType.PERCENT, mpq("1.2"), JsonType.FLOAT) == mpq("1.2")
    assert _coerce(JsonType.FLOAT, mpq("1.2"), JsonType.PERCENT) == mpq("1.2")


def test_negative_and_out_of_range_values_survive():
    assert _coerce(JsonType.PERCENT, -3, JsonType.INTEGER) == mpq("-0.03")
    assert _coerce(JsonType.INTEGER, mpq("-0.03"), JsonType.PERCENT) == -3
    assert _coerce(JsonType.PERCENT, 150, JsonType.INTEGER) == mpq("1.5")
    assert _coerce(JsonType.INTEGER, mpq("1.5"), JsonType.PERCENT) == 150


def test_zero_round_trips_through_every_numeric_type():
    assert _coerce(JsonType.PERCENT, 0, JsonType.INTEGER) == 0
    assert _coerce(JsonType.INTEGER, mpq(0), JsonType.PERCENT) == 0
    assert _coerce(JsonType.FLOAT, mpq(0), JsonType.PERCENT) == 0
    assert _coerce(JsonType.PERCENT, mpq(0), JsonType.FLOAT) == 0


def test_would_drop_fraction_scales_percent_before_testing():
    assert would_drop_fraction_on_type_change(_item(mpq("0.03"), JsonType.PERCENT), JsonType.INTEGER) is False
    assert would_drop_fraction_on_type_change(_item(mpq("0.3333"), JsonType.PERCENT), JsonType.INTEGER) is True
    assert would_drop_fraction_on_type_change(_item(mpq("1.2"), JsonType.FLOAT), JsonType.INTEGER) is True


def test_numeric_type_change_is_one_undo_step(qtbot):
    tab = JsonTab(lambda *_: None, data={"v": 3})
    qtbot.addWidget(tab)
    type_idx = tab.model.index(0, 1, QModelIndex())
    item = tab.model.get_item(tab.model.index(0, 0, QModelIndex()))

    tab.editing.commands.push_change_type(type_idx, JsonType.PERCENT)
    assert item.json_type is JsonType.PERCENT
    assert item.value == mpq("0.03")
    assert tab.undo_stack.count() == 1

    tab.undo_stack.undo()
    assert item.json_type is JsonType.INTEGER
    assert item.value == 3


# ---------------------------------------------------------------------------
# 2.3  String rationals round through Python float precision
# ---------------------------------------------------------------------------


def test_string_rational_rounds_to_float_precision():
    assert _coerce(JsonType.FLOAT, "1/3", JsonType.STRING) == mpq("0.3333333333333333")
    assert _coerce(JsonType.PERCENT, "1/3", JsonType.STRING) == mpq("0.3333333333333333")


def test_terminating_string_rational_stays_exact():
    assert _coerce(JsonType.FLOAT, "1/8", JsonType.STRING) == mpq(1, 8)
    assert _coerce(JsonType.PERCENT, "1/8", JsonType.STRING) == mpq(1, 8)


def test_rounded_rational_has_a_finite_decimal_denominator():
    for target in (JsonType.FLOAT, JsonType.PERCENT):
        result = _coerce(target, "1/3", JsonType.STRING)
        assert isinstance(result, mpq)
        assert _has_only_two_and_five_factors(result)
        assert result == mpq("0.3333333333333333")


# ---------------------------------------------------------------------------
# 2.2  Decimal-only FLOAT and PERCENT editors
# ---------------------------------------------------------------------------


def _make_editor(json_type: JsonType, value):
    model = JsonTreeModel({"v": None})
    type_idx = model.index(0, 1, QModelIndex())
    value_idx = model.index(0, 2, QModelIndex())
    assert model.setData(type_idx, json_type, Qt.ItemDataRole.EditRole)
    assert model.setData(value_idx, value, Qt.ItemDataRole.EditRole)

    delegate = ValueDelegate(theme=LIGHT_DEFAULT, edit_context=DefaultEditContext())
    parent = QWidget()
    editor = create_value_editor(delegate, parent, QStyleOptionViewItem(), value_idx)
    assert isinstance(editor, QMpqSpinBox)
    set_value_editor_data(delegate, editor, value_idx)
    return model, value_idx, delegate, editor, parent


@pytest.mark.parametrize("json_type", [JsonType.FLOAT, JsonType.PERCENT])
def test_numeric_editor_rejects_rational_text(json_type):
    original = mpq("0.25") if json_type is JsonType.PERCENT else mpq("3/2")
    _model, _idx, _delegate, editor, _parent = _make_editor(json_type, original)
    assert editor.allowFraction() is False

    before = editor.value()
    editor.lineEdit().setText("1/3")
    editor.lineEditEditingFinalize()
    assert editor.value() == before

    editor.lineEdit().setText("100/3")
    editor.lineEditEditingFinalize()
    assert editor.value() == before


@pytest.mark.parametrize("json_type", [JsonType.FLOAT, JsonType.PERCENT])
def test_numeric_editor_accepts_decimal_and_scientific_text(json_type):
    _model, _idx, _delegate, editor, _parent = _make_editor(
        json_type, mpq("0.25") if json_type is JsonType.PERCENT else mpq(0)
    )

    editor.lineEdit().setText("33.33" if json_type is JsonType.PERCENT else "1.25")
    editor.lineEditEditingFinalize()
    expected = mpq("33.33") if json_type is JsonType.PERCENT else mpq("1.25")
    assert editor.value() == expected

    editor.lineEdit().setText("1e2")
    editor.lineEditEditingFinalize()
    assert editor.value() == 100


def test_parsing_helpers_still_accept_fractions():
    assert safe_mpq_from_text("1/3") == mpq(1, 3)
    assert parse_mpq("1/3").value == mpq(1, 3)


# ---------------------------------------------------------------------------
# 2.4 / 2.5  Editor range and fidelity
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("percent", ["1.2", "-1.2"])
def test_percent_editor_range_includes_the_current_value(percent):
    model, value_idx, delegate, editor, _parent = _make_editor(JsonType.PERCENT, mpq(percent))
    points = mpq(percent) * 100
    assert editor.value() == points
    assert editor.lineEdit().text() == f"{points}%"
    assert editor.minimum() <= points <= editor.maximum()

    set_value_model_data(delegate, editor, model, value_idx)
    item = model.get_item(model.index(0, 0, QModelIndex()))
    assert item.value == mpq(percent)


def test_percent_editor_shows_full_stored_value_while_preview_rounds():
    from tree.formatting.value_view import format_value

    model, value_idx, _delegate, editor, _parent = _make_editor(JsonType.PERCENT, mpq("0.123456789"))
    assert editor.lineEdit().text() == "12.3456789%"
    assert format_value(mpq("0.123456789"), JsonType.PERCENT).text == "12.35%"


def test_float_editor_shows_every_stored_digit():
    value = mpq("123456789.123456789")
    model, value_idx, delegate, editor, _parent = _make_editor(JsonType.FLOAT, value)
    assert editor.lineEdit().text() == "123456789.123456789"
    assert editor.value() == value

    set_value_model_data(delegate, editor, model, value_idx)
    item = model.get_item(model.index(0, 0, QModelIndex()))
    assert item.value == value

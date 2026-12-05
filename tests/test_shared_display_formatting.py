"""The model DisplayRole and the value delegate share one formatter."""

from __future__ import annotations

from gmpy2 import mpq
from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtWidgets import QStyleOptionViewItem

from delegates.value import ValueDelegate
from tree.formatting.value_view import format_value
from tree.model import JsonTreeModel


def _row(model: JsonTreeModel, row: int = 0):
    name = model.index(row, 0, QModelIndex())
    value = model.index(row, 2, QModelIndex())
    return model.get_item(name), value


def _delegate_text(value_index) -> str:
    delegate = ValueDelegate()
    option = QStyleOptionViewItem()
    delegate.initStyleOption(option, value_index)
    return option.text


def _assert_agreement(model: JsonTreeModel, row: int = 0) -> str:
    item, value_index = _row(model, row)
    expected = format_value(item.value, item.json_type, item=item).text
    display = model.data(value_index, Qt.ItemDataRole.DisplayRole)
    assert display == expected
    assert _delegate_text(value_index) == expected
    return expected


def test_agreement_for_empty_containers(qtbot):
    model = JsonTreeModel({"arr": [], "obj": {}})
    assert _assert_agreement(model, 0) == "[]"
    assert _assert_agreement(model, 1) == "{}"


def test_agreement_for_non_empty_container(qtbot):
    model = JsonTreeModel({"arr": [1, 2, 3]})
    assert _assert_agreement(model) == "[3 items]  1, 2, 3"


def test_agreement_for_percent_and_round_float(qtbot):
    model = JsonTreeModel({"ratio": mpq(1, 2)})
    assert _assert_agreement(model) == "50%"

    model = JsonTreeModel({"n": mpq(42)})
    type_index = model.index(0, 1, QModelIndex())
    assert model.setData(type_index, "float", Qt.ItemDataRole.EditRole)
    assert _assert_agreement(model) == "42.0"


def test_agreement_for_null_and_empty_text(qtbot):
    model = JsonTreeModel({"n": None})
    assert _assert_agreement(model) == "null"

    model = JsonTreeModel({"s": ""})
    assert _assert_agreement(model) == "<empty>"

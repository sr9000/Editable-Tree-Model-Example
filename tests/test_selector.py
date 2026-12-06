"""Tests for the canonical zero-based node selector."""

from __future__ import annotations

from tree.model import JsonTreeModel
from tree.selector import selector_for_item


def _model() -> JsonTreeModel:
    return JsonTreeModel(
        {
            "a": [{"b": 1}, {"c": 2}],
            "the key": 3,
            "back\\slash": 4,
            'quote"key': 5,
            "1abc": 6,
        }
    )


def test_root_selector_is_dollar():
    model = _model()
    assert selector_for_item(model.root_item) == "$"


def test_nested_object_and_array_steps():
    model = _model()
    a = model.root_item.child(0)
    first = a.child(0)
    b = first.child(0)

    assert selector_for_item(a) == "$.a"
    assert selector_for_item(first) == "$.a[0]"
    assert selector_for_item(b) == "$.a[0].b"


def test_non_identifier_name_is_bracketed():
    model = _model()
    assert selector_for_item(model.root_item.child(1)) == '$["the key"]'
    assert selector_for_item(model.root_item.child(4)) == '$["1abc"]'


def test_backslash_and_quote_are_escaped():
    model = _model()
    assert selector_for_item(model.root_item.child(2)) == '$["back\\\\slash"]'
    assert selector_for_item(model.root_item.child(3)) == '$["quote\\"key"]'


def test_selectors_stay_zero_based_when_display_base_is_one():
    model = _model()
    model.set_array_index_base(1)
    a = model.root_item.child(0)

    assert selector_for_item(a.child(0)) == "$.a[0]"
    assert selector_for_item(a.child(1)) == "$.a[1]"

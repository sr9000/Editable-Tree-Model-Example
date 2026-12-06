"""Tests for the canonical zero-based node selector."""

from __future__ import annotations

import pytest

from tree.model import JsonTreeModel
from tree.selector import (
    SelectorError,
    SelectorIndexStep,
    SelectorKeyStep,
    parse_selector,
    resolve_selector,
    selector_for_item,
)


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


def test_parse_selector_root_has_no_steps():
    assert parse_selector("$") == ()
    assert parse_selector("  $  ") == ()


def test_parse_selector_identifier_steps():
    assert parse_selector("$.a.b") == (SelectorKeyStep("a"), SelectorKeyStep("b"))


def test_parse_selector_quoted_keys():
    assert parse_selector('$["the key"]') == (SelectorKeyStep("the key"),)
    assert parse_selector('$["back\\\\slash"]') == (SelectorKeyStep("back\\slash"),)
    assert parse_selector('$["quote\\"key"]') == (SelectorKeyStep('quote"key'),)
    assert parse_selector('$[""]') == (SelectorKeyStep(""),)


def test_parse_selector_index_steps_are_zero_based():
    assert parse_selector("$.a[0].b") == (
        SelectorKeyStep("a"),
        SelectorIndexStep(0),
        SelectorKeyStep("b"),
    )
    assert parse_selector("$[12]") == (SelectorIndexStep(12),)


@pytest.mark.parametrize(
    "text",
    [
        "",
        "a.b",
        "$.a x",
        "$.",
        "$[abc]",
        "$[-1]",
        "$[]",
        '$["unterminated]',
        '$["bad"',
        '$["bad"x]',
        '$["bad\\q"]',
    ],
)
def test_parse_selector_rejects_malformed_input(text):
    with pytest.raises(SelectorError):
        parse_selector(text)


def test_resolve_selector_returns_zero_based_paths():
    model = _model()

    assert resolve_selector(model.root_item, "$") == ()
    assert resolve_selector(model.root_item, "$.a") == (0,)
    assert resolve_selector(model.root_item, "$.a[1].c") == (0, 1, 0)
    assert resolve_selector(model.root_item, '$["the key"]') == (1,)
    assert resolve_selector(model.root_item, '$["back\\\\slash"]') == (2,)
    assert resolve_selector(model.root_item, '$["quote\\"key"]') == (3,)
    assert resolve_selector(model.root_item, '$["1abc"]') == (4,)


def item_at_path(model: JsonTreeModel, path: tuple[int, ...]):
    item = model.root_item
    for row in path:
        item = item.child(row)
    return item


def test_resolve_selector_round_trips_every_node():
    model = _model()

    def walk(item):
        yield item
        for child in item.child_items:
            yield from walk(child)

    for item in walk(model.root_item):
        path = resolve_selector(model.root_item, selector_for_item(item))
        assert item_at_path(model, path) is item


def test_resolve_selector_reports_missing_key():
    model = _model()
    with pytest.raises(SelectorError, match="missing key"):
        resolve_selector(model.root_item, "$.missing")


def test_resolve_selector_reports_out_of_range_index():
    model = _model()
    with pytest.raises(SelectorError, match="out of range"):
        resolve_selector(model.root_item, "$.a[5]")


def test_resolve_selector_reports_wrong_container_types():
    model = _model()
    with pytest.raises(SelectorError, match="cannot address"):
        resolve_selector(model.root_item, "$[0]")
    with pytest.raises(SelectorError, match="cannot address"):
        resolve_selector(model.root_item, "$.a.b")

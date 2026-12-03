from __future__ import annotations

from documents.controllers.navigation_paths import (
    ComparisonPath,
    IndexStep,
    KeyStep,
    apply_steps,
    first_step_child_row,
    item_at,
    relative_steps,
)
from documents.tab import JsonTab


def _make_tab(qtbot, data):
    tab = JsonTab(lambda *_: None, data=data)
    qtbot.addWidget(tab)
    return tab


def test_relative_steps_use_key_names_not_row_order(qtbot):
    tab = _make_tab(
        qtbot,
        {
            "a": {"b": {"c": {"x": 1}, "d": 2}},
            "e": {"d": 3, "c": {"x": 9}},
        },
    )

    steps = relative_steps(tab, (0, 0), (0, 0, 0, 0))
    assert steps == (KeyStep("c"), KeyStep("x"))

    # ``e`` stores the same keys in a different order.
    assert apply_steps(tab, (1,), steps) == (1, 1, 0)


def test_relative_steps_use_array_indices(qtbot):
    tab = _make_tab(qtbot, {"a": [{"x": 1}, {"x": 2}]})

    steps = relative_steps(tab, (0, 0), (0, 0, 0))
    assert steps == (KeyStep("x"),)
    assert apply_steps(tab, (0, 1), steps) == (0, 1, 0)


def test_relative_and_apply_steps_mix_array_and_object_levels(qtbot):
    tab = _make_tab(
        qtbot,
        {
            "a": [{"b": {"c": 1}}],
            "z": [{"b": {"c": 2}}],
        },
    )

    steps = relative_steps(tab, (0,), (0, 0, 0, 0))
    assert steps == (IndexStep(0), KeyStep("b"), KeyStep("c"))
    assert apply_steps(tab, (1,), steps) == (1, 0, 0, 0)


def test_apply_steps_stops_at_the_deepest_existing_prefix(qtbot):
    tab = _make_tab(
        qtbot,
        {
            "a": {"b": {"c": {"d": 1}}},
            "e": {"b": {"c": {}}},
        },
    )

    steps = relative_steps(tab, (0,), (0, 0, 0, 0))
    assert steps == (KeyStep("b"), KeyStep("c"), KeyStep("d"))
    assert apply_steps(tab, (1,), steps) == (1, 0, 0)


def test_apply_steps_stops_on_type_mismatch(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": {"c": 1}}, "e": [10, 20]})

    steps = relative_steps(tab, (0,), (0, 0, 0))
    assert steps == (KeyStep("b"), KeyStep("c"))
    assert apply_steps(tab, (1,), steps) == (1,)


def test_first_step_child_row_and_item_at_root(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}, "c": 2})

    root = item_at(tab, ())
    assert root is tab.model.root_item
    assert first_step_child_row(root, KeyStep("c")) == 1
    assert first_step_child_row(root, KeyStep("missing")) is None
    assert first_step_child_row(root, IndexStep(0)) is None


def test_comparison_path_record_is_typed(qtbot):
    comparison = ComparisonPath(anchor_depth=2, steps=(KeyStep("c"), IndexStep(1)))
    assert comparison.anchor_depth == 2
    assert comparison.steps == (KeyStep("c"), IndexStep(1))

from __future__ import annotations

import copy

from PySide6.QtCore import QEvent, QItemSelectionModel, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QAbstractItemView, QApplication

from documents.controllers import navigation as navigation_module
from documents.controllers.navigation_paths import KeyStep
from documents.tab import JsonTab
from state.display_preferences import set_array_index_base


def _make_tab(qtbot, data, *, show_root: bool = True, statuses=None, read_only=False):
    if statuses is None:
        tab = JsonTab(lambda *_: None, data=data, show_root=show_root)
    else:
        tab = JsonTab(
            None,
            lambda message, _timeout=0: statuses.append(message),
            data=data,
            show_root=show_root,
        )
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    tab.editability.set_read_only(read_only)
    QApplication.processEvents()
    return tab


def _select(tab: JsonTab, *path: int) -> None:
    index = tab.view_controller.index_from_path(path)
    assert index.isValid(), path
    view_index = tab.view_controller.source_to_view(index)
    selection_model = tab.view.selectionModel()
    selection_model.setCurrentIndex(
        view_index,
        QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows,
    )
    QApplication.processEvents()


def _path(tab: JsonTab):
    return tab.view_controller.current_path()


def _history_paths(tab: JsonTab):
    return [entry.path for entry in tab.navigation.history.entries]


def test_next_sibling_and_bubble_to_parents_next_sibling(qtbot):
    tab = _make_tab(qtbot, {"a": {"x": 1}, "b": 2, "c": 3})

    _select(tab, 0, 0)
    assert tab.navigation.go_next_sibling()
    assert _path(tab) == (1,)

    _select(tab, 1)
    assert tab.navigation.go_next_sibling()
    assert _path(tab) == (2,)

    _select(tab, 2)
    assert tab.navigation.go_next_sibling() is False
    assert _path(tab) == (2,)


def test_previous_sibling_backs_up_to_parent_then_previous(qtbot):
    tab = _make_tab(qtbot, {"z": 0, "a": {"x": 1, "y": 2}})

    _select(tab, 1, 0)
    assert tab.navigation.go_previous_sibling()
    assert _path(tab) == (1,)

    assert tab.navigation.go_previous_sibling()
    assert _path(tab) == (0,)

    _select(tab, 0)
    assert tab.navigation.go_previous_sibling()
    assert _path(tab) == ()


def test_go_to_parent_and_root_noop(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}})

    _select(tab, 0, 0)
    assert tab.navigation.go_to_parent()
    assert _path(tab) == (0,)

    _select(tab, 0)
    assert tab.navigation.go_to_parent()
    assert _path(tab) == ()

    assert tab.navigation.go_to_parent() is False
    assert _path(tab) == ()


def test_first_and_last_sibling_of_current_parent(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2, "c": 3, "d": 4})

    _select(tab, 2)
    assert tab.navigation.go_first_sibling()
    assert _path(tab) == (0,)
    assert tab.navigation.go_last_sibling()
    assert _path(tab) == (3,)


def test_first_and_last_sibling_on_top_level_without_root_row(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2, "c": 3}, show_root=False)

    _select(tab, 1)
    assert tab.navigation.go_first_sibling()
    assert _path(tab) == (0,)
    assert tab.navigation.go_last_sibling()
    assert _path(tab) == (2,)


def test_first_and_last_sibling_at_root_is_noop(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})

    _select(tab)
    history_before = _history_paths(tab)
    assert tab.navigation.go_first_sibling() is False
    assert tab.navigation.go_last_sibling() is False
    assert _path(tab) == ()
    assert _history_paths(tab) == history_before


def test_structural_jumps_are_blocked_while_filtering(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": 1, "b": 2, "c": 3}, statuses=statuses)

    _select(tab, 1)
    tab.search_edit.setText("b")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    assert tab.navigation.go_next_sibling() is False
    assert tab.navigation.go_previous_sibling() is False
    assert tab.navigation.go_to_parent() is False
    assert tab.navigation.go_first_sibling() is False
    assert tab.navigation.go_last_sibling() is False
    assert "Clear filter to navigate" in statuses


def test_ten_row_jump_moves_and_clamps_and_records_once(qtbot):
    data = {f"k{i:02d}": i for i in range(30)}
    tab = _make_tab(qtbot, data)

    _select(tab, 0)
    tab.navigation.record_current_path()
    before = len(tab.navigation.history.entries)
    assert tab.navigation.jump_ten_rows(up=False)
    assert _path(tab) == (10,)
    assert len(tab.navigation.history.entries) == before + 1

    assert tab.navigation.jump_ten_rows(up=False)
    assert _path(tab) == (20,)
    assert tab.navigation.jump_ten_rows(up=False)
    assert _path(tab) == (29,)

    assert tab.navigation.jump_ten_rows(up=True)
    assert _path(tab) == (19,)


def test_ten_row_jump_operates_inside_filtered_view(qtbot):
    data = {f"keep{i:02d}": i for i in range(30)}
    data.update({"drop": 1})
    tab = _make_tab(qtbot, data)
    tab.search_edit.setText("keep")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    # Pick the first visible match and jump ten visible rows down.
    first = tab.view.model().index(0, 0)
    selection_model = tab.view.selectionModel()
    selection_model.setCurrentIndex(first, QItemSelectionModel.SelectionFlag.ClearAndSelect)
    QApplication.processEvents()
    before = _path(tab)
    assert tab.navigation.jump_ten_rows(up=False)
    after = _path(tab)
    assert after != before
    assert len(tab.navigation.history.entries) >= 1


def test_history_back_forward_and_forward_truncation(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2, "c": 3})

    _select(tab, 0)
    assert tab.navigation.go_next_sibling()
    assert _path(tab) == (1,)
    assert tab.navigation.history_back()
    assert _path(tab) == (0,)
    assert tab.navigation.history_forward()
    assert _path(tab) == (1,)

    assert tab.navigation.history_back()
    assert _path(tab) == (0,)
    assert tab.navigation.go_next_sibling()
    assert _path(tab) == (1,)
    assert tab.navigation.history.can_forward is False


def test_history_cap_and_consecutive_deduplication(qtbot):
    data = {f"k{i}": i for i in range(150)}
    tab = _make_tab(qtbot, data)

    for row in range(150):
        _select(tab, row)
        tab.navigation.record_current_path()
    assert len(tab.navigation.history.entries) <= 100
    assert len(tab.navigation.history.entries) == 100

    _select(tab, 149)
    tab.navigation.record_current_path()
    _select(tab, 149)
    tab.navigation.record_current_path()
    assert _history_paths(tab)[-1] == (149,)
    assert _history_paths(tab).count((149,)) == 1


def test_history_skips_deleted_node(qtbot):
    tab = _make_tab(qtbot, {"a": {"x": 1}, "b": 2})

    _select(tab, 0, 0)
    assert tab.navigation.go_next_sibling()
    assert _path(tab) == (1,)
    assert tab.navigation.history_back()
    assert _path(tab) == (0, 0)

    # Delete the recorded "b" row and move back to the deleted entry.
    b_index = tab.view_controller.index_from_path((1,))
    assert tab.editing.commands.push_remove_rows([b_index])
    tab.view.setCurrentIndex(tab.view_controller.source_to_view(tab.view_controller.index_from_path((0, 0))))
    QApplication.processEvents()

    assert tab.navigation.history_forward() is False
    assert _path(tab) == (0, 0)
    tab.undo_stack.undo()
    QApplication.processEvents()


def test_model_reset_clears_and_seeds_history(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    tab.navigation.record_current_path()
    assert _history_paths(tab)

    tab.model.modelReset.emit()
    QApplication.processEvents()
    QApplication.processEvents()
    assert _history_paths(tab) in ([], [(0,)])


def test_smart_row_run_records_origin_crossing_and_final(qtbot):
    # Flattened visible order: a, a.x, a.y, b, b.z
    tab = _make_tab(qtbot, {"a": {"x": 1, "y": 2}, "b": {"z": 3}})
    _select(tab, 0, 0)
    history_before = len(tab.navigation.history.entries)

    assert tab.navigation.handle_arrow_navigation(Qt.Key.Key_Down, Qt.KeyboardModifier.NoModifier)
    assert tab.navigation.handle_arrow_navigation(Qt.Key.Key_Down, Qt.KeyboardModifier.NoModifier)
    assert tab.navigation.handle_arrow_navigation(Qt.Key.Key_Down, Qt.KeyboardModifier.NoModifier)
    assert _path(tab) == (1, 0)
    tab.navigation.finish_run()

    recorded = _history_paths(tab)[history_before:]
    assert (0, 0) in recorded
    assert (1,) in recorded
    assert (1, 0) in recorded


def test_column_move_does_not_add_history(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    before = _history_paths(tab)

    assert tab.navigation.handle_arrow_navigation(Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier)
    assert tab.navigation.handle_arrow_navigation(Qt.Key.Key_Left, Qt.KeyboardModifier.NoModifier)
    tab.navigation.finish_run()
    assert _history_paths(tab) == before


def test_navigation_shortcuts_are_inactive_while_inline_editing(qtbot):
    tab = _make_tab(qtbot, {"a": {"x": 1}, "b": 2})
    _select(tab, 0, 0)
    type_index = tab.view.currentIndex().siblingAtColumn(1)
    tab.view.setCurrentIndex(type_index)
    tab.view.edit(type_index)
    QApplication.processEvents()
    assert tab.view.state() == QAbstractItemView.State.EditingState

    event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Down, Qt.KeyboardModifier.ControlModifier)
    assert tab.navigation.handle_event_filter(tab.view.viewport(), event) is False
    QApplication.processEvents()


def test_history_clears_on_document_reload(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    assert tab.navigation.go_next_sibling()
    assert tab.navigation.history.entries

    # A model reset represents a reload.
    tab.model.modelReset.emit()
    QApplication.processEvents()
    QApplication.processEvents()
    assert all(entry.path in {(), (0,), (1,)} for entry in tab.navigation.history.entries)
    assert len(tab.navigation.history.entries) <= 1


def test_key_event_handlers_consume_structural_keys(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)

    event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Down, Qt.KeyboardModifier.ControlModifier)
    assert tab.navigation.handle_event_filter(tab.view.viewport(), event) is True
    assert _path(tab) == (1,)


_COMPARISON_DATA = {
    "a": {
        "b": {"c": {"d": 1}, "x": {"d": 7}},
        "e": {"c": {}},
        "f": {"c": {"d": 2}},
    },
    "z": {"b": {"c": {"d": 3}}},
}


def test_parent_node_jump_remembers_full_path_across_siblings(qtbot):
    tab = _make_tab(qtbot, copy.deepcopy(_COMPARISON_DATA))
    _select(tab, 0, 0, 0, 0)

    assert tab.navigation.go_to_segment_sibling((0, 0), 1)
    assert _path(tab) == (0, 1, 0)
    assert tab.navigation._comparison.steps == (KeyStep("c"), KeyStep("d"))

    assert tab.navigation.go_to_segment_sibling((0, 1), 1)
    assert _path(tab) == (0, 2, 0, 0)


def test_parent_node_jump_rebases_when_level_changes(qtbot):
    tab = _make_tab(
        qtbot,
        {
            "a": {"b": {"c": {"d": 1}}, "e": {"c": {"d": 2}}},
            "z": {"e": {"c": {"d": 3}}},
        },
    )
    _select(tab, 0, 0, 0, 0)

    assert tab.navigation.go_to_segment_sibling((0, 0), 1)
    assert _path(tab) == (0, 1, 0, 0)

    assert tab.navigation.go_to_segment_sibling((0,), 1)
    assert _path(tab) == (1, 0, 0, 0)


def test_go_to_this_node_and_tree_selection_clear_comparison(qtbot):
    tab = _make_tab(qtbot, copy.deepcopy(_COMPARISON_DATA))
    _select(tab, 0, 0, 0, 0)
    assert tab.navigation.go_to_segment_sibling((0, 0), 1)
    assert tab.navigation._comparison is not None

    assert tab.navigation.activate_navbar_item((0,))
    assert _path(tab) == (0,)
    assert tab.navigation._comparison is None

    _select(tab, 0, 0, 0, 0)
    assert tab.navigation.go_to_segment_sibling((0, 0), 1)
    assert tab.navigation._comparison is not None
    _select(tab, 1)
    assert tab.navigation._comparison is None


def test_sibling_picker_uses_remembered_path(qtbot, monkeypatch):
    tab = _make_tab(qtbot, copy.deepcopy(_COMPARISON_DATA))
    _select(tab, 0, 0, 0, 0)
    assert tab.navigation.go_to_segment_sibling((0, 0), 1)
    assert _path(tab) == (0, 1, 0)

    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda parent, names, initial_selection=None: "f",
    )
    assert tab.navigation.go_to_segment_sibling_picker((0, 1))
    assert _path(tab) == (0, 2, 0, 0)


def test_go_to_child_replaces_first_remembered_step(qtbot, monkeypatch):
    tab = _make_tab(qtbot, copy.deepcopy(_COMPARISON_DATA))
    _select(tab, 0, 0, 0, 0)
    assert tab.navigation.go_to_segment_sibling((0, 0), 1)
    assert _path(tab) == (0, 1, 0)

    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda parent, names, initial_selection=None: "x",
    )
    assert tab.navigation.go_to_segment_child((0, 0))
    assert _path(tab) == (0, 0, 1, 0)
    assert tab.navigation._comparison.steps == (KeyStep("x"), KeyStep("d"))


def _press(tab, key, modifiers=Qt.KeyboardModifier.NoModifier) -> bool:
    event = QKeyEvent(QEvent.Type.KeyPress, key, modifiers)
    return tab.navigation.handle_event_filter(tab.view.viewport(), event)


def test_keyboard_parent_mode_enters_and_switches_siblings(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}, "c": {"d": 2}})
    _select(tab, 0, 0)

    assert _press(tab, Qt.Key.Key_Left, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    assert tab.navigation.active_parent_depth == 1
    assert tab.view_state.navbar.active_labels() == ["a"]

    assert _press(tab, Qt.Key.Key_Down)
    assert _path(tab) == (1,)
    assert tab.view_state.navbar.active_labels() == ["c"]

    assert _press(tab, Qt.Key.Key_Up)
    assert _path(tab) == (0, 0)
    assert tab.view_state.navbar.active_labels() == ["a"]


def test_keyboard_parent_mode_moves_levels_and_escape_exits(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}})
    _select(tab, 0, 0)
    ctrl_alt = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier

    assert _press(tab, Qt.Key.Key_Left, ctrl_alt)
    assert tab.navigation.active_parent_depth == 1
    assert _press(tab, Qt.Key.Key_Left, ctrl_alt)
    assert tab.navigation.active_parent_depth == 0
    assert tab.view_state.navbar.active_labels() == ["$"]
    assert _press(tab, Qt.Key.Key_Right, ctrl_alt)
    assert tab.navigation.active_parent_depth == 1

    assert _press(tab, Qt.Key.Key_Escape)
    assert tab.navigation.active_parent_depth is None
    assert tab.view_state.navbar.active_labels() == []


def test_keyboard_parent_mode_allows_current_node_as_parent(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}})
    _select(tab, 0, 0)
    ctrl_alt = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier

    assert _press(tab, Qt.Key.Key_Right, ctrl_alt)
    assert tab.navigation.active_parent_depth == 2
    assert tab.view_state.navbar.active_labels() == ["b"]

    # No sibling at the current level: no bubbling and no row movement.
    assert _press(tab, Qt.Key.Key_Down)
    assert _path(tab) == (0, 0)


def test_keyboard_parent_mode_is_blocked_while_filtering(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": 1, "b": 2}, statuses=statuses)
    _select(tab, 0)
    tab.search_edit.setText("a")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    assert tab.navigation.enter_parent_mode(toward_root=True) is False
    assert tab.navigation.active_parent_depth is None
    assert "Clear filter to navigate" in statuses


def test_other_navigation_exits_parent_mode(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    assert tab.navigation.enter_parent_mode(toward_root=True)

    assert tab.navigation.go_next_sibling()
    assert tab.navigation.active_parent_depth is None


def test_current_selector_is_canonical(qtbot):
    tab = _make_tab(qtbot, {"a": [{"b": 1}], "the key": 2})

    _select(tab)
    assert tab.navigation.current_selector() == "$"

    _select(tab, 1)
    assert tab.navigation.current_selector() == '$["the key"]'

    _select(tab, 0, 0, 0)
    assert tab.navigation.current_selector() == "$.a[0].b"


def test_go_to_selector_jumps_and_expands_ancestors(qtbot):
    tab = _make_tab(qtbot, {"a": [{"b": 1}], "c": 2})
    _select(tab, 1)

    assert tab.navigation.go_to_selector("$.a[0].b")
    assert _path(tab) == (0, 0, 0)
    assert tab.view.isExpanded(tab.view_controller.source_to_view(tab.view_controller.index_from_path((0, 0))))


def test_go_to_selector_clears_an_active_filter(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "target": {"x": 2}})
    _select(tab, 0)
    tab.search_edit.setText("x")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    assert tab.navigation.go_to_selector("$.target.x")
    assert tab.search_edit.text() == ""
    assert _path(tab) == (1, 0)


def test_go_to_selector_reports_invalid_input(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": 1}, statuses=statuses)
    _select(tab, 0)

    assert tab.navigation.go_to_selector("$.missing") is False
    assert _path(tab) == (0,)
    assert "missing key" in statuses[-1]


def test_go_to_selector_reports_hidden_root(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": 1}, show_root=False, statuses=statuses)
    _select(tab, 0)

    assert tab.navigation.go_to_selector("$") is False
    assert _path(tab) == (0,)
    assert "Root is not shown" in statuses[-1]


def test_prompt_go_to_selector_prefills_and_validates_the_current_selector(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    captured: dict[str, object] = {}

    def _prompt(parent, initial_text, validator):
        captured["initial"] = initial_text
        captured["invalid"] = validator("not a selector")
        captured["valid"] = validator("$.b")
        return "$.b"

    monkeypatch.setattr(navigation_module, "prompt_selector", _prompt)

    assert tab.navigation.prompt_go_to_selector()
    assert captured["initial"] == "$.a"
    assert "Invalid selector" in str(captured["invalid"])
    assert captured["valid"] is None
    assert _path(tab) == (1,)


def test_prompt_go_to_selector_cancel_does_nothing(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    monkeypatch.setattr(navigation_module, "prompt_selector", lambda parent, initial, validator: None)

    assert tab.navigation.prompt_go_to_selector() is False
    assert _path(tab) == (0,)


def test_go_to_sibling_opens_the_parent_picker_for_objects(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": 1, "b": 2, "c": 3})
    _select(tab, 0)
    captured: dict[str, object] = {}

    def _prompt(parent, names, initial_selection=None):
        captured["names"] = list(names)
        captured["initial"] = initial_selection
        return "b"

    monkeypatch.setattr(navigation_module, "prompt_child_name", _prompt)

    assert tab.navigation.go_to_sibling()
    assert captured == {"names": ["a", "b", "c"], "initial": "a"}
    assert _path(tab) == (1,)


def test_go_to_sibling_array_picker_uses_the_display_base(qtbot, monkeypatch):
    set_array_index_base(1)
    tab = _make_tab(qtbot, {"arr": [10, 20, 30]})
    _select(tab, 0, 1)
    captured: dict[str, object] = {}

    def _prompt(parent, count, label_for_index=None, initial_index=None, index_base=0):
        captured["count"] = count
        captured["initial"] = initial_index
        captured["base"] = index_base
        captured["label"] = label_for_index(1) if label_for_index is not None else None
        return 2

    monkeypatch.setattr(navigation_module, "prompt_child_index", _prompt)

    assert tab.navigation.go_to_sibling()
    assert captured["count"] == 3
    assert captured["initial"] == 1
    assert captured["base"] == 1
    assert str(captured["label"]).startswith("[2]")
    assert _path(tab) == (0, 2)


def test_go_to_sibling_at_the_root_does_nothing(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab)
    called: list[bool] = []
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda *args, **kwargs: called.append(True),
    )

    assert tab.navigation.go_to_sibling() is False
    assert _path(tab) == ()
    assert called == []


def test_alt_g_opens_the_sibling_picker(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": 1, "b": 2, "c": 3})
    _select(tab, 0)
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda parent, names, initial_selection=None: "c",
    )

    assert _press(tab, Qt.Key.Key_G, Qt.KeyboardModifier.AltModifier)
    assert _path(tab) == (2,)


def test_alt_g_is_inactive_while_inline_editing(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": {"x": 1}, "b": 2})
    _select(tab, 0)
    called: list[bool] = []
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda *args, **kwargs: called.append(True),
    )
    type_index = tab.view.currentIndex().siblingAtColumn(1)
    tab.view.setCurrentIndex(type_index)
    tab.view.edit(type_index)
    QApplication.processEvents()
    assert tab.view.state() == QAbstractItemView.State.EditingState

    event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_G, Qt.KeyboardModifier.AltModifier)
    assert tab.navigation.handle_event_filter(tab.view.viewport(), event) is False
    assert called == []

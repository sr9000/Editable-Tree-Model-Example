from __future__ import annotations

import copy

from PySide6.QtCore import QEvent, QItemSelectionModel, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QAbstractItemView, QApplication

from documents.tab import JsonTab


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

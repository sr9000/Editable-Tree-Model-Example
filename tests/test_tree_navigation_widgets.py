from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QToolButton

from documents.controllers import navigation as navigation_module
from documents.tab import JsonTab
from documents.widgets.child_picker import ArrayChildPickerDialog, ObjectChildPickerDialog


def _make_tab(qtbot, data, *, show_root: bool = True, statuses=None):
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
    QApplication.processEvents()
    return tab


def _select(tab: JsonTab, *path: int) -> None:
    index = tab.view_controller.index_from_path(path)
    view_index = tab.view_controller.source_to_view(index)
    sm = tab.view.selectionModel()
    sm.setCurrentIndex(
        view_index,
        QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows,
    )
    QApplication.processEvents()


def test_breadcrumb_shows_root_to_current_and_marks_current(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": {"c": 1}}})
    _select(tab, 0, 0, 0)

    breadcrumb = tab.view_state.breadcrumb
    assert breadcrumb.isVisible()
    assert breadcrumb.segment_labels() == ["$", "a", "b", "c"]
    assert breadcrumb.current_labels() == ["c"]


def test_breadcrumb_uses_array_indices(qtbot):
    tab = _make_tab(qtbot, {"a": [10, {"b": 2}]})
    _select(tab, 0, 1)

    assert tab.view_state.breadcrumb.segment_labels() == ["$", "a", "[1]"]


def test_breadcrumb_button_click_selects_ancestor(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}, "c": 2})
    _select(tab, 0, 0)

    breadcrumb = tab.view_state.breadcrumb
    breadcrumb.pathActivated.emit((0,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == (0,)
    assert tab.navigation.history.entries[-1].path == (0,)


def test_breadcrumb_caps_deep_paths_and_exposes_overflow(qtbot):
    data = 1
    for _ in range(12):
        data = {"k": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 12))

    breadcrumb = tab.view_state.breadcrumb
    assert len(breadcrumb.segment_labels()) == 13
    assert breadcrumb.segment_labels()[:3] == ["$", "k", "k"]
    assert len(breadcrumb._hidden_segments) > 0
    assert any(button.text() == "…" for button in breadcrumb.findChildren(QToolButton))


def test_breadcrumb_goto_clears_filter_and_copy_path(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}, "c": 2}, show_root=False)
    _select(tab, 1)
    tab.search_edit.setText("b")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    breadcrumb = tab.view_state.breadcrumb
    breadcrumb.handle_action("goto", (0,))
    QApplication.processEvents()
    assert tab.search_edit.text() == ""
    assert tab.view_controller.current_path() == (0,)

    breadcrumb.handle_action("copy", (0, 0))
    QApplication.processEvents()
    assert QGuiApplication.clipboard().text() == "$.a.b"


def test_parent_bar_shows_parent_and_parent_siblings(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1, "c": 2}, "d": 3})
    _select(tab, 0, 0)

    bar = tab.view_state.parent_bar
    assert bar.isVisible()
    assert bar.button_labels() == ["a", "d"]


def test_parent_bar_caps_large_level_around_parent(qtbot):
    data = {f"k{i}": {"v": i} for i in range(100)}
    tab = _make_tab(qtbot, data)
    _select(tab, 50, 0)

    bar = tab.view_state.parent_bar
    labels = bar.button_labels()
    assert bar.isVisible()
    assert labels[0] == "… (25)"
    assert labels[-1] == "… (25)"
    assert bar.visible_item_count() == 50
    assert "k25" in labels
    assert "k74" in labels
    assert "k24" not in labels
    assert "k75" not in labels


def test_parent_bar_click_selects_without_changing_expansion(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1, "c": 2}, "d": {"e": 3}})
    _select(tab, 0, 0)
    a_index = tab.view_controller.source_to_view(tab.view_controller.index_from_path((0,)))
    expanded_before = tab.view.isExpanded(a_index)

    tab.view_state.parent_bar.siblingActivated.emit((1,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == (1,)
    assert tab.view.isExpanded(a_index) == expanded_before


def test_parent_bar_hidden_at_root_and_single_child_levels(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}})
    _select(tab)
    QApplication.processEvents()
    assert not tab.view_state.parent_bar.isVisible()

    _select(tab, 0, 0)
    QApplication.processEvents()
    assert not tab.view_state.parent_bar.isVisible()


def test_object_child_picker_filters_and_returns_selection(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta", "gamma"])
    qtbot.addWidget(dialog)
    dialog.show()
    dialog._filter_edit.setText("be")
    QApplication.processEvents()

    assert dialog.proxy.rowCount() == 1
    assert dialog.selected_name() == "beta"

    dialog.reject()
    assert dialog.result() == int(QDialog.DialogCode.Rejected)


def test_array_child_picker_constrains_range_and_preview(qtbot):
    dialog = ArrayChildPickerDialog(None, 5, label_for_index=lambda index: f"[{index}] value")
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.spin.setValue(3)
    QApplication.processEvents()

    assert dialog.selected_index() == 3
    assert "3" in dialog._preview.text()

    empty = ArrayChildPickerDialog(None, 0)
    qtbot.addWidget(empty)
    empty.show()
    QApplication.processEvents()
    assert empty.selected_index() is None
    assert not empty._buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
    assert "no children" in empty._preview.text().lower()


def test_go_to_child_object_uses_prompt(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"obj": {"a": 1, "b": 2}, "tail": 3})
    _select(tab, 0)
    monkeypatch.setattr(navigation_module, "prompt_child_name", lambda parent, names: "b")

    assert tab.navigation.go_to_child()
    assert tab.view_controller.current_path() == (0, 1)


def test_go_to_child_array_uses_index_prompt(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"arr": [10, 20, 30]})
    _select(tab, 0)
    monkeypatch.setattr(navigation_module, "prompt_child_index", lambda parent, count, label_for_index=None: 2)

    assert tab.navigation.go_to_child()
    assert tab.view_controller.current_path() == (0, 2)


def test_go_to_child_leaf_reports_status(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": 1}, statuses=statuses)
    _select(tab, 0)

    assert tab.navigation.go_to_child() is False
    assert "No children" in statuses[-1]


def test_go_to_child_blocked_while_filtering(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"obj": {"a": 1}}, statuses=statuses)
    _select(tab, 0)
    tab.search_edit.setText("a")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    assert tab.navigation.go_to_child() is False
    assert "Clear filter to navigate" in statuses


def test_parent_bar_click_is_blocked_while_filtering(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": {"b": 1}, "d": 2}, statuses=statuses)
    _select(tab, 0, 0)
    tab.search_edit.setText("b")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    before = tab.view_controller.current_path()
    tab.view_state.parent_bar.siblingActivated.emit((1,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == before
    assert "Clear filter to navigate" in statuses


def test_breadcrumb_click_is_blocked_while_filtering(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": {"b": 1}, "d": 2}, statuses=statuses)
    _select(tab, 0, 0)
    tab.search_edit.setText("b")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    before = tab.view_controller.current_path()
    tab.view_state.breadcrumb.pathActivated.emit((0,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == before
    assert "Clear filter to navigate" in statuses


def test_object_child_picker_enter_accepts_first_filtered_match(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta", "gamma"])
    qtbot.addWidget(dialog)
    dialog.show()
    dialog._filter_edit.setText("ga")
    QApplication.processEvents()

    QTest.keyClick(dialog._filter_edit, Qt.Key.Key_Return)
    QApplication.processEvents()

    assert dialog.result() == int(QDialog.DialogCode.Accepted)
    assert dialog.selected_name() == "gamma"


def test_array_child_picker_enter_accepts_selected_index(qtbot):
    dialog = ArrayChildPickerDialog(None, 5)
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.spin.setValue(2)
    QApplication.processEvents()

    QTest.keyClick(dialog.spin, Qt.Key.Key_Return)
    QApplication.processEvents()

    assert dialog.result() == int(QDialog.DialogCode.Accepted)
    assert dialog.selected_index() == 2


def test_child_picker_escape_cancels(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta"])
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    QApplication.processEvents()
    assert dialog.result() == int(QDialog.DialogCode.Rejected)

from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, Qt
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


def test_breadcrumb_keeps_active_segment_visible_when_capped(qtbot):
    data = "leaf"
    for index in reversed(range(12)):
        data = {f"k{index}": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 12))

    breadcrumb = tab.view_state.breadcrumb
    breadcrumb.set_active_depth(5)

    assert len(breadcrumb.gaps) >= 2
    active = [button for button in breadcrumb.findChildren(QToolButton) if button.property("breadcrumbActive")]
    assert len(active) == 1
    assert active[0].text() == "k4"


def test_go_to_this_node_drops_child_suffix(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": {"c": 1}}})
    _select(tab, 0, 0, 0)

    breadcrumb = tab.view_state.breadcrumb
    breadcrumb.handle_action("goto", (0,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == (0,)
    assert tab.navigation.history.entries[-1].path == (0,)


def test_breadcrumb_menu_lists_parent_node_actions(qtbot):
    tab = _make_tab(qtbot, {"alpha": {"b": 1}, "beta": {"c": 2}, "gamma": 3})
    _select(tab, 0, 0)

    breadcrumb = tab.view_state.breadcrumb
    menu = breadcrumb.build_segment_menu(breadcrumb.segments[1])
    texts = [action.text() for action in menu.actions()]

    assert texts == [
        "Go To This Node",
        "",
        "Go To Prev",
        "Go To Next (beta)",
        "Go To Sibling",
        "",
        "Go To Child",
    ]
    assert all(action.text() != "Copy Path" for action in menu.actions())
    assert menu.actions()[2].isEnabled() is False
    assert menu.actions()[3].isEnabled() is True
    assert menu.actions()[4].isEnabled() is True
    assert menu.actions()[6].isEnabled() is True


def test_breadcrumb_menu_names_previous_and_next_siblings(qtbot):
    tab = _make_tab(qtbot, {"alpha": 1, "beta": 2, "gamma": 3})
    _select(tab, 1)

    breadcrumb = tab.view_state.breadcrumb
    menu = breadcrumb.build_segment_menu(breadcrumb.segments[1])
    texts = [action.text() for action in menu.actions()]

    assert "Go To Prev (alpha)" in texts
    assert "Go To Next (gamma)" in texts

    _select(tab, 2)
    end_menu = breadcrumb.build_segment_menu(breadcrumb.segments[1])
    end_texts = [action.text() for action in end_menu.actions()]
    assert "Go To Prev (beta)" in end_texts
    assert "Go To Next" in end_texts
    assert end_menu.actions()[3].isEnabled() is False


def test_breadcrumb_menu_disables_child_for_scalars(qtbot):
    tab = _make_tab(qtbot, {"alpha": 1, "beta": 2})
    _select(tab, 0)

    breadcrumb = tab.view_state.breadcrumb
    menu = breadcrumb.build_segment_menu(breadcrumb.segments[-1])
    assert menu.actions()[-1].text() == "Go To Child"
    assert menu.actions()[-1].isEnabled() is False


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


def test_object_child_picker_preselects_initial_name(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta", "gamma"], initial_selection="beta")
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.selected_name() == "beta"


def test_array_child_picker_preselects_initial_index(qtbot):
    dialog = ArrayChildPickerDialog(None, 5, initial_index=3)
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.selected_index() == 3


def test_go_to_child_object_uses_prompt(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"obj": {"a": 1, "b": 2}, "tail": 3})
    _select(tab, 0)
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda parent, names, initial_selection=None: "b",
    )

    assert tab.navigation.go_to_child()
    assert tab.view_controller.current_path() == (0, 1)


def test_go_to_child_array_uses_index_prompt(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"arr": [10, 20, 30]})
    _select(tab, 0)
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_index",
        lambda parent, count, label_for_index=None, initial_index=None: 2,
    )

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

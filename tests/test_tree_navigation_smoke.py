from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel
from PySide6.QtWidgets import QApplication, QComboBox

from app.main_window import MainWindow
from documents.controllers import navigation as navigation_module
from documents.tab import JsonTab
from tree.types import BASIC_USER_SELECTABLE_TYPES, USER_SELECTABLE_TYPES


def _select(tab: JsonTab, *path: int) -> None:
    index = tab.view_controller.index_from_path(path)
    view_index = tab.view_controller.source_to_view(index)
    sm = tab.view.selectionModel()
    sm.setCurrentIndex(
        view_index,
        QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows,
    )
    QApplication.processEvents()


def _path(tab: JsonTab):
    return tab.view_controller.current_path()


def _visible_combos(tab: JsonTab) -> list[QComboBox]:
    return [combo for combo in tab.view.findChildren(QComboBox) if combo.parent() is tab.view.viewport()]


def test_status_breadcrumb_stack_tracks_tabs(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    win.show()
    try:
        first = win._add_tab(data={"a": 1}, file_path="/tmp/opencode/first.json")
        second = win._add_tab(data={"b": 2}, file_path="/tmp/opencode/second.json")
        stack = win._status_breadcrumb_stack
        QApplication.processEvents()

        assert stack.currentWidget() is second.view_state.breadcrumb
        win.tabWidget.setCurrentIndex(win.tabWidget.indexOf(first))
        QApplication.processEvents()
        assert stack.currentWidget() is first.view_state.breadcrumb

        first.undo_stack.setClean()
        win._tab_lifecycle.close_tab(win.tabWidget.indexOf(first))
        QApplication.processEvents()
        assert stack.indexOf(first.view_state.breadcrumb) == -1
        assert stack.currentWidget() is second.view_state.breadcrumb
    finally:
        for index in reversed(range(win.tabWidget.count())):
            tab = win.tabWidget.widget(index)
            if isinstance(tab, JsonTab):
                tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_status_message_temporarily_hides_breadcrumb_stack(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    win.show()
    try:
        tab = win._add_tab(data={"a": 1}, file_path="/tmp/opencode/hint.json")
        stack = win._status_breadcrumb_stack
        QApplication.processEvents()
        assert stack.currentWidget() is tab.view_state.breadcrumb
        assert stack.isVisible()

        win.statusBar.showMessage("working", 5000)
        QApplication.processEvents()
        assert not stack.isVisible()

        win.statusBar.clearMessage()
        QApplication.processEvents()
        assert stack.isVisible()
    finally:
        tab = win._current_tab()
        if tab is not None:
            tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_offscreen_navigation_structure_and_type_smoke(qtbot, monkeypatch):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    win.show()
    try:
        data = {"a": {"x": 1, "y": 2}, "b": {"z": 3}}
        data.update({key: value for key, value in zip("cdefghijkl", range(4, 14))})
        tab = win._add_tab(data=data, file_path=None)
        assert tab is not None
        tab.view.expandAll()
        QApplication.processEvents()
        assert win._status_breadcrumb_stack.currentWidget() is tab.view_state.breadcrumb

        # Sibling walk, parent, child picker.
        _select(tab, 1)
        assert tab.navigation.go_next_sibling()
        assert _path(tab) == (2,)
        _select(tab, 0, 0)
        assert tab.navigation.go_to_parent()
        assert _path(tab) == (0,)
        monkeypatch.setattr(
            navigation_module,
            "prompt_child_name",
            lambda parent, names, initial_selection=None: "y",
        )
        assert tab.navigation.go_to_child()
        assert _path(tab) == (0, 1)

        # First/last sibling and ten visible rows.
        assert tab.navigation.go_first_sibling()
        assert _path(tab) == (0, 0)
        assert tab.navigation.go_last_sibling()
        assert _path(tab) == (0, 1)
        before_ten = _path(tab)
        tab.navigation.jump_ten_rows(up=False)
        assert _path(tab) != before_ten

        # History back/forward.
        before_back = _path(tab)
        assert tab.navigation.history_back()
        assert _path(tab) != before_back
        assert tab.navigation.history_forward()
        assert _path(tab) == before_back

        # Breadcrumb click and parent-nodes segment jump.
        _select(tab, 0, 0)
        tab.view_state.breadcrumb.pathActivated.emit((0,))
        QApplication.processEvents()
        assert _path(tab) == (0,)
        _select(tab, 0, 0)
        assert tab.navigation.go_to_segment_sibling((0,), 1)
        assert _path(tab) == (1,)

        # Application Navigation menu actions.
        win.navigationNextSiblingAction.trigger()
        QApplication.processEvents()
        assert _path(tab) == (2,)
        win.navigationBackAction.trigger()
        QApplication.processEvents()
        assert _path(tab) == (1,)

        # Smart front insert on a scalar, then on a container.
        _select(tab, 2)
        root_len = len(tab.model.root_item.to_json())
        win.rowInsertAction.trigger()
        QApplication.processEvents()
        assert len(tab.model.root_item.to_json()) == root_len + 1
        tab.undo_stack.undo()

        _select(tab, 0)
        assert len(tab.model.root_item.to_json()["a"]) == 2
        win.rowInsertAction.trigger()
        QApplication.processEvents()
        assert len(tab.model.root_item.to_json()["a"]) == 3
        tab.undo_stack.undo()

        # Smart end insert on a container.
        _select(tab, 0)
        win.insert_row_smart_end()
        QApplication.processEvents()
        a_keys = list(tab.model.root_item.to_json()["a"])
        assert len(a_keys) == 3
        assert a_keys[0] == "x"
        tab.undo_stack.undo()

        # Explicit before/after.
        _select(tab, 1)
        root_len = len(tab.model.root_item.to_json())
        win.rowInsertBeforeAction.trigger()
        QApplication.processEvents()
        assert len(tab.model.root_item.to_json()) == root_len + 1
        assert list(tab.model.root_item.to_json())[2] == "b"
        tab.undo_stack.undo()
        _select(tab, 1)
        win.rowInsertAfterAction.trigger()
        QApplication.processEvents()
        assert list(tab.model.root_item.to_json())[1] == "b"
        tab.undo_stack.undo()

        # Basic and full type menus.
        _select(tab, 2)
        assert tab.editing.inline.open_type_menu_for_current_row(full=False)
        QApplication.processEvents()
        combos = _visible_combos(tab)
        assert combos
        basic_types = [combos[-1].itemData(index) for index in range(combos[-1].count())]
        assert basic_types == list(BASIC_USER_SELECTABLE_TYPES)
        combos[-1].hidePopup()
        tab.view.setCurrentIndex(tab.view.currentIndex().siblingAtColumn(0))
        QApplication.processEvents()

        assert tab.editing.inline.open_type_menu_for_current_row(full=True)
        QApplication.processEvents()
        combos = _visible_combos(tab)
        assert combos
        full_types = [combos[-1].itemData(index) for index in range(combos[-1].count())]
        assert full_types == list(USER_SELECTABLE_TYPES)
        combos[-1].hidePopup()

        # Filter availability projection.
        tab.search_edit.setText("a")
        tab.view_controller.apply_filter()
        _select(tab, 0)
        win.update_actions()
        assert not win.navigationGoToParentAction.isEnabled()
        assert win.navigationUpTenRowsAction.isEnabled()
        tab.search_edit.clear()
        tab.view_controller.apply_filter()
        win.update_actions()

        tab.undo_stack.setClean()
    finally:
        tab = win._current_tab()
        if tab is not None:
            tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()

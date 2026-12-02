from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, QModelIndex, Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMenu

from app.main_window import MainWindow
from documents.tab import JsonTab
from tree_actions.context_menu import show_context_menu


def _make_tab(qtbot, data, *, show_root: bool = False):
    tab = JsonTab(lambda *_: None, data=data, show_root=show_root)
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


def _split_shortcut_label(action: QAction) -> tuple[str, str]:
    text = action.text()
    if "\t" in text:
        label, shortcut = text.split("\t", 1)
        return label.replace("&", ""), shortcut
    return text.replace("&", ""), action.shortcut().toString()


def _collect_actions(menu: QMenu) -> dict[str, QAction]:
    actions: dict[str, QAction] = {}
    for action in menu.actions():
        submenu = action.menu()
        if submenu is not None:
            actions.update(_collect_actions(submenu))
        elif action.text() and not action.isSeparator():
            label, _shortcut = _split_shortcut_label(action)
            actions[label] = action
    return actions


def test_ctrl_i_smart_insert_after_scalar(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)

    assert tab.editing.do_insert_smart()
    root = tab.model.root_item.to_json()
    assert list(root) == ["a", root_key(tab, 1), "b"]


def root_key(tab: JsonTab, row: int) -> str:
    return tab.model.get_item(tab.model.index(row, 0)).name


def test_ctrl_i_smart_inserts_at_front_of_container(qtbot):
    tab = _make_tab(qtbot, {"obj": {"x": 1}, "tail": 2})
    _select(tab, 0)

    assert tab.editing.do_insert_smart()
    obj = tab.model.root_item.to_json()["obj"]
    assert len(obj) == 2
    assert obj["x"] == 1
    assert list(obj)[-1] == "x"


def test_alt_i_smart_inserts_at_end_of_container(qtbot):
    tab = _make_tab(qtbot, {"obj": {"x": 1}, "tail": 2})
    _select(tab, 0)

    assert tab.editing.do_insert_smart_end()
    obj = tab.model.root_item.to_json()["obj"]
    assert len(obj) == 2
    assert list(obj)[0] == "x"


def test_alt_i_smart_insert_after_scalar(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)

    assert tab.editing.do_insert_smart_end()
    root = tab.model.root_item.to_json()
    assert list(root) == ["a", root_key(tab, 1), "b"]


def test_explicit_before_and_after_ignore_container_type(qtbot):
    tab = _make_tab(qtbot, {"obj": {"x": 1}, "tail": 2})
    _select(tab, 0)

    assert tab.editing.do_insert_sibling_before()
    root = tab.model.root_item.to_json()
    assert list(root)[1] == "obj"
    assert list(root)[0] == root_key(tab, 0)
    assert root["obj"] == {"x": 1}

    _select(tab, 1)
    assert tab.editing.do_insert_sibling_after()
    root = tab.model.root_item.to_json()
    assert list(root)[2] == root_key(tab, 2)
    assert list(root)[1] == "obj"
    assert root["obj"] == {"x": 1}


def test_no_current_smart_insert_front_and_end(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2}, show_root=True)
    tab.view.setCurrentIndex(QModelIndex())
    QApplication.processEvents()

    assert tab.editing.do_insert_smart()
    root = tab.model.root_item.to_json()
    assert len(root) == 3
    assert list(root)[1:] == ["a", "b"]

    tab.undo_stack.undo()
    tab.view.setCurrentIndex(QModelIndex())
    QApplication.processEvents()

    assert tab.editing.do_insert_smart_end()
    root = tab.model.root_item.to_json()
    assert len(root) == 3
    assert list(root)[:2] == ["a", "b"]


def test_alt_i_key_smart_inserts_at_end(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)

    qtbot.keyClick(tab.view.viewport(), Qt.Key.Key_I, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()

    root = tab.model.root_item.to_json()
    assert len(root) == 3
    assert list(root)[2] == "b"


def test_explicit_insert_on_root_is_noop(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2}, show_root=True)
    _select(tab)
    before = tab.model.root_item.to_json()

    assert tab.editing.do_insert_sibling_before() is False
    assert tab.editing.do_insert_sibling_after() is False
    assert tab.model.root_item.to_json() == before


def test_actions_menu_lists_insert_and_move_actions_only(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        labels = [_split_shortcut_label(action)[0] for action in win.actionsMenu.actions() if action.text()]
        assert "Insert (smart)" in labels
        assert "Insert Before" in labels
        assert "Insert After" in labels
        assert "Move Up" in labels
        assert "Move Down" in labels
        assert "Move Out of Parent (Up)" in labels
        assert "Move Out of Parent (Down)" in labels
        assert "Insert as Child" not in labels
        assert "Insert Child at End" not in labels

        shortcuts = {
            _split_shortcut_label(action)[0]: _split_shortcut_label(action)[1] for action in win.actionsMenu.actions()
        }
        assert shortcuts["Insert (smart)"] == "Ctrl+I"
        assert shortcuts["Insert Before"] == "Ctrl+Shift+I"
        assert shortcuts["Insert After"] == "Alt+Shift+I"
        assert shortcuts["Move Up"] == "Ctrl+Shift+Up"
        assert shortcuts["Move Down"] == "Ctrl+Shift+Down"
    finally:
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_actions_menu_move_runs_on_current_tab(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        tab = win._add_tab(data={"a": 1, "b": 2, "c": 3}, file_path=None)
        assert tab is not None
        _select(tab, 1)
        win.rowMoveUpAction.trigger()
        QApplication.processEvents()
        assert list(tab.model.root_item.to_json()) == ["b", "a", "c"]
        tab.undo_stack.setClean()
    finally:
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_context_menu_insert_labels_and_child_actions(qtbot):
    tab = _make_tab(qtbot, {"obj": {"x": 1}, "tail": 2}, show_root=True)
    _select(tab, 0)
    index = tab.view_controller.index_from_path((0,))
    position = tab.view.visualRect(tab.view_controller.source_to_view(index)).center()
    menu = show_context_menu(tab.view, position, execute=False)
    assert menu is not None
    actions = _collect_actions(menu)

    assert _split_shortcut_label(actions["Insert (smart)"])[1] == "Ctrl+I"
    assert _split_shortcut_label(actions["Insert Before"])[1] == "Ctrl+Shift+I"
    assert _split_shortcut_label(actions["Insert After"])[1] == "Alt+Shift+I"
    assert _split_shortcut_label(actions["Insert Child at End"])[1] == "Alt+I"
    assert _split_shortcut_label(actions["Insert as Child"])[1] == ""
    assert _split_shortcut_label(actions["Move Up"])[1] == "Ctrl+Shift+Up"
    assert _split_shortcut_label(actions["Move Down"])[1] == "Ctrl+Shift+Down"


def test_context_menu_insert_child_at_end_appends(qtbot):
    tab = _make_tab(qtbot, {"obj": {"x": 1}}, show_root=True)
    _select(tab, 0)
    index = tab.view_controller.index_from_path((0,))
    position = tab.view.visualRect(tab.view_controller.source_to_view(index)).center()
    menu = show_context_menu(tab.view, position, execute=False)
    assert menu is not None
    actions = _collect_actions(menu)

    actions["Insert Child at End"].trigger()
    QApplication.processEvents()

    obj = tab.model.root_item.to_json()["obj"]
    assert len(obj) == 2
    assert list(obj)[0] == "x"


def test_no_duplicate_shortcut_sequences(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        tab = win._add_tab(data={"a": 1}, file_path=None)
        assert tab is not None
        keys: list[str] = []
        for action in win.findChildren(QAction):
            sequence = action.shortcut()
            if not sequence.isEmpty():
                keys.append(sequence.toString())
        for shortcut in win.findChildren(QShortcut):
            sequence = shortcut.key()
            if not sequence.isEmpty():
                keys.append(sequence.toString())
        duplicates = {key for key in keys if keys.count(key) > 1}
        assert duplicates == set()
    finally:
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_ctrl_alt_i_is_unbound(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        forbidden = QKeySequence("Ctrl+Alt+I")
        assert not any(shortcut.key() == forbidden for shortcut in win.findChildren(QShortcut))
        actions = win.findChildren(QAction)
        assert not any(action.shortcut() == forbidden for action in actions)
    finally:
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_navigation_menu_availability_follows_filter_and_history(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        tab = win._add_tab(data={"a": 1, "b": 2, "c": 3}, file_path=None)
        assert tab is not None
        win.update_actions()
        assert win.navigationGoToParentAction.isEnabled()
        assert win.navigationUpTenRowsAction.isEnabled()
        assert not win.navigationBackAction.isEnabled()

        tab.search_edit.setText("b")
        tab.view_controller.apply_filter()
        win.update_actions()
        assert not win.navigationGoToParentAction.isEnabled()
        assert not win.navigationNextSiblingAction.isEnabled()
        assert win.navigationUpTenRowsAction.isEnabled()
        assert win.navigationDownTenRowsAction.isEnabled()
    finally:
        win.close()
        win.deleteLater()
        QApplication.processEvents()

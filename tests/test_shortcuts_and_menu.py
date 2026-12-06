from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, QModelIndex
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import QApplication, QMenu

from app.main_window import MainWindow
from documents.states.editing_controller import TreeAction
from documents.tab import JsonTab
from tree_actions.context_menu import show_context_menu


def _set_current_source_row(tab: JsonTab, source_index: QModelIndex) -> None:
    view_index = tab.view_controller.source_to_view(source_index)
    sm = tab.view.selectionModel()
    sm.select(
        view_index,
        QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows,
    )
    sm.setCurrentIndex(view_index, QItemSelectionModel.SelectionFlag.NoUpdate)


def test_shortcuts_canary_triggers_every_tab_shortcut(qtbot):
    tab = JsonTab(lambda *_: None, data={"a": 1, "b": 2})
    qtbot.addWidget(tab)
    tab.show()
    tab.activateWindow()
    QApplication.processEvents()

    root_parent = QModelIndex()
    first = tab.model.index(0, 0, root_parent)
    _set_current_source_row(tab, first)

    calls: list[set[TreeAction]] = []

    def _record(_message: str, actions: set[TreeAction]) -> None:
        calls.append(actions)

    tab.editing.run_tree_action = _record  # type: ignore[method-assign]
    find_triggered: list[bool] = []
    tab._find_shortcut.activated.connect(lambda: find_triggered.append(True))

    # Canary: emit every registered tab shortcut exactly once.
    tab._copy_shortcut.activated.emit()
    tab._cut_shortcut.activated.emit()
    tab._paste_shortcut.activated.emit()
    tab._paste_zip_shortcut.activated.emit()
    tab._replace_zip_shortcut.activated.emit()
    tab._duplicate_shortcut.activated.emit()
    tab._move_up_shortcut.activated.emit()
    tab._move_down_shortcut.activated.emit()
    tab._move_out_up_shortcut.activated.emit()
    tab._move_out_down_shortcut.activated.emit()
    tab._sort_shortcut.activated.emit()
    tab._find_shortcut.activated.emit()
    QApplication.processEvents()

    # Offscreen backends can be inconsistent about focus ownership; assert that
    # the Find shortcut itself is live and emitted.
    assert find_triggered == [True]

    seen = {next(iter(entry)) for entry in calls}
    assert seen == {
        TreeAction.COPY_ONLY,
        TreeAction.CUT,
        TreeAction.PASTE,
        TreeAction.PASTE_ZIP,
        TreeAction.REPLACE_ZIP,
        TreeAction.DUPLICATE,
        TreeAction.MOVE_UP,
        TreeAction.MOVE_DOWN,
        TreeAction.MOVE_OUT_UP,
        TreeAction.MOVE_OUT_DOWN,
        TreeAction.SORT_KEYS,
    }


def test_delete_shortcut_not_ambiguous_and_deletes_once(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        tab = win._add_tab(data={"a": 1, "b": 2}, file_path=None)
        assert tab is not None

        # Ambiguity guard: Del must be owned only by the window action.
        del_shortcuts = [sc for sc in win.findChildren(QShortcut) if sc.key().toString() == "Del"]
        assert del_shortcuts == []
        assert win.rowRemoveAction.shortcut().toString() == "Del"

        root = tab.model.index(0, 0, QModelIndex())
        first = tab.model.index(0, 0, root)
        _set_current_source_row(tab, first)

        before = tab.model.root_item.to_json()
        win.rowRemoveAction.trigger()
        QApplication.processEvents()

        after = tab.model.root_item.to_json()
        assert before == {"a": 1, "b": 2}
        assert after == {"b": 2}
    finally:
        for i in range(win.tabWidget.count()):
            maybe_tab = win.tabWidget.widget(i)
            if isinstance(maybe_tab, JsonTab):
                maybe_tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def _split_shortcut_label(action) -> tuple[str, str]:
    text = action.text()
    if "\t" in text:
        label, shortcut = text.split("\t", 1)
        return label.replace("&", ""), shortcut
    return text.replace("&", ""), action.shortcut().toString()


def test_context_menu_shows_shortcuts_for_registered_actions(qtbot):
    tab = JsonTab(lambda *_: None, data={"obj": {"x": 1, "y": 2}, "tail": 3}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()

    nested = tab.view_controller.index_from_path((0, 0))
    _set_current_source_row(tab, nested)
    position = tab.view.visualRect(tab.view_controller.source_to_view(nested)).center()

    seen: dict[str, str] = {}

    def _collect(menu: QMenu):
        for action in menu.actions():
            submenu = action.menu()
            if submenu is not None:
                _collect(submenu)
            elif action.text():
                label, shortcut = _split_shortcut_label(action)
                seen[label] = shortcut

    menu = show_context_menu(tab.view, position, execute=False)
    assert menu is not None
    _collect(menu)

    assert seen["Insert (smart)"] == "Ctrl+I"
    assert seen["Insert Before"] == "Ctrl+Shift+I"
    assert seen["Insert After"] == "Alt+Shift+I"
    assert seen["Insert Child at End"] == "Alt+I"
    assert seen["Insert as Child"] == ""
    assert seen["Duplicate"] == "Ctrl+D"
    assert seen["Delete"] == "Del"
    assert seen["Move Up"] == "Ctrl+Shift+Up"
    assert seen["Move Down"] == "Ctrl+Shift+Down"
    assert seen["Move Out of Parent (Up)"] == "Ctrl+Alt+Up"
    assert seen["Move Out of Parent (Down)"] == "Ctrl+Alt+Down"
    assert "Sort Keys" not in seen


def test_main_menu_actions_are_disabled_when_inactive(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        win.update_actions()
        assert not win.fileSaveAction.isEnabled()
        assert not win.fileSaveAsAction.isEnabled()
        assert not win.fileCopyPathAction.isEnabled()

        tab = win._add_tab(data={"a": 1}, file_path=None)
        assert tab is not None
        tab.io.file_path = "/tmp/demo.json"
        win._refresh_tab_presentation(tab)
        win.update_actions()
        assert not win.fileSaveAction.isEnabled()
        assert win.fileSaveAsAction.isEnabled()
        assert win.fileCopyPathAction.isEnabled()

        assert tab.editing.commands.push_insert_rows(
            [{"parent_path": (), "row": 0, "value": 2, "name": "b"}],
            label="mark dirty",
        )
        win.update_actions()
        assert win.fileSaveAction.isEnabled()
    finally:
        for i in range(win.tabWidget.count()):
            maybe_tab = win.tabWidget.widget(i)
            if isinstance(maybe_tab, JsonTab):
                maybe_tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_tab_tooltip_uses_full_path(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        full_path = "/tmp/very/deep/path/data.json"
        tab = win._add_tab(data={"a": 1}, file_path=None)
        assert tab is not None
        tab.io.file_path = full_path
        win._refresh_tab_presentation(tab)
        index = win.tabWidget.indexOf(tab)
        assert index >= 0
        assert win.tabWidget.tabToolTip(index) == full_path
    finally:
        for i in range(win.tabWidget.count()):
            maybe_tab = win.tabWidget.widget(i)
            if isinstance(maybe_tab, JsonTab):
                maybe_tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_go_to_selector_action_is_window_scoped_and_tab_gated(qtbot, monkeypatch):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        win.update_actions()
        assert not win.navigationGoToSelectorAction.isEnabled()

        tab = win._add_tab(data={"a": {"b": 1}}, file_path=None)
        assert tab is not None
        win.update_actions()

        assert win.navigationGoToSelectorAction.isEnabled()
        assert win.navigationGoToSelectorAction.shortcut().toString() == "Ctrl+G"
        assert win.navigationGoToSelectorAction.text().replace("&", "").startswith("Go to Selector")
        assert win.navigationGoToSelectorAction in win.navigationMenu.actions()

        triggered: list[bool] = []
        monkeypatch.setattr(
            tab.navigation,
            "prompt_go_to_selector",
            lambda: triggered.append(True) or True,
        )
        win.navigationGoToSelectorAction.trigger()
        assert triggered == [True]
    finally:
        for i in range(win.tabWidget.count()):
            maybe_tab = win.tabWidget.widget(i)
            if isinstance(maybe_tab, JsonTab):
                maybe_tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_navigation_menu_groups_actions_in_scope_order(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        tab = win._add_tab(data={"a": 1, "b": 2}, file_path=None)
        assert tab is not None
        win.update_actions()

        entries = win.navigationMenu.actions()
        labels = [action.text().split("\t")[0].replace("&", "") for action in entries if not action.isSeparator()]
        assert labels == [
            "Back",
            "Forward",
            "Go to Selector…",
            "Go to Parent",
            "Go to Child",
            "Go to Sibling",
            "Previous Sibling",
            "Next Sibling",
            "First Sibling",
            "Last Sibling",
            "Up 10 Rows",
            "Down 10 Rows",
        ]
        assert [index for index, action in enumerate(entries) if action.isSeparator()] == [3, 6, 12]

        assert win.navigationGoToSiblingAction.shortcut().toString() == ""
        sibling_text = win.navigationGoToSiblingAction.text()
        assert "\tAlt+G" in sibling_text
        assert "Alt+G" not in sibling_text.split("\t")[0]
    finally:
        for i in range(win.tabWidget.count()):
            maybe_tab = win.tabWidget.widget(i)
            if isinstance(maybe_tab, JsonTab):
                maybe_tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()


def test_go_to_sibling_action_follows_structural_availability(qtbot, monkeypatch):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        win.update_actions()
        assert not win.navigationGoToSiblingAction.isEnabled()

        tab = win._add_tab(data={"a": 1, "b": 2}, file_path=None)
        assert tab is not None
        win.update_actions()
        assert win.navigationGoToSiblingAction.isEnabled()

        triggered: list[bool] = []
        monkeypatch.setattr(
            tab.navigation,
            "go_to_sibling",
            lambda: triggered.append(True) or True,
        )
        win.navigationGoToSiblingAction.trigger()
        assert triggered == [True]

        tab.search_edit.setText("a")
        tab.view_controller.apply_filter()
        win.update_actions()
        assert not win.navigationGoToSiblingAction.isEnabled()
    finally:
        for i in range(win.tabWidget.count()):
            maybe_tab = win.tabWidget.widget(i)
            if isinstance(maybe_tab, JsonTab):
                maybe_tab.undo_stack.setClean()
        win.close()
        win.deleteLater()
        QApplication.processEvents()

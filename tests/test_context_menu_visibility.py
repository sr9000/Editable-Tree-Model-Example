from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, QModelIndex, QPoint
from PySide6.QtWidgets import QApplication, QMenu

from documents.controllers import navigation as navigation_module
from documents.tab import JsonTab
from tree_actions.context_menu import show_context_menu
from tree_actions.structure import collapse_selection_recursive, expand_selection_recursive


def _set_current_source_row(tab: JsonTab, source_index: QModelIndex) -> None:
    view_index = tab.view_controller.source_to_view(source_index)
    sm = tab.view.selectionModel()
    sm.select(
        view_index,
        QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows,
    )
    sm.setCurrentIndex(view_index, QItemSelectionModel.SelectionFlag.NoUpdate)


def _find_action(menu: QMenu, text: str):
    for action in menu.actions():
        if action.text() == text:
            return action
    return None


def _collect_labels(menu: QMenu) -> set[str]:
    labels: set[str] = set()
    for action in menu.actions():
        submenu = action.menu()
        if submenu is not None:
            labels |= _collect_labels(submenu)
        elif action.text():
            labels.add(action.text())
    return labels


def test_context_menu_hides_inactive_actions_without_selection(qtbot):
    tab = JsonTab(lambda *_: None, data={"obj": {"x": 1}}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    QApplication.processEvents()

    menu = show_context_menu(tab.view, QPoint(-100, -100), execute=False)
    assert menu is not None
    labels = _collect_labels(menu)

    assert "Copy" not in labels
    assert "Copy Selector" not in labels
    assert "Cut" not in labels
    assert "Delete" not in labels
    assert "Move Up" not in labels


def test_context_menu_uses_recursive_expand_collapse_labels(qtbot):
    tab = JsonTab(lambda *_: None, data={"obj": {"x": 1}, "tail": 2}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()

    root = tab.model.index(0, 0, QModelIndex())
    obj_row = tab.model.index(0, 0, root)
    _set_current_source_row(tab, obj_row)
    position = tab.view.visualRect(tab.view_controller.source_to_view(obj_row)).center()

    menu = show_context_menu(tab.view, position, execute=False)
    assert menu is not None
    labels = _collect_labels(menu)

    assert "Expand Recursively" in labels
    assert "Collapse Recursively" in labels
    assert "Expand All" not in labels
    assert "Collapse All" not in labels


def test_recursive_expand_collapse_scope_to_selected_subtree(qtbot):
    tab = JsonTab(lambda *_: None, data={"a": {"x": {"k": 1}}, "b": {"y": 2}}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()

    root = tab.model.index(0, 0, QModelIndex())
    a_row = tab.model.index(0, 0, root)
    b_row = tab.model.index(1, 0, root)
    a_child = tab.model.index(0, 0, a_row)

    tab.view.collapseAll()
    _set_current_source_row(tab, a_row)
    assert expand_selection_recursive(tab.view)

    assert tab.view.isExpanded(tab.view_controller.source_to_view(a_row))
    assert tab.view.isExpanded(tab.view_controller.source_to_view(a_child))
    assert not tab.view.isExpanded(tab.view_controller.source_to_view(b_row))

    tab.view.expandAll()
    assert tab.view.isExpanded(tab.view_controller.source_to_view(b_row))
    _set_current_source_row(tab, a_row)
    assert collapse_selection_recursive(tab.view)

    assert not tab.view.isExpanded(tab.view_controller.source_to_view(a_row))
    assert tab.view.isExpanded(tab.view_controller.source_to_view(b_row))


def _menu_at(tab: JsonTab, source_index: QModelIndex) -> QMenu:
    position = tab.view.visualRect(tab.view_controller.source_to_view(source_index)).center()
    menu = show_context_menu(tab.view, position, execute=False)
    assert menu is not None
    return menu


def test_copy_selector_copies_one_row(qtbot):
    tab = JsonTab(lambda *_: None, data={"a": [10, {"b": 2}]}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()

    root = tab.model.index(0, 0, QModelIndex())
    first = tab.model.index(0, 0, tab.model.index(0, 0, root))
    _set_current_source_row(tab, first)

    action = _find_action(_menu_at(tab, first), "Copy Selector")
    assert action is not None
    assert action.isEnabled()
    action.trigger()
    assert QApplication.clipboard().text() == "$.a[0]"


def test_copy_selector_copies_multiple_rows_in_source_order(qtbot):
    tab = JsonTab(lambda *_: None, data={"a": [10, 20]}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()

    root = tab.model.index(0, 0, QModelIndex())
    a_row = tab.model.index(0, 0, root)
    first = tab.model.index(0, 0, a_row)
    second = tab.model.index(1, 0, a_row)

    first_view = tab.view_controller.source_to_view(first)
    second_view = tab.view_controller.source_to_view(second)
    sm = tab.view.selectionModel()
    sm.select(first_view, QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
    sm.select(second_view, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
    sm.setCurrentIndex(first_view, QItemSelectionModel.SelectionFlag.NoUpdate)

    action = _find_action(_menu_at(tab, first), "Copy Selector")
    assert action is not None
    action.trigger()
    assert QApplication.clipboard().text() == "$.a[0]\n$.a[1]"


def test_copy_selector_stays_available_while_filtering(qtbot):
    tab = JsonTab(lambda *_: None, data={"a": ["needle", "other"]}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    tab.view_controller.search_edit.setText("needle")
    qtbot.wait(350)

    first = tab.view_controller.index_from_path((0, 0))
    _set_current_source_row(tab, first)

    action = _find_action(_menu_at(tab, first), "Copy Selector")
    assert action is not None
    assert action.isEnabled()
    action.trigger()
    assert QApplication.clipboard().text() == "$.a[0]"


def _navigation_submenu(menu: QMenu) -> QMenu:
    for action in menu.actions():
        if action.text() == "Navigation":
            submenu = action.menu()
            assert submenu is not None
            return submenu
    raise AssertionError("Navigation submenu missing")


def test_context_navigation_submenu_is_row_local_and_ordered(qtbot):
    tab = JsonTab(lambda *_: None, data={"a": 1, "b": 2}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()

    first = tab.view_controller.index_from_path((0,))
    _set_current_source_row(tab, first)
    submenu = _navigation_submenu(_menu_at(tab, first))

    entries = submenu.actions()
    labels = [action.text().split("\t")[0] for action in entries if action.text()]
    assert labels == [
        "Go to Parent",
        "Go to Child",
        "Go to Sibling",
        "Previous Sibling",
        "Next Sibling",
        "First Sibling",
        "Last Sibling",
    ]
    shortcuts = {
        action.text().split("\t")[0]: action.text().split("\t")[1] for action in entries if "\t" in action.text()
    }
    assert shortcuts == {
        "Go to Parent": "Alt+Up",
        "Go to Child": "Alt+Down",
        "Go to Sibling": "Alt+G",
        "Previous Sibling": "Ctrl+Up",
        "Next Sibling": "Ctrl+Down",
        "First Sibling": "Ctrl+Shift+Home",
        "Last Sibling": "Ctrl+Shift+End",
    }
    for removed in ("Up 10 Rows", "Down 10 Rows", "Back", "Forward"):
        assert removed not in labels


def test_context_go_to_sibling_opens_the_picker(qtbot, monkeypatch):
    tab = JsonTab(lambda *_: None, data={"a": 1, "b": 2, "c": 3}, show_root=True)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()

    first = tab.view_controller.index_from_path((0,))
    _set_current_source_row(tab, first)
    submenu = _navigation_submenu(_menu_at(tab, first))
    action = _find_action(submenu, "Go to Sibling\tAlt+G")
    assert action is not None
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda parent, names, initial_selection=None: "c",
    )

    action.trigger()
    QApplication.processEvents()

    assert tab.view_controller.current_path() == (2,)

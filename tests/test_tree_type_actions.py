from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtWidgets import QAbstractItemView, QApplication, QComboBox, QStyleOptionViewItem

from documents.tab import JsonTab
from tree.types import BASIC_USER_SELECTABLE_TYPES, USER_SELECTABLE_TYPES, JsonType


def _make_tab(qtbot, data, *, show_root: bool = False, statuses=None):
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


def _visible_combos(tab: JsonTab) -> list[QComboBox]:
    return [combo for combo in tab.view.findChildren(QComboBox) if combo.parent() is tab.view.viewport()]


def _combo_types(combo: QComboBox) -> list[JsonType]:
    return [combo.itemData(index) for index in range(combo.count())]


def test_basic_type_menu_contains_only_basic_types(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    delegate = tab.view_state.type_delegate
    delegate.set_type_menu_mode("basic")
    index = tab.view.currentIndex().siblingAtColumn(1)

    editor = delegate.createEditor(tab.view.viewport(), QStyleOptionViewItem(), index)
    types = _combo_types(editor)
    assert types == list(BASIC_USER_SELECTABLE_TYPES)
    assert JsonType.UNICODE not in types
    assert JsonType.SECRET_LINE not in types
    assert JsonType.DATE not in types
    assert JsonType.BYTES not in types
    assert JsonType.COLOR_RGB not in types
    delegate.destroyEditor(editor, index)


def test_full_type_menu_contains_specialized_types(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    delegate = tab.view_state.type_delegate
    delegate.set_type_menu_mode("full")
    index = tab.view.currentIndex().siblingAtColumn(1)

    editor = delegate.createEditor(tab.view.viewport(), QStyleOptionViewItem(), index)
    types = _combo_types(editor)
    assert types == list(USER_SELECTABLE_TYPES)
    assert JsonType.UNICODE in types
    assert JsonType.TEXT in types
    assert JsonType.SECRET_LINE in types
    assert JsonType.DATE in types
    assert JsonType.BYTES in types
    assert JsonType.COLOR_RGB in types
    assert JsonType.COLOR_RGBA in types
    delegate.destroyEditor(editor, index)


def test_basic_type_menu_includes_current_specialized_type(qtbot):
    tab = _make_tab(qtbot, {"color": "#ff0000"})
    _select(tab, 0)
    type_index = tab.view.currentIndex().siblingAtColumn(1)
    if tab.model.get_item(tab.model.index(0, 0)).json_type is not JsonType.COLOR_RGB:
        assert tab.editing.commands.push_change_type(type_index, JsonType.COLOR_RGB)
    assert tab.model.get_item(tab.model.index(0, 0)).json_type is JsonType.COLOR_RGB

    delegate = tab.view_state.type_delegate
    delegate.set_type_menu_mode("basic")
    editor = delegate.createEditor(tab.view.viewport(), QStyleOptionViewItem(), type_index)
    types = _combo_types(editor)
    assert JsonType.COLOR_RGB in types
    assert types[: len(BASIC_USER_SELECTABLE_TYPES)] == list(BASIC_USER_SELECTABLE_TYPES)
    delegate.destroyEditor(editor, type_index)


def test_open_type_menu_for_current_row_uses_basic_mode(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)

    assert tab.editing.inline.open_type_menu_for_current_row(full=False)
    QApplication.processEvents()
    combos = _visible_combos(tab)
    assert combos
    assert _combo_types(combos[-1]) == list(BASIC_USER_SELECTABLE_TYPES)
    combos[-1].hidePopup()


def test_open_type_menu_for_current_row_uses_full_mode(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)

    assert tab.editing.inline.open_type_menu_for_current_row(full=True)
    QApplication.processEvents()
    combos = _visible_combos(tab)
    assert combos
    assert _combo_types(combos[-1]) == list(USER_SELECTABLE_TYPES)
    combos[-1].hidePopup()


def test_t_key_opens_basic_menu_and_shift_t_opens_full(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)

    qtbot.keyClick(tab.view.viewport(), Qt.Key.Key_T)
    QApplication.processEvents()
    combos = _visible_combos(tab)
    assert combos
    assert _combo_types(combos[-1]) == list(BASIC_USER_SELECTABLE_TYPES)
    combos[-1].hidePopup()
    tab.view.closePersistentEditor(tab.view.currentIndex())
    QApplication.processEvents()

    _select(tab, 0)
    qtbot.keyClick(tab.view.viewport(), Qt.Key.Key_T, Qt.KeyboardModifier.ShiftModifier)
    QApplication.processEvents()
    combos = _visible_combos(tab)
    assert combos
    assert _combo_types(combos[-1]) == list(USER_SELECTABLE_TYPES)
    combos[-1].hidePopup()


def test_modified_t_other_than_shift_does_nothing(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    before = len(_visible_combos(tab))

    qtbot.keyClick(tab.view.viewport(), Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier)
    QApplication.processEvents()
    assert len(_visible_combos(tab)) == before


def test_type_shortcut_is_inactive_while_inline_editing(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    name_index = tab.view.currentIndex().siblingAtColumn(0)
    tab.view.setCurrentIndex(name_index)
    tab.view.edit(name_index)
    QApplication.processEvents()
    assert tab.view.state() == QAbstractItemView.State.EditingState

    assert tab.editing.inline.open_type_menu_for_current_row(full=False) is False


def test_type_shortcut_does_nothing_on_read_only_row(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    tab.editability.set_read_only(True)
    QApplication.processEvents()

    assert tab.editing.inline.open_type_menu_for_current_row(full=False) is False
    assert tab.editing.inline.open_type_menu_for_current_row(full=True) is False


def test_type_shortcuts_work_while_filter_active(qtbot):
    tab = _make_tab(qtbot, {"alpha": 1})
    _select(tab, 0)
    tab.search_edit.setText("alpha")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    assert tab.editing.inline.open_type_menu_for_current_row(full=False)
    QApplication.processEvents()
    combos = _visible_combos(tab)
    assert combos
    combos[-1].hidePopup()


def test_opening_without_choosing_keeps_type_and_value(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    item = tab.model.get_item(tab.model.index(0, 0))
    before_type = item.json_type
    before_value = item.value

    assert tab.editing.inline.open_type_menu_for_current_row(full=False)
    QApplication.processEvents()
    tab.view.closePersistentEditor(tab.view.currentIndex())
    QApplication.processEvents()

    item = tab.model.get_item(tab.model.index(0, 0))
    assert item.json_type == before_type
    assert item.value == before_value

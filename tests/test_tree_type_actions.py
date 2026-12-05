from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractItemView, QApplication, QColorDialog, QComboBox, QStyleOptionViewItem

from documents.tab import JsonTab
from tree.types import BASIC_USER_SELECTABLE_TYPES, USER_SELECTABLE_TYPES, JsonType
from tree_actions.context_menu import show_context_menu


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


def _row_item(tab: JsonTab):
    return tab.model.get_item(tab.model.index(0, 0))


def _open_type_menu(tab: JsonTab, *, full: bool = False) -> QComboBox:
    assert tab.editing.inline.open_type_menu_for_current_row(full=full)
    QApplication.processEvents()
    combos = _visible_combos(tab)
    assert combos
    return combos[-1]


def _mouse_activate_entry(combo: QComboBox, json_type: JsonType) -> None:
    """Click *json_type* in the open combo popup, as a user would."""
    row = combo.findData(json_type)
    assert row >= 0
    rect = combo.view().visualRect(combo.model().index(row, 0))
    QTest.mouseClick(combo.view().viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, rect.center())


def _wait_for_color_picker(tab: JsonTab, qtbot) -> QColorDialog:
    qtbot.waitUntil(lambda: bool(tab.findChildren(QColorDialog)), timeout=3000)
    return tab.findChildren(QColorDialog)[-1]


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


# ---------------------------------------------------------------------------
# Popup activation: mouse, Enter and dismissal
# ---------------------------------------------------------------------------


def test_mouse_activation_in_type_menu_commits(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    combo = _open_type_menu(tab, full=False)

    _mouse_activate_entry(combo, JsonType.BOOLEAN)

    assert _row_item(tab).json_type is JsonType.BOOLEAN
    assert tab.view.state() != QAbstractItemView.State.EditingState
    # Activation plus a possible focus-out must not record a second command.
    assert tab.undo_stack.count() == 1

    # Choosing a type reopens a value editor for the new type (existing
    # behaviour). Close it and verify the view is responsive again.
    QApplication.processEvents()
    if tab.view.state() == QAbstractItemView.State.EditingState:
        combos = _visible_combos(tab)
        if combos:
            qtbot.keyClick(combos[-1], Qt.Key.Key_Escape)
            QApplication.processEvents()
    qtbot.keyClick(tab.view.viewport(), Qt.Key.Key_Down)
    QApplication.processEvents()
    assert tab.view.currentIndex().row() == 1


def test_enter_activation_in_type_menu_popup_commits(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    combo = _open_type_menu(tab, full=False)

    row = combo.findData(JsonType.BOOLEAN)
    assert row >= 0
    combo.setCurrentIndex(row)
    qtbot.keyClick(combo.view(), Qt.Key.Key_Return)

    assert _row_item(tab).json_type is JsonType.BOOLEAN
    assert tab.view.state() != QAbstractItemView.State.EditingState


def test_type_cell_context_menu_activation_commits(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    type_index = tab.view.currentIndex().siblingAtColumn(1)
    position = tab.view.visualRect(type_index).center()

    # Column 1 opens the type combo instead of a menu.
    assert show_context_menu(tab.view, position, execute=False) is None
    QApplication.processEvents()
    combos = _visible_combos(tab)
    assert combos
    _mouse_activate_entry(combos[-1], JsonType.BOOLEAN)

    assert _row_item(tab).json_type is JsonType.BOOLEAN
    assert tab.view.state() != QAbstractItemView.State.EditingState


def test_escape_dismissal_keeps_type_and_value(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    item = _row_item(tab)
    before_type, before_value = item.json_type, item.value
    combo = _open_type_menu(tab, full=False)

    qtbot.keyClick(combo.view(), Qt.Key.Key_Escape)
    QApplication.processEvents()

    item = _row_item(tab)
    assert item.json_type == before_type
    assert item.value == before_value


# ---------------------------------------------------------------------------
# RGB/RGBA picker lifetime: accept, cancel and responsiveness
# ---------------------------------------------------------------------------


def test_rgb_type_from_menu_opens_picker_and_accept_commits(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, 0)
    combo = _open_type_menu(tab, full=True)

    _mouse_activate_entry(combo, JsonType.COLOR_RGB)

    assert _row_item(tab).json_type is JsonType.COLOR_RGB
    assert tab.view.state() != QAbstractItemView.State.EditingState
    dialog = _wait_for_color_picker(tab, qtbot)
    assert dialog in tab.view_state.value_delegate._active_dialogs
    # Must stay a plain QColorDialog: a Python subclass leaves the modal
    # blocker in Qt's stack on Wayland after the dialog closes.
    assert type(dialog) is QColorDialog
    # A plain QColorDialog keeps the constructed colour; a subclassed one
    # reset it to white in the affected PySide6 version.
    assert dialog.currentColor().name() == _row_item(tab).value
    dialog.setCurrentColor(QColor("#123456"))
    dialog.accept()
    QApplication.processEvents()

    assert _row_item(tab).value == "#123456"
    assert tab.view.state() != QAbstractItemView.State.EditingState
    assert dialog not in tab.view_state.value_delegate._active_dialogs
    assert QApplication.activeModalWidget() is None


def test_color_picker_starts_from_existing_rgb_value(qtbot):
    tab = _make_tab(qtbot, {"color": "#123456"})
    _select(tab, 0)
    item = _row_item(tab)
    assert item.json_type is JsonType.COLOR_RGB

    value_index = tab.model.index(0, 2)
    view_index = tab.view_controller.source_to_view(value_index)
    tab.view.setCurrentIndex(view_index)
    tab.view.edit(view_index)

    dialog = _wait_for_color_picker(tab, qtbot)
    assert dialog.testOption(QColorDialog.ColorDialogOption.DontUseNativeDialog)
    assert dialog.currentColor().name() == "#123456"
    dialog.reject()
    QApplication.processEvents()


def test_rgba_picker_preserves_existing_alpha(qtbot):
    tab = _make_tab(qtbot, {"color": "#12345680"})
    _select(tab, 0)
    item = _row_item(tab)
    assert item.json_type is JsonType.COLOR_RGBA

    value_index = tab.model.index(0, 2)
    view_index = tab.view_controller.source_to_view(value_index)
    tab.view.setCurrentIndex(view_index)
    tab.view.edit(view_index)

    dialog = _wait_for_color_picker(tab, qtbot)
    assert dialog.currentColor().name() == "#123456"
    assert dialog.currentColor().alpha() == 0x80
    dialog.reject()
    QApplication.processEvents()


def test_rgb_picker_cancel_keeps_value_and_restores_tree(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, 0)
    combo = _open_type_menu(tab, full=True)

    _mouse_activate_entry(combo, JsonType.COLOR_RGB)
    before_value = _row_item(tab).value
    dialog = _wait_for_color_picker(tab, qtbot)
    assert dialog in tab.view_state.value_delegate._active_dialogs
    dialog.reject()
    QApplication.processEvents()

    item = _row_item(tab)
    assert item.json_type is JsonType.COLOR_RGB
    assert item.value == before_value
    assert tab.view.state() != QAbstractItemView.State.EditingState
    assert dialog not in tab.view_state.value_delegate._active_dialogs
    assert QApplication.activeModalWidget() is None
    qtbot.keyClick(tab.view.viewport(), Qt.Key.Key_Down)
    QApplication.processEvents()
    assert tab.view.currentIndex().row() == 1

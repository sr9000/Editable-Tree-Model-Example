"""Shortcut and context-menu tests for the subtype target controller."""

from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QAbstractItemView, QApplication, QMenu

import documents.states.editing.subtype_controller as subtype_controller
from documents.tab import JsonTab
from tree_actions.context_menu import show_context_menu

_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
_LEAP_MONTHS = ["February  leap day" if name == "February" else name for name in _MONTHS]


def _make_tab(qtbot, data, *, show_root: bool = False) -> JsonTab:
    tab = JsonTab(lambda *_: None, data=data, show_root=show_root)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()
    return tab


def _select(tab: JsonTab, *paths: tuple[int, ...], column: int = 0) -> None:
    sm = tab.view.selectionModel()
    first, *rest = paths
    source = tab.view_controller.index_from_path(first).siblingAtColumn(column)
    view = tab.view_controller.source_to_view(source)
    sm.setCurrentIndex(view, QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
    for path in rest:
        source = tab.view_controller.index_from_path(path).siblingAtColumn(column)
        sm.select(
            tab.view_controller.source_to_view(source),
            QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows,
        )


def _item_at(tab: JsonTab, *path: int):
    return tab.model.get_item(tab.view_controller.index_from_path(path).siblingAtColumn(0))


def _close_menus(tab: JsonTab) -> None:
    for menu in tab.view.findChildren(QMenu):
        menu.close()
    QApplication.processEvents()


def _visible_menus(tab: JsonTab) -> list[QMenu]:
    return [menu for menu in tab.view.findChildren(QMenu) if menu.isVisible()]


def _open_alt_t(tab: JsonTab) -> QMenu:
    QTest.keyClick(tab.view.viewport(), Qt.Key.Key_T, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    menus = _visible_menus(tab)
    assert menus, "Alt+T did not open a subtype menu"
    return menus[-1]


def _labels(menu: QMenu) -> list[str]:
    return [action.text() for action in menu.actions() if action.text()]


def _action(menu: QMenu, label: str):
    for action in menu.actions():
        if action.text() == label:
            return action
    raise AssertionError(f"missing action {label!r} in {_labels(menu)}")


def _trigger(menu: QMenu, label: str) -> None:
    _action(menu, label).trigger()
    menu.close()
    QApplication.processEvents()


def _submenu(menu: QMenu, label: str) -> QMenu:
    submenu = _action(menu, label).menu()
    assert submenu is not None, f"{label!r} is not a submenu"
    return submenu


def _trigger_submenu(menu: QMenu, parent: str, label: str) -> None:
    _action(_submenu(menu, parent), label).trigger()
    menu.close()
    QApplication.processEvents()


def _checked(menu: QMenu) -> list:
    checked = [action for action in menu.actions() if action.isCheckable() and action.isChecked()]
    for action in menu.actions():
        submenu = action.menu()
        if submenu is not None:
            checked.extend(item for item in submenu.actions() if item.isCheckable() and item.isChecked())
    return checked


# ---------------------------------------------------------------------------
# Alt+T
# ---------------------------------------------------------------------------


def test_alt_t_opens_from_every_column_without_moving_current_cell(qtbot):
    tab = _make_tab(qtbot, {"a": 4})
    for column in (0, 1, 2):
        _select(tab, (0,), column=column)
        before = tab.view.currentIndex()
        menu = _open_alt_t(tab)
        assert tab.view.currentIndex() == before
        assert _labels(menu) == ["Zero", "Negate", "Null"]
        _close_menus(tab)


def test_alt_t_checks_the_current_target(qtbot):
    tab = _make_tab(qtbot, {"a": 0, "p": 0.33})
    _select(tab, (0,))
    menu = _open_alt_t(tab)
    assert _action(menu, "Zero").isChecked()
    _close_menus(tab)

    _select(tab, (1,))
    menu = _open_alt_t(tab)
    assert _action(menu, "1/3  percent ~1/3").isChecked()
    _close_menus(tab)


def test_state_targets_share_one_exclusive_radio_group(qtbot):
    tab = _make_tab(qtbot, {"a": 3.0})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    rounded = _action(menu, "Round")
    assert rounded.isCheckable()
    assert rounded.isChecked()
    group = rounded.actionGroup()
    assert group is not None
    assert group.isExclusive()

    round_negative = _action(menu, "Round negative")
    assert not round_negative.isCheckable()
    assert round_negative.actionGroup() is None

    negate = _action(menu, "Negate")
    assert not negate.isCheckable()
    assert negate.actionGroup() is None

    checked = [action for action in menu.actions() if action.isCheckable() and action.isChecked()]
    assert checked == [rounded]
    _close_menus(tab)


def test_round_negative_is_a_plain_action(qtbot):
    tab = _make_tab(qtbot, {"a": 3.7})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    round_negative = _action(menu, "Round negative")
    assert not round_negative.isCheckable()
    assert round_negative.actionGroup() is None
    assert not round_negative.text().startswith(subtype_controller._CHECK_MARK)
    _close_menus(tab)


def test_disagreeing_selection_marks_no_state_target(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, (0,), (1,))
    menu = _open_alt_t(tab)

    assert not any(action.isCheckable() and action.isChecked() for action in menu.actions())
    _close_menus(tab)


def test_fallback_uses_a_check_mark_when_the_style_draws_no_indicator(qtbot, monkeypatch):
    monkeypatch.setattr(subtype_controller, "_supports_exclusive_indicator", lambda _style: False)

    tab = _make_tab(qtbot, {"a": 3.0})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    rounded = _action(menu, f"{subtype_controller._CHECK_MARK} Round")
    assert not rounded.isCheckable()
    assert rounded.actionGroup() is None
    assert not any(action.isCheckable() for action in menu.actions())
    assert "Negate" in _labels(menu)
    _close_menus(tab)


def test_radio_branch_keeps_bare_labels_when_indicator_is_supported(qtbot, monkeypatch):
    monkeypatch.setattr(subtype_controller, "_supports_exclusive_indicator", lambda _style: True)

    tab = _make_tab(qtbot, {"a": 0})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    zero = _action(menu, "Zero")
    assert zero.isCheckable()
    assert zero.isChecked()
    assert zero.actionGroup() is not None
    _close_menus(tab)


def test_alt_t_applies_multi_row_target_as_one_undo_step(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, (0,), (1,))
    menu = _open_alt_t(tab)
    _trigger(menu, "Negate")

    assert _item_at(tab, 0).value == -1
    assert _item_at(tab, 1).value == -2
    assert tab.undo_stack.count() == 1
    tab.undo_stack.undo()
    assert _item_at(tab, 0).value == 1
    assert _item_at(tab, 1).value == 2


def test_alt_t_does_not_open_for_rows_without_targets(qtbot):
    tab = _make_tab(qtbot, {"price": "$5"})
    _select(tab, (0,))
    QTest.keyClick(tab.view.viewport(), Qt.Key.Key_T, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    assert _visible_menus(tab) == []


def test_alt_t_does_not_open_for_read_only_rows(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, (0,))
    tab.editability.set_read_only(True)
    QApplication.processEvents()
    QTest.keyClick(tab.view.viewport(), Qt.Key.Key_T, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    assert _visible_menus(tab) == []


def test_alt_t_does_not_open_for_the_root_row(qtbot):
    tab = _make_tab(qtbot, {"a": 1}, show_root=True)
    root = tab.model.index(0, 0)
    view = tab.view_controller.source_to_view(root)
    sm = tab.view.selectionModel()
    sm.setCurrentIndex(view, QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
    QTest.keyClick(tab.view.viewport(), Qt.Key.Key_T, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    assert _visible_menus(tab) == []


def test_alt_t_does_nothing_while_an_inline_editor_is_open(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, (0,), column=2)
    tab.view.edit(tab.view.currentIndex())
    QApplication.processEvents()
    assert tab.view.state() == QAbstractItemView.State.EditingState

    QTest.keyClick(tab.view.viewport(), Qt.Key.Key_T, Qt.KeyboardModifier.AltModifier)
    QApplication.processEvents()
    assert _visible_menus(tab) == []


def test_alt_t_stays_available_while_filtering(qtbot):
    tab = _make_tab(qtbot, {"alpha": 1, "beta": 2})
    tab.search_edit.setText("alpha")
    tab.view_controller.apply_filter()
    QApplication.processEvents()
    _select(tab, (0,))
    menu = _open_alt_t(tab)
    assert "Null" in _labels(menu)
    _close_menus(tab)


# ---------------------------------------------------------------------------
# Date month submenus
# ---------------------------------------------------------------------------


def test_date_menu_nests_month_submenus(qtbot):
    tab = _make_tab(qtbot, {"d": "2024-06-18"})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    assert [action.text() for action in menu.actions() if action.menu()] == ["1st", "Last day"]
    assert _labels(_submenu(menu, "1st")) == _MONTHS
    assert _labels(_submenu(menu, "Last day")) == _LEAP_MONTHS
    assert _labels(menu) == ["1st", "Last day", "Leap day", "Null"]
    _close_menus(tab)


def test_date_menu_checks_the_current_month_entry(qtbot, monkeypatch):
    monkeypatch.setattr(subtype_controller, "_supports_exclusive_indicator", lambda _style: True)

    tab = _make_tab(qtbot, {"d": "2024-06-01"})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    june = _action(_submenu(menu, "1st"), "June")
    assert june.isCheckable()
    assert june.isChecked()
    assert [action.text() for action in _checked(menu)] == ["June"]
    _close_menus(tab)


def test_leap_day_type_menu_checks_last_day_february_and_keeps_leap_plain(qtbot, monkeypatch):
    monkeypatch.setattr(subtype_controller, "_supports_exclusive_indicator", lambda _style: True)

    tab = _make_tab(qtbot, {"d": "2024-02-29"})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    assert [action.text() for action in _checked(menu)] == ["February  leap day"]
    assert _action(_submenu(menu, "Last day"), "February  leap day").isChecked()

    leap = _action(menu, "Leap day")
    assert not leap.isCheckable()
    assert leap.actionGroup() is None
    _close_menus(tab)


def test_date_menu_fallback_marks_months_inside_submenus(qtbot, monkeypatch):
    monkeypatch.setattr(subtype_controller, "_supports_exclusive_indicator", lambda _style: False)

    tab = _make_tab(qtbot, {"d": "2024-06-01"})
    _select(tab, (0,))
    menu = _open_alt_t(tab)

    first = _submenu(menu, "1st")
    june = _action(first, f"{subtype_controller._CHECK_MARK} June")
    assert not june.isCheckable()
    assert not any(action.isCheckable() for action in first.actions())
    assert not any(action.isSeparator() for action in first.actions())
    assert not any(action.isSeparator() for action in _submenu(menu, "Last day").actions())

    separators = [index for index, action in enumerate(menu.actions()) if action.isSeparator()]
    assert len(separators) == 1
    assert menu.actions()[separators[0] + 1].text() == "Null"
    _close_menus(tab)


# ---------------------------------------------------------------------------
# Context submenu
# ---------------------------------------------------------------------------


def _context_menu_for(tab: JsonTab, path: tuple[int, ...], column: int) -> QMenu | None:
    source = tab.view_controller.index_from_path(path).siblingAtColumn(column)
    view = tab.view_controller.source_to_view(source)
    position = tab.view.visualRect(view).center()
    return show_context_menu(tab.view, position, execute=False)


def _subtype_submenu(menu: QMenu) -> QMenu | None:
    for action in menu.actions():
        if action.text() == "Subtype":
            return action.menu()
    return None


def test_context_subtype_submenu_follows_the_paste_group(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, (0,))
    QApplication.clipboard().setText('{"x": 1}')
    QApplication.processEvents()

    menu = _context_menu_for(tab, (0,), 0)
    assert menu is not None
    labels = [action.text() for action in menu.actions()]
    assert "Paste" in labels
    assert "Subtype" in labels
    assert labels.index("Subtype") > labels.index("Paste")
    submenu = _subtype_submenu(menu)
    assert submenu is not None
    assert "Negate" in _labels(submenu)
    menu.close()


def test_context_subtype_submenu_applies_to_the_selection(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    _select(tab, (0,), (1,))
    menu = _context_menu_for(tab, (0,), 2)
    assert menu is not None
    submenu = _subtype_submenu(menu)
    assert submenu is not None
    _trigger(submenu, "Negate")
    menu.close()

    assert _item_at(tab, 0).value == -1
    assert _item_at(tab, 1).value == -2
    assert tab.undo_stack.count() == 1


def test_context_subtype_submenu_nests_month_targets(qtbot):
    tab = _make_tab(qtbot, {"a": "2023-01-05", "b": "2024-08-09"})
    _select(tab, (0,), (1,))
    menu = _context_menu_for(tab, (0,), 2)
    assert menu is not None
    submenu = _subtype_submenu(menu)
    assert submenu is not None

    assert [action.text() for action in submenu.actions() if action.menu()] == ["1st", "Last day"]
    assert _labels(_submenu(submenu, "1st")) == _MONTHS
    _trigger_submenu(submenu, "1st", "June")
    menu.close()

    assert _item_at(tab, 0).value == "2023-06-01"
    assert _item_at(tab, 1).value == "2024-06-01"
    assert tab.undo_stack.count() == 1


def test_context_subtype_submenu_is_absent_when_read_only(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, (0,))
    tab.editability.set_read_only(True)
    QApplication.processEvents()
    menu = _context_menu_for(tab, (0,), 0)
    assert menu is not None
    assert "Subtype" not in [action.text() for action in menu.actions()]
    menu.close()


def test_context_subtype_submenu_is_absent_on_the_root(qtbot):
    tab = _make_tab(qtbot, {"a": 1}, show_root=True)
    root = tab.model.index(0, 0)
    view = tab.view_controller.source_to_view(root)
    sm = tab.view.selectionModel()
    sm.setCurrentIndex(view, QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
    position = tab.view.visualRect(view).center()
    menu = show_context_menu(tab.view, position, execute=False)
    assert menu is not None
    assert "Subtype" not in [action.text() for action in menu.actions()]
    menu.close()


def test_context_type_cell_keeps_the_type_selector(qtbot):
    tab = _make_tab(qtbot, {"a": 1})
    _select(tab, (0,), column=1)
    menu = _context_menu_for(tab, (0,), 1)
    assert menu is None
    QApplication.processEvents()

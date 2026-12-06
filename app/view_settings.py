"""Presenter for View > Display Options."""

from __future__ import annotations

from PySide6.QtCore import QObject
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import QInputDialog, QMenu

from state.display_preferences import (
    MIN_MAX_NAVBAR_ITEMS,
    get_array_index_base,
    get_max_navbar_items,
    set_array_index_base,
    set_max_navbar_items,
)
from state.edit_limits import get_binary_inference_min_bytes, set_binary_inference_min_bytes
from units import format_bytes


class ViewSettingsPresenter(QObject):
    """Owns the Display Options submenu in the View menu."""

    def __init__(self, main_window) -> None:
        super().__init__(main_window)
        self._win = main_window
        self._build_display_options_menu()

    def _build_display_options_menu(self) -> None:
        win = self._win
        self.display_options_menu = QMenu(win.tr("Display Options"), win)

        self.base64_min_action = QAction(win)
        self.max_navbar_action = QAction(win)

        self.array_indices_menu = QMenu(win.tr("Array indices"), self.display_options_menu)
        self.array_index_group = QActionGroup(win)
        self.array_index_group.setExclusive(True)
        self.array_index_actions: dict[int, QAction] = {}
        for base in (0, 1):
            action = QAction(win.tr("0-based" if base == 0 else "1-based"), win)
            action.setCheckable(True)
            action.setData(base)
            action.triggered.connect(lambda _checked=False, value=base: self._set_array_index_base(value))
            self.array_index_group.addAction(action)
            self.array_indices_menu.addAction(action)
            self.array_index_actions[base] = action

        self.display_options_menu.addAction(self.base64_min_action)
        self.display_options_menu.addAction(self.max_navbar_action)
        self.display_options_menu.addMenu(self.array_indices_menu)

        self.base64_min_action.triggered.connect(self._set_base64_minimum)
        self.max_navbar_action.triggered.connect(self._set_max_navbar_items)
        self.display_options_menu.aboutToShow.connect(self.refresh_display_options_menu_entries)
        self.refresh_display_options_menu_entries()

        win.viewMenu.addMenu(self.display_options_menu)

    def refresh_display_options_menu_entries(self) -> None:
        win = self._win
        base64_min_bytes = get_binary_inference_min_bytes()
        max_navbar_items = get_max_navbar_items()
        index_base = get_array_index_base()

        self.base64_min_action.setText(
            win.tr("Base64 inference minimum bytes... ({value})").format(value=format_bytes(base64_min_bytes))
        )
        self.max_navbar_action.setText(win.tr("Max navigation items... ({value})").format(value=max_navbar_items))
        for base, action in self.array_index_actions.items():
            action.setChecked(base == index_base)

    def _prompt_value(self, *, title: str, label: str, current: int, minimum: int) -> int | None:
        value, ok = QInputDialog.getInt(self._win, title, label, current, minimum, 2_147_483_647, 1)
        if not ok:
            return None
        return int(value)

    def _set_base64_minimum(self) -> None:
        win = self._win
        current = get_binary_inference_min_bytes()
        value = self._prompt_value(
            title=win.tr("Base64 Inference Minimum Length"),
            label=win.tr("Interpret strings as base64 starting at length (bytes):"),
            current=current,
            minimum=1,
        )
        if value is None:
            return
        set_binary_inference_min_bytes(value)
        self.refresh_display_options_menu_entries()
        win.statusBar.showMessage(win.tr("Updated base64 inference minimum length"), 2000)

    def _set_max_navbar_items(self) -> None:
        win = self._win
        current = get_max_navbar_items()
        value = self._prompt_value(
            title=win.tr("Max Navigation Items"),
            label=win.tr("Maximum navbar items to show:"),
            current=current,
            minimum=MIN_MAX_NAVBAR_ITEMS,
        )
        if value is None:
            return
        set_max_navbar_items(value)
        self.refresh_display_options_menu_entries()
        self._win._apply_display_preferences()
        win.statusBar.showMessage(win.tr("Updated maximum navigation items"), 2000)

    def _set_array_index_base(self, base: int) -> None:
        win = self._win
        set_array_index_base(base)
        self.refresh_display_options_menu_entries()
        self._win._apply_display_preferences()
        win.statusBar.showMessage(win.tr("Updated array index display base"), 2000)


__all__ = ["ViewSettingsPresenter"]

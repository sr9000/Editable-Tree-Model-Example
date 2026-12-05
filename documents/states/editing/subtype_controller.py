"""Keyboard and context-menu controller for derived value subtypes."""

from __future__ import annotations

from functools import lru_cache
from typing import Iterable, Sequence

from PySide6.QtCore import QObject, QRect, Qt
from PySide6.QtGui import QActionGroup, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QAbstractItemView, QMenu, QMessageBox, QStyle, QStyleOptionMenuItem

from core.safe_mpq import safe_mpq_from_any
from documents.states.editing.context import EditingContext
from tree.types import JsonType
from tree_actions.selection import selected_source_rows
from tree_actions.subtypes import (
    SubmenuTarget,
    SubtypeTarget,
    TargetOperation,
    TargetOption,
    build_targets,
    new_value_for,
)

_CHECK_MARK = "\u2714"


def _probe_menu(style) -> QMenu | None:
    menu = QMenu()
    group = QActionGroup(menu)
    group.setExclusive(True)
    for _ in range(2):
        action = menu.addAction("probe")
        action.setCheckable(True)
        group.addAction(action)
    menu.ensurePolished()
    return menu


def _draw_probe(menu: QMenu, style, *, checked: bool) -> QPixmap | None:
    option = QStyleOptionMenuItem()
    option.initFrom(menu)
    option.font = menu.font()
    option.menuItemType = QStyleOptionMenuItem.MenuItemType.Normal
    option.checkType = QStyleOptionMenuItem.CheckType.Exclusive
    option.checked = checked
    option.text = "probe"
    option.rect = QRect(0, 0, 120, 24)
    pixmap = QPixmap(option.rect.size())
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
        style.drawControl(QStyle.ControlElement.CE_MenuItem, option, painter, menu)
    finally:
        painter.end()
    return pixmap


@lru_cache(maxsize=None)
def _supports_exclusive_indicator(style) -> bool:
    """True when *style* paints an indicator for an exclusive checked action.

    The probe compares the pixels of a checked and an unchecked exclusive menu
    item. A style that draws no indicator produces identical images, and the
    menu labels then carry a ``✔`` marker instead.
    """
    menu = _probe_menu(style)
    if menu is None:
        return False
    checked = _draw_probe(menu, style, checked=True)
    unchecked = _draw_probe(menu, style, checked=False)
    if checked is None or unchecked is None:
        return False
    return checked.toImage() != unchecked.toImage()


def _values_equal(left, right) -> bool:
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, str) or isinstance(right, str):
        return left == right
    left_q = safe_mpq_from_any(left)
    right_q = safe_mpq_from_any(right)
    if left_q is not None and right_q is not None:
        return left_q == right_q
    return left == right


class SubtypeController(QObject):
    """Own the subtype menu and route its targets through the gateway."""

    def __init__(self, context: EditingContext) -> None:
        super().__init__(context.tab)
        self._context = context
        self._active_menu: QMenu | None = None

    # ------------------------------------------------------------------
    # Menu construction
    # ------------------------------------------------------------------
    def options_for_rows(self, rows: Sequence) -> tuple[TargetOption | SubmenuTarget, ...]:
        model = self._context.tab.model
        items = [model.get_item(row) for row in rows if row.isValid() and model.get_item(row).parent_item is not None]
        return build_targets(items)

    def populate_menu(
        self,
        menu: QMenu,
        rows: Sequence,
        options: Iterable[TargetOption | SubmenuTarget] | None = None,
    ) -> bool:
        options = tuple(options) if options is not None else self.options_for_rows(rows)
        if not options:
            return False
        style = menu.style()
        radio = _supports_exclusive_indicator(style)
        group = QActionGroup(menu)
        group.setExclusive(True)
        submenus: dict[str, QMenu] = {}
        previous_group: str | None = None
        for option in options:
            if isinstance(option, SubmenuTarget):
                if previous_group is not None and option.group != previous_group:
                    menu.addSeparator()
                submenus[option.id] = menu.addMenu(option.label)
                previous_group = option.group
                continue
            target = option.target
            action_menu = submenus.get(target.parent_id) if target.parent_id else None
            if action_menu is None:
                if previous_group is not None and target.group != previous_group:
                    menu.addSeparator()
                action_menu = menu
                previous_group = target.group
            label = (
                f"{_CHECK_MARK} {option.label}" if option.checkable and not radio and option.checked else option.label
            )
            action = action_menu.addAction(label)
            action.setEnabled(option.enabled)
            if option.checkable:
                if radio:
                    action.setCheckable(True)
                    action.setChecked(option.checked)
                    group.addAction(action)
            if target.bold:
                font = QFont(menu.font())
                font.setBold(True)
                action.setFont(font)
            action.triggered.connect(
                lambda _checked=False, selected=target, selected_rows=tuple(rows): self.apply(selected, selected_rows)
            )
        return True

    def build_menu(self, rows: Sequence, parent=None) -> QMenu | None:
        options = self.options_for_rows(rows)
        if not options:
            return None
        menu = QMenu(parent) if parent is not None else QMenu()
        self.populate_menu(menu, rows, options)
        return menu

    def _current_row(self):
        tab = self._context.tab
        view = tab.view_state.view
        current = view.currentIndex()
        if not current.isValid():
            return None, None
        source = tab.view_controller.proxy_to_source(current)
        if not source.isValid():
            return None, None
        row = tab.model.index(source.row(), 0, source.parent())
        return current, row

    def _can_open(self, current) -> bool:
        tab = self._context.tab
        if tab.editability.is_read_only:
            return False
        view = tab.view_state.view
        if view.state() == QAbstractItemView.State.EditingState:
            return False
        if current is None or not current.isValid():
            return False
        type_index = current.siblingAtColumn(1)
        model = view.model()
        if model is None or not type_index.isValid():
            return False
        if not (model.flags(type_index) & Qt.ItemFlag.ItemIsEditable):
            return False
        return True

    def rows_for_current_selection(self) -> list:
        current, row = self._current_row()
        if not self._can_open(current):
            return []
        tab = self._context.tab
        if tab.model.get_item(row).parent_item is None:
            return []
        rows = [selected for selected in selected_source_rows(tab.view_state.view) if selected.isValid()]
        if not any(selected == row for selected in rows):
            rows = [row]
        return rows

    def open_for_current_row(self) -> bool:
        rows = self.rows_for_current_selection()
        if not rows:
            return False
        options = self.options_for_rows(rows)
        if not options:
            return False
        current, _row = self._current_row()
        if current is None:
            return False
        view = self._context.tab.view_state.view
        menu = QMenu(view)
        self.populate_menu(menu, rows, options)
        self._active_menu = menu

        def _released() -> None:
            self._active_menu = None

        menu.aboutToHide.connect(_released)
        rect = view.visualRect(current)
        menu.popup(view.viewport().mapToGlobal(rect.center()))
        return True

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------
    def apply(self, target: SubtypeTarget, rows: Sequence) -> bool:
        tab = self._context.tab
        if tab.editability.is_read_only:
            return False
        valid_rows = [row for row in rows if row.isValid()]
        if not valid_rows:
            return False
        if any(tab.model.get_item(row).parent_item is None for row in valid_rows):
            return False
        if target.operation is TargetOperation.NULL:
            return self._apply_null(valid_rows)
        if target.operation is TargetOperation.CLEAR:
            return self._apply_clear(valid_rows)
        return self._apply_value(target, valid_rows)

    def _apply_null(self, rows: Sequence) -> bool:
        tab = self._context.tab
        if len(rows) == 1:
            item = tab.model.get_item(rows[0])
            if item.json_type in (JsonType.ARRAY, JsonType.OBJECT) and item.child_count() > 0:
                if not self._confirm(
                    "Null row",
                    f"Set this row to null?\n\n{item.child_count()} child item(s) will be removed.",
                ):
                    return False
        prepared = []
        for row in rows:
            item = tab.model.get_item(row)
            if item.json_type is JsonType.NULL:
                continue
            prepared.append(row)
        if not prepared:
            return False
        multi = len(prepared) > 1
        if multi:
            tab.mutations.begin_macro("Subtype: Null")
        changed = False
        try:
            for row in prepared:
                if tab.mutations.push_change_type_at(
                    tab.mutations.index_path(row), JsonType.NULL, label="subtype null"
                ):
                    changed = True
        finally:
            if multi:
                tab.mutations.end_macro()
        return changed

    def _apply_clear(self, rows: Sequence) -> bool:
        tab = self._context.tab
        non_empty = [row for row in rows if tab.model.get_item(row).child_count() > 0]
        if not non_empty:
            return False
        if not self._confirm(
            "Clear containers",
            f"Remove all children from {len(non_empty)} container(s)?",
        ):
            return False
        multi = len(non_empty) > 1
        if multi:
            tab.mutations.begin_macro("Subtype: Clear")
        changed = False
        try:
            for row in non_empty:
                if tab.mutations.push_clear_children_at(tab.mutations.index_path(row), label="subtype clear"):
                    changed = True
        finally:
            if multi:
                tab.mutations.end_macro()
        return changed

    def _apply_value(self, target: SubtypeTarget, rows: Sequence) -> bool:
        tab = self._context.tab
        prepared: list[tuple[object, object]] = []
        for row in rows:
            item = tab.model.get_item(row)
            ok, value = new_value_for(target, item)
            if not ok:
                return False
            if _values_equal(item.value, value):
                continue
            prepared.append((row, value))
        if not prepared:
            return False
        multi = len(prepared) > 1
        if multi:
            tab.mutations.begin_macro(f"Subtype: {target.label}")
        changed = False
        try:
            for row, value in prepared:
                if tab.mutations.push_edit_value_at(
                    tab.mutations.index_path(row), value, label=f"subtype {target.label.lower()}"
                ):
                    changed = True
        finally:
            if multi:
                tab.mutations.end_macro()
        if changed:
            tab.show_status(f"Subtype: {target.label}", 2000)
        return changed

    def _confirm(self, title: str, text: str) -> bool:
        answer = QMessageBox.warning(
            self._context.tab.view_state.view,
            title,
            text,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes


__all__ = ["SubtypeController"]

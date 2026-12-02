"""Bounded bottom strip showing the current node's parent level."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QToolButton, QWidget

from tree.types import JsonType

MAX_VISIBLE_ITEMS = 50
_MAX_LABEL_CHARS = 22
_HALF_WINDOW = MAX_VISIBLE_ITEMS // 2


class ParentLevelBar(QWidget):
    """Shows the parent row and its siblings, without enumerating huge levels."""

    siblingActivated = Signal(object)

    def __init__(self, tab, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tab = tab
        self._labels: list[str] = []
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(4, 1, 4, 1)
        self._layout.setSpacing(2)
        self._layout.addStretch(1)
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(0)
        self._refresh_timer.timeout.connect(self._refresh_now)
        self.setVisible(False)

    def refresh_from_current(self) -> None:
        """Coalesce rapid selection changes into one rebuild."""
        self._refresh_timer.start()

    def _refresh_now(self) -> None:
        self._labels = []
        if not self._rebuild():
            self.setVisible(False)
            return
        self.setVisible(True)

    def _clear_layout(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild(self) -> bool:
        self._clear_layout()
        tab = self._tab
        model = tab.model
        view = tab.view
        if model is None or view is None:
            return False
        current = view.currentIndex()
        if not current.isValid():
            return False
        source = tab.view_controller.proxy_to_source(current)
        if not source.isValid():
            return False
        row0 = source.siblingAtColumn(0)
        if not row0.isValid():
            return False

        current_item = model.get_item(row0)
        root_item = model.root_item
        if current_item is root_item:
            return False

        parent_item = current_item.parent_item
        if parent_item is None or parent_item is root_item:
            return False
        grandparent_item = parent_item.parent_item
        if grandparent_item is None:
            return False

        siblings = grandparent_item.child_items
        total = len(siblings)
        if total < 2:
            return False

        parent_row = parent_item.row()
        start = max(0, min(parent_row - _HALF_WINDOW, total - MAX_VISIBLE_ITEMS))
        end = min(total, start + MAX_VISIBLE_ITEMS)

        parent_path = tab.view_controller.index_path(row0)[:-2]
        if start > 0:
            omitted = QLabel(f"… ({start})", self)
            omitted.setEnabled(False)
            self._labels.append(omitted.text())
            self._layout.addWidget(omitted)

        for row in range(start, end):
            item = siblings[row]
            path = parent_path + (row,)
            label = self._item_label(item, grandparent_item, row)
            self._labels.append(label)
            button = self._make_button(label, path, current=row == parent_row)
            self._layout.addWidget(button)

        if end < total:
            omitted_after = QLabel(f"… ({total - end})", self)
            omitted_after.setEnabled(False)
            self._labels.append(omitted_after.text())
            self._layout.addWidget(omitted_after)

        self._layout.addStretch(1)
        return True

    @staticmethod
    def _item_label(item, parent_item, row: int) -> str:
        if parent_item.json_type is JsonType.ARRAY or item.name is None:
            return f"[{row}]"
        return str(item.name)

    def _make_button(self, label: str, path: tuple[int, ...], *, current: bool) -> QToolButton:
        button = QToolButton(self)
        button.setText(_elide(label, _MAX_LABEL_CHARS))
        button.setToolTip(f"Row {path[-1]}" if path else label)
        button.setAutoRaise(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setProperty("parentLevelCurrent", current)
        if current:
            font = QFont(button.font())
            font.setBold(True)
            button.setFont(font)
        else:
            button.clicked.connect(lambda _checked=False, p=path: self.siblingActivated.emit(p))
        return button

    # ------------------------------------------------------------------
    # Read-only inspection helpers (tests and debugging)
    # ------------------------------------------------------------------
    def button_labels(self) -> list[str]:
        return list(self._labels)

    def visible_item_count(self) -> int:
        return sum(1 for label in self._labels if not label.startswith("…"))


def _elide(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


__all__ = ["MAX_VISIBLE_ITEMS", "ParentLevelBar"]

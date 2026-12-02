"""Root-to-current breadcrumb bar for a document tab."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMenu, QToolButton, QWidget

from tree.types import JsonType

_MAX_LABEL_CHARS = 28
_LEADING_SEGMENTS = 2
_TRAILING_SEGMENTS = 5


@dataclass(slots=True)
class BreadcrumbSegment:
    label: str
    path: tuple[int, ...] | None
    tooltip: str
    current: bool = False
    navigable: bool = True


class BreadcrumbBar(QWidget):
    """Displays the ancestor chain and emits when an ancestor is chosen."""

    pathActivated = Signal(object)
    actionRequested = Signal(str, object)

    def __init__(self, tab, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tab = tab
        self._segments: list[BreadcrumbSegment] = []
        self._hidden_segments: list[BreadcrumbSegment] = []
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(4, 1, 4, 1)
        self._layout.setSpacing(2)
        self._layout.addStretch(1)
        self.setVisible(False)
        self.actionRequested.connect(self.handle_action)

    # ------------------------------------------------------------------
    # Refresh
    # ------------------------------------------------------------------
    def refresh_from_current(self) -> None:
        self._segments = self._build_segments()
        self._rebuild()
        self.setVisible(bool(self._segments))

    def _build_segments(self) -> list[BreadcrumbSegment]:
        tab = self._tab
        model = tab.model
        view = tab.view
        if model is None or view is None:
            return []
        current = view.currentIndex()
        if not current.isValid():
            return []
        source = tab.view_controller.proxy_to_source(current)
        if not source.isValid():
            return []
        row0 = source.siblingAtColumn(0)
        if not row0.isValid():
            return []
        current_item = model.get_item(row0)
        path = tab.view_controller.index_path(row0)

        segments: list[BreadcrumbSegment] = []
        root_item = model.root_item
        root_path: tuple[int, ...] | None = () if model.show_root else None
        segments.append(
            BreadcrumbSegment(
                label="$",
                path=root_path,
                tooltip="$",
                current=current_item is root_item,
                navigable=root_path is not None,
            )
        )

        chain = []
        item = current_item
        while item is not None and item is not root_item:
            chain.append(item)
            item = item.parent_item
        chain.reverse()

        for depth, chain_item in enumerate(chain):
            item_path = path[: depth + 1]
            parent_item = chain_item.parent_item
            parent_type = parent_item.json_type if parent_item is not None else None
            if parent_type is JsonType.ARRAY:
                label = f"[{chain_item.row()}]"
            elif isinstance(chain_item.name, str) and chain_item.name:
                label = chain_item.name
            else:
                label = "<no name>"
            source_index = tab.view_controller.index_from_path(item_path)
            tooltip = tab.view_controller.qualified_name(source_index) if source_index.isValid() else label
            segments.append(
                BreadcrumbSegment(
                    label=label,
                    path=item_path,
                    tooltip=tooltip,
                    current=depth == len(chain) - 1,
                )
            )
        return segments

    def _clear_layout(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild(self) -> None:
        self._clear_layout()
        if not self._segments:
            return

        visible = self._visible_segments()
        for position, entry in enumerate(visible):
            if position:
                self._layout.addWidget(self._separator())
            if entry is None:
                self._layout.addWidget(self._make_overflow_button())
                continue
            self._layout.addWidget(self._make_button(entry))
        self._layout.addStretch(1)

    def _visible_segments(self) -> list[BreadcrumbSegment | None]:
        segments = self._segments
        if len(segments) <= _LEADING_SEGMENTS + _TRAILING_SEGMENTS:
            self._hidden_segments = []
            return list(segments)
        self._hidden_segments = segments[_LEADING_SEGMENTS : len(segments) - _TRAILING_SEGMENTS]
        return [
            *segments[:_LEADING_SEGMENTS],
            None,
            *segments[len(segments) - _TRAILING_SEGMENTS :],
        ]

    def _make_overflow_button(self) -> QToolButton:
        button = QToolButton(self)
        button.setText("…")
        button.setToolTip(f"{len(self._hidden_segments)} hidden path segments")
        button.setAutoRaise(True)
        menu = QMenu(button)
        for segment in self._hidden_segments:
            action = menu.addAction(_elide(segment.label, _MAX_LABEL_CHARS))
            action.setToolTip(segment.tooltip)
            if segment.path is not None:
                path = segment.path
                action.triggered.connect(lambda _checked=False, p=path: self.pathActivated.emit(p))
            else:
                action.setEnabled(False)
        button.setMenu(menu)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        return button

    def _separator(self) -> QLabel:
        label = QLabel("›", self)
        label.setEnabled(False)
        return label

    def _make_button(self, segment: BreadcrumbSegment) -> QToolButton:
        button = QToolButton(self)
        button.setText(_elide(segment.label, _MAX_LABEL_CHARS))
        button.setToolTip(segment.tooltip)
        button.setAutoRaise(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setProperty("breadcrumbCurrent", segment.current)
        if segment.current:
            font = QFont(button.font())
            font.setBold(True)
            button.setFont(font)
        if segment.navigable and not segment.current and segment.path is not None:
            path = segment.path
            button.clicked.connect(lambda _checked=False, p=path: self.pathActivated.emit(p))
        button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        button.customContextMenuRequested.connect(
            lambda position, s=segment, b=button: self._show_segment_menu(s, b.mapToGlobal(position))
        )
        return button

    def _show_segment_menu(self, segment: BreadcrumbSegment, global_position) -> None:
        menu = QMenu(self)
        go_to = QAction("Go To", menu)
        go_to.setEnabled(segment.path is not None)
        go_to.triggered.connect(lambda _checked=False, s=segment: self.actionRequested.emit("goto", s.path))
        menu.addAction(go_to)
        child = QAction("Go to Child", menu)
        child.setEnabled(segment.path is not None)
        child.triggered.connect(lambda _checked=False, s=segment: self.actionRequested.emit("child", s.path))
        menu.addAction(child)
        copy_path = QAction("Copy Path", menu)
        copy_path.setEnabled(segment.path is not None)
        copy_path.triggered.connect(lambda _checked=False, s=segment: self.actionRequested.emit("copy", s.path))
        menu.addAction(copy_path)
        menu.exec(global_position)

    # ------------------------------------------------------------------
    # Read-only inspection helpers (tests and debugging)
    # ------------------------------------------------------------------
    @property
    def segments(self) -> list[BreadcrumbSegment]:
        return list(self._segments)

    def segment_labels(self) -> list[str]:
        return [segment.label for segment in self._segments]

    def current_labels(self) -> list[str]:
        return [segment.label for segment in self._segments if segment.current]

    def handle_action(self, action: str, path: tuple[int, ...] | None) -> None:
        """Apply a context-menu action from this bar."""
        if path is None:
            return
        tab = self._tab
        if action == "goto":
            tab.navigation.go_to_path(path, clear_filter=True)
        elif action == "child":
            tab.navigation.select_path(path)
            tab.navigation.go_to_child()
        elif action == "copy":
            source = tab.view_controller.index_from_path(path)
            qualified = tab.view_controller.qualified_name(source)
            QApplication.clipboard().setText(qualified)
            tab.show_status(f"Copied {qualified}", 2000)


def _elide(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


__all__ = ["BreadcrumbBar", "BreadcrumbSegment"]

"""Root-to-current parent-nodes line for a document tab."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import QHBoxLayout, QLabel, QMenu, QToolButton, QWidget

from tree.codecs.bytes_codec import decode_bytes
from tree.item import JsonTreeItem
from tree.types import TEXT_FAMILY, JsonType, is_binary
from units import counts, format_bytes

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
    depth: int = 0


def size_hint_for_item(item: JsonTreeItem) -> str | None:
    """Return a short size description for *item*, if it has one."""
    if item.json_type in TEXT_FAMILY:
        return f"{counts(len(str(item.value or '')))} chars"
    if item.json_type is JsonType.ARRAY:
        return f"{counts(item.child_count())} items"
    if item.json_type is JsonType.OBJECT:
        return f"{counts(item.child_count())} keys"
    if is_binary(item.json_type):
        try:
            raw = decode_bytes(str(item.value or ""), item.json_type)
        except Exception:
            return None
        return format_bytes(len(raw))
    return None


def type_size_hint(item: JsonTreeItem) -> str:
    """Return ``type, size`` (or just ``type``) for the status hint."""
    size_hint = size_hint_for_item(item)
    if size_hint:
        return f"{item.json_type.value}, {size_hint}"
    return item.json_type.value


class BreadcrumbBar(QWidget):
    """Displays the ancestor chain and emits when an ancestor is chosen."""

    pathActivated = Signal(object)
    actionRequested = Signal(str, object)

    def __init__(self, tab, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tab = tab
        self._segments: list[BreadcrumbSegment] = []
        self._hidden_segments: list[BreadcrumbSegment] = []
        self._gaps: list[list[BreadcrumbSegment]] = []
        self._hint_text = ""
        self._active_depth: int | None = None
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

    def set_active_depth(self, depth: int | None, *, rebuild: bool = True) -> None:
        """Mark *depth* as the keyboard-mode active parent."""
        self._active_depth = depth
        if rebuild and self._segments:
            self._rebuild()

    def _build_segments(self) -> list[BreadcrumbSegment]:
        tab = self._tab
        model = tab.model
        view = tab.view
        self._hint_text = ""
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
                depth=0,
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
                    depth=depth + 1,
                )
            )
        self._hint_text = f"({type_size_hint(current_item)})"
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

        for position, entry in enumerate(self._visible_entries()):
            if position:
                self._layout.addWidget(self._separator())
            if isinstance(entry, list):
                self._layout.addWidget(self._make_overflow_button(entry))
            else:
                self._layout.addWidget(self._make_button(entry))
        if self._hint_text:
            hint = QLabel(self._hint_text, self)
            hint.setProperty("breadcrumbHint", True)
            hint.setEnabled(False)
            self._layout.addWidget(hint)
        self._layout.addStretch(1)

    def _visible_entries(self) -> list[BreadcrumbSegment | list[BreadcrumbSegment]]:
        segments = self._segments
        count = len(segments)
        if count <= _LEADING_SEGMENTS + _TRAILING_SEGMENTS:
            self._hidden_segments = []
            self._gaps = []
            return list(segments)

        visible = set(range(_LEADING_SEGMENTS))
        visible.update(range(count - _TRAILING_SEGMENTS, count))
        if self._active_depth is not None and 0 <= self._active_depth < count:
            visible.add(self._active_depth)

        entries: list[BreadcrumbSegment | list[BreadcrumbSegment]] = []
        hidden: list[BreadcrumbSegment] = []
        gaps: list[list[BreadcrumbSegment]] = []
        previous: int | None = None
        for index in sorted(visible):
            if previous is not None and index > previous + 1:
                gap = segments[previous + 1 : index]
                entries.append(gap)
                hidden.extend(gap)
                gaps.append(gap)
            entries.append(segments[index])
            previous = index
        self._hidden_segments = hidden
        self._gaps = gaps
        return entries

    def _make_overflow_button(self, hidden: list[BreadcrumbSegment]) -> QToolButton:
        button = QToolButton(self)
        button.setText("…")
        button.setToolTip(f"{len(hidden)} hidden path segments")
        button.setAutoRaise(True)
        menu = QMenu(button)
        for segment in hidden:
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
        active = self._active_depth is not None and segment.depth == self._active_depth
        button.setProperty("breadcrumbActive", active)
        if segment.current or active:
            font = QFont(button.font())
            font.setBold(True)
            font.setUnderline(active and not segment.current)
            button.setFont(font)
        if segment.navigable and not segment.current and segment.path is not None:
            path = segment.path
            button.clicked.connect(lambda _checked=False, p=path: self.pathActivated.emit(p))
        button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        button.customContextMenuRequested.connect(
            lambda position, s=segment, b=button: self._show_segment_menu(s, b.mapToGlobal(position))
        )
        return button

    def build_segment_menu(self, segment: BreadcrumbSegment) -> QMenu:
        """Build the segment menu without executing it (used by tests)."""
        menu = QMenu(self)
        path = segment.path

        go_to = QAction("Go To This Node", menu)
        go_to.setEnabled(path is not None)
        go_to.triggered.connect(lambda _checked=False, p=path: self.actionRequested.emit("goto", p))
        menu.addAction(go_to)
        menu.addSeparator()

        navigation = self._tab.navigation
        prev_label = navigation.sibling_label(path, -1) if path is not None else None
        prev = QAction(f"Go To Prev ({prev_label})" if prev_label else "Go To Prev", menu)
        prev.setEnabled(prev_label is not None)
        prev.triggered.connect(lambda _checked=False, p=path: self.actionRequested.emit("prev", p))
        menu.addAction(prev)

        next_label = navigation.sibling_label(path, 1) if path is not None else None
        next_action = QAction(f"Go To Next ({next_label})" if next_label else "Go To Next", menu)
        next_action.setEnabled(next_label is not None)
        next_action.triggered.connect(lambda _checked=False, p=path: self.actionRequested.emit("next", p))
        menu.addAction(next_action)

        sibling = QAction("Go To Sibling", menu)
        sibling.setEnabled(path is not None and len(path) > 0)
        sibling.triggered.connect(lambda _checked=False, p=path: self.actionRequested.emit("sibling", p))
        menu.addAction(sibling)
        menu.addSeparator()

        child = QAction("Go To Child", menu)
        child.setEnabled(path is not None and navigation.segment_has_children(path))
        child.triggered.connect(lambda _checked=False, p=path: self.actionRequested.emit("child", p))
        menu.addAction(child)
        return menu

    def _show_segment_menu(self, segment: BreadcrumbSegment, global_position) -> None:
        menu = self.build_segment_menu(segment)
        menu.exec(global_position)

    # ------------------------------------------------------------------
    # Read-only inspection helpers (tests and debugging)
    # ------------------------------------------------------------------
    @property
    def segments(self) -> list[BreadcrumbSegment]:
        return list(self._segments)

    @property
    def gaps(self) -> list[list[BreadcrumbSegment]]:
        return [list(gap) for gap in self._gaps]

    def segment_labels(self) -> list[str]:
        return [segment.label for segment in self._segments]

    def current_labels(self) -> list[str]:
        return [segment.label for segment in self._segments if segment.current]

    def hint_text(self) -> str:
        return self._hint_text

    def active_labels(self) -> list[str]:
        if self._active_depth is None:
            return []
        return [segment.label for segment in self._segments if segment.depth == self._active_depth]

    def handle_action(self, action: str, path: tuple[int, ...] | None) -> None:
        """Apply a context-menu action from this bar."""
        if path is None:
            return
        navigation = self._tab.navigation
        if action == "goto":
            navigation.activate_breadcrumb_path(path)
        elif action == "prev":
            navigation.go_to_segment_sibling(path, -1)
        elif action == "next":
            navigation.go_to_segment_sibling(path, 1)
        elif action == "sibling":
            navigation.go_to_segment_sibling_picker(path)
        elif action == "child":
            navigation.go_to_segment_child(path)


def _elide(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


__all__ = ["BreadcrumbBar", "BreadcrumbSegment", "size_hint_for_item", "type_size_hint"]

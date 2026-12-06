"""Root-to-current navbar line for a document tab."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QMenu, QToolButton, QWidget

from state.display_preferences import MIN_MAX_NAVBAR_ITEMS, get_array_index_base, get_max_navbar_items
from tree.codecs.bytes_codec import decode_detected
from tree.item import JsonTreeItem
from tree.selector import selector_for_item
from tree.types import TEXT_FAMILY, JsonType, is_binary
from units import counts, format_bytes

_MAX_LABEL_CHARS = 28
_LEADING_ITEMS = 2


@dataclass(slots=True)
class NavBarItem:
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
            raw = decode_detected(str(item.value or ""))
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


class NavBar(QWidget):
    """Displays the ancestor chain and emits when an ancestor is chosen."""

    pathActivated = Signal(object)
    actionRequested = Signal(str, object)

    def __init__(self, tab, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tab = tab
        self._items: list[NavBarItem] = []
        self._hidden_items: list[NavBarItem] = []
        self._gaps: list[list[NavBarItem]] = []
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
        self._items = self._build_items()
        self._rebuild()
        self.setVisible(bool(self._items))

    def set_active_depth(self, depth: int | None, *, rebuild: bool = True) -> None:
        """Mark *depth* as the keyboard-mode active parent."""
        self._active_depth = depth
        if rebuild and self._items:
            self._rebuild()

    def _build_items(self) -> list[NavBarItem]:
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

        items: list[NavBarItem] = []
        root_item = model.root_item
        root_path: tuple[int, ...] | None = () if model.show_root else None
        items.append(
            NavBarItem(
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
                label = f"[{chain_item.row() + get_array_index_base()}]"
            elif isinstance(chain_item.name, str) and chain_item.name:
                label = chain_item.name
            else:
                label = "<no name>"
            source_index = tab.view_controller.index_from_path(item_path)
            tooltip = tab.view_controller.qualified_name(source_index) if source_index.isValid() else label
            items.append(
                NavBarItem(
                    label=label,
                    path=item_path,
                    tooltip=tooltip,
                    current=depth == len(chain) - 1,
                    depth=depth + 1,
                )
            )
        self._hint_text = f"({type_size_hint(current_item)})"
        return items

    def _clear_layout(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild(self) -> None:
        self._clear_layout()
        if not self._items:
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
            hint.setProperty("navbarHint", True)
            hint.setEnabled(False)
            self._layout.addWidget(hint)
        self._layout.addStretch(1)

    def _visible_entries(self) -> list[NavBarItem | list[NavBarItem]]:
        items = self._items
        count = len(items)
        limit = max(MIN_MAX_NAVBAR_ITEMS, get_max_navbar_items())
        if count <= limit:
            self._hidden_items = []
            self._gaps = []
            return list(items)

        trailing = limit - _LEADING_ITEMS
        visible = set(range(_LEADING_ITEMS))
        visible.update(range(count - trailing, count))
        if self._active_depth is not None and 0 <= self._active_depth < count:
            visible.add(self._active_depth)

        entries: list[NavBarItem | list[NavBarItem]] = []
        hidden: list[NavBarItem] = []
        gaps: list[list[NavBarItem]] = []
        previous: int | None = None
        for index in sorted(visible):
            if previous is not None and index > previous + 1:
                gap = items[previous + 1 : index]
                entries.append(gap)
                hidden.extend(gap)
                gaps.append(gap)
            entries.append(items[index])
            previous = index
        self._hidden_items = hidden
        self._gaps = gaps
        return entries

    def _make_overflow_button(self, hidden: list[NavBarItem]) -> QToolButton:
        button = QToolButton(self)
        button.setText("…")
        button.setToolTip(f"{len(hidden)} hidden path items")
        button.setAutoRaise(True)
        menu = QMenu(button)
        for item in hidden:
            item_menu = self.build_item_menu(item)
            item_menu.setTitle(_elide(item.label, _MAX_LABEL_CHARS))
            item_menu.setToolTip(item.tooltip)
            menu.addMenu(item_menu)
        button.setMenu(menu)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        return button

    def _separator(self) -> QLabel:
        label = QLabel("›", self)
        label.setEnabled(False)
        return label

    def _make_button(self, item: NavBarItem) -> QToolButton:
        button = QToolButton(self)
        button.setText(_elide(item.label, _MAX_LABEL_CHARS))
        button.setToolTip(item.tooltip)
        button.setAutoRaise(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setProperty("navbarCurrent", item.current)
        active = self._active_depth is not None and item.depth == self._active_depth
        button.setProperty("navbarActive", active)
        if item.current or active:
            font = QFont(button.font())
            font.setBold(True)
            font.setUnderline(active and not item.current)
            button.setFont(font)
        if item.navigable and not item.current and item.path is not None:
            path = item.path
            button.clicked.connect(lambda _checked=False, p=path: self.pathActivated.emit(p))
        button.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        button.customContextMenuRequested.connect(
            lambda position, s=item, b=button: self._show_item_menu(s, b.mapToGlobal(position))
        )
        return button

    def build_item_menu(self, item: NavBarItem) -> QMenu:
        """Build the item menu without executing it (used by tests)."""
        menu = QMenu(self)
        path = item.path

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
        menu.addSeparator()

        copy_selector = QAction("Copy Selector", menu)
        copy_selector.setEnabled(path is not None)
        copy_selector.triggered.connect(lambda _checked=False, p=path: self.actionRequested.emit("copy_selector", p))
        menu.addAction(copy_selector)
        return menu

    def _show_item_menu(self, item: NavBarItem, global_position) -> None:
        menu = self.build_item_menu(item)
        menu.exec(global_position)

    # ------------------------------------------------------------------
    # Read-only inspection helpers (tests and debugging)
    # ------------------------------------------------------------------
    @property
    def items(self) -> list[NavBarItem]:
        return list(self._items)

    @property
    def gaps(self) -> list[list[NavBarItem]]:
        return [list(gap) for gap in self._gaps]

    def item_labels(self) -> list[str]:
        return [item.label for item in self._items]

    def current_labels(self) -> list[str]:
        return [item.label for item in self._items if item.current]

    def hint_text(self) -> str:
        return self._hint_text

    def active_labels(self) -> list[str]:
        if self._active_depth is None:
            return []
        return [item.label for item in self._items if item.depth == self._active_depth]

    def handle_action(self, action: str, path: tuple[int, ...] | None) -> None:
        """Apply a context-menu action from this bar."""
        if path is None:
            return
        navigation = self._tab.navigation
        if action == "goto":
            navigation.activate_navbar_item(path)
        elif action == "prev":
            navigation.go_to_segment_sibling(path, -1)
        elif action == "next":
            navigation.go_to_segment_sibling(path, 1)
        elif action == "sibling":
            navigation.go_to_segment_sibling_picker(path)
        elif action == "child":
            navigation.go_to_segment_child(path)
        elif action == "copy_selector":
            index = self._tab.view_controller.index_from_path(path)
            if index.isValid():
                QApplication.clipboard().setText(selector_for_item(self._tab.model.get_item(index)))


def _elide(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


__all__ = ["NavBar", "NavBarItem", "size_hint_for_item", "type_size_hint"]

from __future__ import annotations

from collections.abc import Callable
from enum import IntEnum

from PySide6.QtCore import QEvent, QItemSelectionModel, QModelIndex, QObject, QPersistentModelIndex, Qt, QTimer
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QAbstractItemView

from documents.controllers.navigation_history import NavigationHistory
from documents.controllers.navigation_paths import (
    ComparisonPath,
    IndexStep,
    PathStep,
    apply_steps,
    first_step_child_row,
    item_at,
    relative_steps,
    step_for_child,
)
from documents.widgets.child_picker import prompt_child_index, prompt_child_name
from documents.widgets.selector_goto import prompt_selector
from state.display_preferences import get_array_index_base
from tree.selector import SelectorError, resolve_selector, selector_for_item
from tree.types import JsonType


class NavigationKey(IntEnum):
    LEFT = int(Qt.Key.Key_Left)
    RIGHT = int(Qt.Key.Key_Right)
    UP = int(Qt.Key.Key_Up)
    DOWN = int(Qt.Key.Key_Down)

    @classmethod
    def from_qt_key(cls, key: int | Qt.Key) -> "NavigationKey | None":
        try:
            return cls(int(key))
        except ValueError:
            return None


def _parent_path(path: tuple[int, ...]) -> tuple[int, ...] | None:
    """Return the path of *path*'s parent, or ``None`` for the root path."""
    return path[:-1] if path else None


class JsonTabNavigationController:
    """Keyboard and visual navigation helper for a tab tree view."""

    RUN_IDLE_MS = 400

    def __init__(self, tab, edit_name_or_value_from_enter: Callable[[], None]) -> None:
        self._tab = tab
        self._edit_name_or_value_from_enter = edit_name_or_value_from_enter
        self.history = NavigationHistory(tab)
        self._run_timer = QTimer(tab)
        self._run_timer.setSingleShot(True)
        self._run_timer.setInterval(self.RUN_IDLE_MS)
        self._run_timer.timeout.connect(self.finish_run)
        self._run_direction: str | None = None
        self._run_parent_path: tuple[int, ...] | None = None
        self._run_last_path: tuple[int, ...] | None = None
        self._comparison: ComparisonPath | None = None
        self._parent_mode_depth: int | None = None
        self._preserve_state = False
        self._attached = False

    # ------------------------------------------------------------------
    # Wiring
    # ------------------------------------------------------------------
    def attach(self) -> None:
        """Connect to the view/model after bootstrap has built them."""
        if self._attached:
            return
        self._attached = True
        view = self._tab.view
        if view is not None:
            selection_model = view.selectionModel()
            if selection_model is not None:
                selection_model.currentChanged.connect(self.on_current_changed)
            view.clicked.connect(self.on_view_clicked)
        model = self._tab.model
        if model is not None:
            model.modelReset.connect(self._on_model_reset)
        self._seed_history_from_current()
        self.on_current_changed(None, None)

    def on_current_changed(self, current: QModelIndex | None, previous: QModelIndex | None) -> None:
        _ = current, previous
        if not self._preserve_state:
            self.exit_parent_mode(refresh=False)
            self._comparison = None
        view_state = self._tab.view_state
        if view_state is None:
            return
        navbar = view_state.navbar
        if navbar is not None:
            navbar.set_active_depth(self._parent_mode_depth, rebuild=False)
            navbar.refresh_from_current()

    def on_view_clicked(self, _index: QModelIndex) -> None:
        self.finish_run()
        self.exit_parent_mode()
        self._comparison = None
        self.record_current_path()

    def _on_model_reset(self) -> None:
        self.history.clear()
        self._reset_run()
        QTimer.singleShot(0, self._seed_history_from_current)

    def _seed_history_from_current(self) -> None:
        row0 = self.current_source_row()
        if row0.isValid() and not self.history.entries:
            self.history.record(row0)

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------
    @property
    def filter_active(self) -> bool:
        search_edit = self._tab.search_edit
        return bool(search_edit is not None and search_edit.text().strip())

    def has_current(self) -> bool:
        view = self._tab.view
        if view is None:
            return False
        current = view.currentIndex()
        return current.isValid()

    def current_source_row(self) -> QModelIndex:
        view = self._tab.view
        if view is None:
            return QModelIndex()
        current = view.currentIndex()
        if not current.isValid():
            return QModelIndex()
        source = self._tab.view_controller.proxy_to_source(current)
        if not source.isValid():
            return QModelIndex()
        return source.siblingAtColumn(0)

    def current_path(self) -> tuple[int, ...] | None:
        row0 = self.current_source_row()
        if not row0.isValid():
            return None
        return self._tab.view_controller.index_path(row0)

    def _status(self, message: str, timeout_ms: int = 2000) -> None:
        try:
            self._tab.show_status(message, timeout_ms)
        except Exception:  # noqa: BLE001 - status is advisory only
            pass

    def _structural_allowed(self) -> bool:
        if self.filter_active:
            self._status("Clear filter to navigate")
            return False
        return True

    def _clear_filter(self) -> None:
        search_edit = self._tab.search_edit
        if search_edit is not None and search_edit.text():
            search_edit.clear()
        self._tab.view_controller.apply_filter()

    def record_current_path(self) -> bool:
        row0 = self.current_source_row()
        if not row0.isValid():
            return False
        return self.history.record(row0)

    # ------------------------------------------------------------------
    # Selection
    # ------------------------------------------------------------------
    def _expand_ancestors(self, view_index: QModelIndex) -> None:
        view = self._tab.view
        if view is None:
            return
        parent = view_index.parent()
        while parent.isValid():
            view.expand(parent)
            parent = parent.parent()

    def _set_current_view_index(self, view_index: QModelIndex, column: int) -> None:
        view = self._tab.view
        if view is None or not view_index.isValid():
            return
        target = view_index
        if column >= 0:
            candidate = view_index.siblingAtColumn(column)
            if candidate.isValid():
                target = candidate
        selection_model = view.selectionModel()
        if selection_model is not None:
            selection_model.setCurrentIndex(
                target,
                QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows,
            )
        else:
            view.setCurrentIndex(target)
        view.scrollTo(target)

    def select_path(
        self,
        path: tuple[int, ...] | None,
        *,
        expand: bool = True,
        record: bool = True,
        column: int | None = None,
    ) -> bool:
        """Reveal and select *path*, preserving the current column by default."""
        if path is None:
            return False
        view = self._tab.view
        if view is None:
            return False
        source = self._tab.view_controller.index_from_path(tuple(path))
        if not source.isValid():
            return False
        view_index = self._tab.view_controller.source_to_view(source)
        if not view_index.isValid():
            return False

        if record:
            self.finish_run()
        origin = self.current_source_row()
        if expand:
            self._expand_ancestors(view_index)
        current_column = column if column is not None else view.currentIndex().column()
        self._set_current_view_index(view_index, max(0, int(current_column)))
        if record:
            self._record_selection(origin, source)
        return True

    def _record_selection(self, origin: QModelIndex, target: QModelIndex) -> None:
        current_entry = self.history.current_entry()
        origin_path = self._tab.view_controller.index_path(origin) if origin.isValid() else None
        if origin.isValid() and (current_entry is None or current_entry.path != origin_path):
            self.history.record(origin)
        self.history.record(target)

    def go_to_path(self, path: tuple[int, ...], *, clear_filter: bool = False) -> bool:
        self.finish_run()
        if clear_filter:
            self._clear_filter()
        return self.select_path(path)

    def _select_preserving_state(self, path: tuple[int, ...]) -> bool:
        """Select *path* without clearing the comparison path or parent mode."""
        self._preserve_state = True
        try:
            return self.select_path(path)
        finally:
            self._preserve_state = False

    def _comparison_steps_for(self, anchor_depth: int) -> tuple[PathStep, ...]:
        """Return remembered steps for *anchor_depth*, re-basing when needed."""
        current = self.current_path()
        if current is None:
            return ()
        anchor_depth = max(0, min(int(anchor_depth), len(current)))
        comparison = self._comparison
        if comparison is not None and comparison.anchor_depth == anchor_depth:
            return comparison.steps
        steps = relative_steps(self._tab, current[:anchor_depth], current)
        self._comparison = ComparisonPath(anchor_depth, steps)
        return steps

    def _refresh_active_segment(self) -> None:
        view_state = self._tab.view_state
        if view_state is None:
            return
        navbar = view_state.navbar
        if navbar is not None:
            navbar.set_active_depth(self._parent_mode_depth)

    def _reset_navigation_context(self) -> None:
        """Leave parent mode and forget any remembered comparison path."""
        had_mode = self._parent_mode_depth is not None
        self._parent_mode_depth = None
        self._comparison = None
        if had_mode:
            self._refresh_active_segment()

    def exit_parent_mode(self, *, refresh: bool = True) -> None:
        if self._parent_mode_depth is None:
            return
        self._parent_mode_depth = None
        self._comparison = None
        if refresh:
            self._refresh_active_segment()

    @property
    def parent_mode_active(self) -> bool:
        return self._parent_mode_depth is not None

    @property
    def active_parent_depth(self) -> int | None:
        return self._parent_mode_depth

    def enter_parent_mode(self, *, toward_root: bool) -> bool:
        """Enter or move the keyboard parent mode."""
        if not self._structural_allowed():
            return False
        path = self.current_path()
        if path is None:
            return False
        if self._parent_mode_depth is None:
            depth = len(path) - 1 if toward_root else len(path)
        else:
            depth = self._parent_mode_depth + (-1 if toward_root else 1)
        self._set_parent_mode_depth(depth)
        return True

    def _set_parent_mode_depth(self, depth: int) -> None:
        path = self.current_path()
        if path is None:
            self._reset_navigation_context()
            return
        depth = max(0, min(int(depth), len(path)))
        self._parent_mode_depth = depth
        self._comparison = ComparisonPath(
            depth,
            relative_steps(self._tab, path[:depth], path),
        )
        self._refresh_active_segment()

    def navigate_active_parent_sibling(self, *, delta: int) -> bool:
        """Move the active parent to its previous or next sibling."""
        depth = self._parent_mode_depth
        path = self.current_path()
        if depth is None or path is None:
            return False
        depth = min(depth, len(path))
        anchor = path[:depth]
        target = self.sibling_path(anchor, delta)
        if target is None:
            return False
        steps = self._comparison_steps_for(depth)
        applied = apply_steps(self._tab, target, steps)
        self._comparison = ComparisonPath(depth, steps)
        return self._select_preserving_state(applied)

    # ------------------------------------------------------------------
    # Parent-nodes segment actions
    # ------------------------------------------------------------------
    def sibling_path(self, path: tuple[int, ...], delta: int) -> tuple[int, ...] | None:
        """Return the immediate sibling of *path*, without bubbling."""
        path = tuple(path)
        if not path:
            return None
        row0 = self._row0(self._tab.view_controller.index_from_path(path))
        if not row0.isValid():
            return None
        parent = row0.parent()
        target_row = row0.row() + int(delta)
        if target_row < 0 or target_row >= self._tab.model.rowCount(parent):
            return None
        return path[:-1] + (target_row,)

    def sibling_label(self, path: tuple[int, ...], delta: int) -> str | None:
        target = self.sibling_path(path, delta)
        if target is None:
            return None
        return self._label_for_path(target)

    def _label_for_path(self, path: tuple[int, ...]) -> str | None:
        item = item_at(self._tab, path)
        if item is None:
            return None
        parent = item.parent_item
        if parent is not None and parent.json_type is JsonType.ARRAY:
            return f"[{item.row() + get_array_index_base()}]"
        return str(item.name)

    def segment_parent_path(self, path: tuple[int, ...]) -> tuple[int, ...] | None:
        path = tuple(path)
        return path[:-1] if path else None

    def segment_has_children(self, path: tuple[int, ...]) -> bool:
        item = item_at(self._tab, path)
        if item is None or item.json_type not in (JsonType.OBJECT, JsonType.ARRAY):
            return False
        return item.child_count() > 0

    def activate_navbar_item(self, path: tuple[int, ...]) -> bool:
        """Go To This Node: select the segment and drop the child suffix."""
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        return self.select_path(path)

    def go_to_segment_sibling(self, path: tuple[int, ...], delta: int) -> bool:
        """Switch the segment to its previous/next sibling, preserving the path."""
        if not self._structural_allowed():
            return False
        path = tuple(path)
        target = self.sibling_path(path, delta)
        if target is None:
            return False
        depth = len(path)
        steps = self._comparison_steps_for(depth)
        applied = apply_steps(self._tab, target, steps)
        self._comparison = ComparisonPath(depth, steps)
        return self._select_preserving_state(applied)

    def go_to_segment_sibling_picker(self, path: tuple[int, ...]) -> bool:
        """Pick a sibling of *path* from its parent, then preserve the path."""
        if not self._structural_allowed():
            return False
        path = tuple(path)
        if not path:
            return False
        parent_path = path[:-1]
        parent_item = item_at(self._tab, parent_path)
        if parent_item is None or parent_item.json_type not in (JsonType.OBJECT, JsonType.ARRAY):
            return False
        chosen = self._prompt_child_row(parent_item, initial_row=path[-1])
        if chosen is None:
            return False
        depth = len(path)
        steps = self._comparison_steps_for(depth)
        target = parent_path + (chosen,)
        applied = apply_steps(self._tab, target, steps)
        self._comparison = ComparisonPath(depth, steps)
        return self._select_preserving_state(applied)

    def go_to_segment_child(self, path: tuple[int, ...]) -> bool:
        """Pick a child of *path*, replacing the first remembered step."""
        if not self._structural_allowed():
            return False
        path = tuple(path)
        item = item_at(self._tab, path)
        if item is None or item.json_type not in (JsonType.OBJECT, JsonType.ARRAY):
            self._status("No children to go to")
            return False
        if item.child_count() <= 0:
            self._status("No children to go to")
            return False

        depth = len(path)
        comparison = self._comparison
        steps: tuple[PathStep, ...] = ()
        if comparison is not None and comparison.anchor_depth == depth:
            steps = comparison.steps
        initial_step = steps[0] if steps else None
        chosen = self._prompt_child_row(
            item,
            initial_row=first_step_child_row(item, initial_step),
        )
        if chosen is None:
            return False
        child = item.child(chosen)
        if child is None:
            return False
        chosen_step = step_for_child(child)
        remaining = tuple(steps[1:]) if steps else ()
        applied = apply_steps(self._tab, path + (chosen,), remaining)
        self._comparison = ComparisonPath(depth, (chosen_step, *remaining))
        return self._select_preserving_state(applied)

    def _prompt_child_row(self, item, *, initial_row: int | None = None) -> int | None:
        parent = self._tab.view
        if item.json_type is JsonType.OBJECT:
            names = [str(child.name) for child in item.child_items]
            initial = None
            if initial_row is not None and 0 <= initial_row < len(names):
                initial = names[initial_row]
            selected = prompt_child_name(parent, names, initial_selection=initial)
            if selected is None:
                return None
            return next((row for row, name in enumerate(names) if name == selected), None)
        if item.json_type is JsonType.ARRAY:
            count = item.child_count()
            initial = initial_row if initial_row is not None and 0 <= initial_row < count else None
            return prompt_child_index(
                parent,
                count,
                label_for_index=lambda index: self._child_preview(item, index),
                initial_index=initial,
                index_base=get_array_index_base(),
            )
        return None

    # ------------------------------------------------------------------
    # Sibling / parent navigation
    # ------------------------------------------------------------------
    def go_next_sibling(self) -> bool:
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        row0 = self.current_source_row()
        if not row0.isValid():
            return False
        path = self._tab.view_controller.index_path(row0)
        target = self._next_sibling_path(row0, path)
        if target is None:
            return False
        return self.select_path(target)

    def go_previous_sibling(self) -> bool:
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        row0 = self.current_source_row()
        if not row0.isValid():
            return False
        path = self._tab.view_controller.index_path(row0)
        target = self._previous_sibling_path(row0, path)
        if target is None:
            return False
        return self.select_path(target)

    def _next_sibling_path(self, row0: QModelIndex, path: tuple[int, ...]) -> tuple[int, ...] | None:
        model = self._tab.model
        parent = row0.parent()
        if row0.row() + 1 < model.rowCount(parent):
            return path[:-1] + (row0.row() + 1,)

        parent_row0 = self._row0(parent)
        if not parent_row0.isValid() or model.get_item(parent_row0) is model.root_item:
            return None
        grandparent = parent_row0.parent()
        if parent_row0.row() + 1 < model.rowCount(grandparent):
            return path[:-2] + (parent_row0.row() + 1,)
        return None

    def _previous_sibling_path(self, row0: QModelIndex, path: tuple[int, ...]) -> tuple[int, ...] | None:
        if row0.row() > 0:
            return path[:-1] + (row0.row() - 1,)

        parent = row0.parent()
        parent_row0 = self._row0(parent)
        if not parent_row0.isValid():
            return None
        model = self._tab.model
        if model.get_item(parent_row0) is model.root_item:
            return path[:-1] if model.show_root else None
        return path[:-1]

    def go_to_parent(self) -> bool:
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        path = self.current_path()
        if path is None or not path:
            return False
        return self.select_path(path[:-1])

    def go_to_sibling(self) -> bool:
        """Pick a sibling of the current node from its parent."""
        path = self.current_path()
        if path is None or not path:
            return False
        return self.go_to_segment_sibling_picker(path)

    def go_first_sibling(self) -> bool:
        return self._go_parent_boundary(last=False)

    def go_last_sibling(self) -> bool:
        return self._go_parent_boundary(last=True)

    def _go_parent_boundary(self, *, last: bool) -> bool:
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        path = self.current_path()
        if path is None or not path:
            return False
        model = self._tab.model
        if len(path) == 1 and not model.show_root:
            parent_path: tuple[int, ...] = ()
            count = model.rowCount(QModelIndex())
        else:
            parent_path = path[:-1]
            parent_index = self._tab.view_controller.index_from_path(parent_path)
            if not parent_index.isValid():
                return False
            count = model.rowCount(parent_index)
        if count <= 0:
            return False
        child_row = count - 1 if last else 0
        return self.select_path(parent_path + (child_row,))

    def _row0(self, index: QModelIndex) -> QModelIndex:
        if not index.isValid():
            return QModelIndex()
        return index.siblingAtColumn(0)

    # ------------------------------------------------------------------
    # Visible-row movement and history runs
    # ------------------------------------------------------------------
    def _move_visible(self, *, up: bool, steps: int) -> bool:
        view = self._tab.view
        if view is None:
            return False
        current = view.currentIndex()
        if not current.isValid():
            return False
        column = current.column()
        target = current
        for _ in range(max(1, steps)):
            candidate = view.indexAbove(target) if up else view.indexBelow(target)
            if not candidate.isValid():
                break
            target = candidate
        if target == current:
            return False
        self._set_current_view_index(target, column)
        return True

    def _begin_run(self, direction: str, origin: QModelIndex, origin_path: tuple[int, ...]) -> None:
        if self._run_direction == direction:
            return
        self.finish_run()
        self._run_direction = direction
        self._run_parent_path = _parent_path(origin_path)
        self._run_last_path = origin_path
        if origin.isValid():
            self.history.record(origin)

    def _after_run_move(self, new_path: tuple[int, ...]) -> None:
        parent_path = _parent_path(new_path)
        if self._run_parent_path is not None and parent_path != self._run_parent_path:
            source = self._tab.view_controller.index_from_path(new_path)
            if source.isValid():
                self.history.record(source)
            self._run_parent_path = parent_path
        self._run_last_path = new_path
        self._run_timer.start()

    def finish_run(self) -> None:
        """Finalise an Up/Down run and clear its timer."""
        self._run_timer.stop()
        direction = self._run_direction
        last_path = self._run_last_path
        self._run_direction = None
        self._run_parent_path = None
        self._run_last_path = None
        if direction is None or last_path is None:
            return
        source = self._tab.view_controller.index_from_path(last_path)
        if source.isValid():
            self.history.record(source)

    def _reset_run(self) -> None:
        self._run_timer.stop()
        self._run_direction = None
        self._run_parent_path = None
        self._run_last_path = None

    def jump_ten_rows(self, *, up: bool) -> bool:
        self._reset_navigation_context()
        self.finish_run()
        origin = self.current_source_row()
        moved = self._move_visible(up=up, steps=10)
        target = self.current_source_row()
        if origin.isValid() and target.isValid():
            self._record_selection(origin, target)
        return moved

    def history_back(self) -> bool:
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        self.finish_run()
        while self.history.can_back:
            path = self.history.back()
            if path is None:
                return False
            if self.select_path(path, record=False):
                return True
        return False

    def history_forward(self) -> bool:
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        self.finish_run()
        while self.history.can_forward:
            path = self.history.forward()
            if path is None:
                return False
            if self.select_path(path, record=False):
                return True
        return False

    # ------------------------------------------------------------------
    # Child picker
    # ------------------------------------------------------------------
    def go_to_child(self) -> bool:
        if not self._structural_allowed():
            return False
        self._reset_navigation_context()
        row0 = self.current_source_row()
        if not row0.isValid():
            return False
        model = self._tab.model
        item = model.get_item(row0)
        if item.json_type not in (JsonType.OBJECT, JsonType.ARRAY):
            self._status("No children to go to")
            return False
        child_count = item.child_count()
        if child_count <= 0:
            self._status("No children to go to")
            return False

        path = self._tab.view_controller.index_path(row0)
        child_row = self._prompt_child_row(item)
        if child_row is None:
            return False
        return self.select_path(path + (child_row,))

    @staticmethod
    def _child_preview(item, index: int) -> str:
        display_index = index + get_array_index_base()
        child = item.child(index)
        if child is None:
            return f"[{display_index}]"
        if isinstance(child.name, str) and child.name:
            return f"[{display_index}] {child.name}"
        return f"[{display_index}]"

    # ------------------------------------------------------------------
    # Selector jumps
    # ------------------------------------------------------------------
    def current_selector(self) -> str:
        row0 = self.current_source_row()
        if not row0.isValid():
            return "$"
        item = self._tab.model.get_item(row0)
        if item is None:
            return "$"
        return selector_for_item(item)

    def _validate_selector(self, text: str) -> str | None:
        try:
            resolve_selector(self._tab.model.root_item, text)
        except SelectorError as exc:
            return str(exc)
        return None

    def go_to_selector(self, text: str) -> bool:
        try:
            path = resolve_selector(self._tab.model.root_item, text)
        except SelectorError as exc:
            self._status(str(exc))
            return False
        if not path and not self._tab.model.show_root:
            self._status("Root is not shown")
            return False
        return self.go_to_path(path, clear_filter=True)

    def prompt_go_to_selector(self) -> bool:
        text = prompt_selector(self._tab.view, self.current_selector(), self._validate_selector)
        if text is None:
            return False
        return self.go_to_selector(text)

    # ------------------------------------------------------------------
    # Event filter
    # ------------------------------------------------------------------
    def handle_event_filter(self, watched: QObject | None, event: QEvent) -> bool:
        """Return ``True`` when a keyboard event is consumed."""
        view = self._tab.view
        if view is None or watched not in (view, view.viewport()):
            return False
        if event.type() != QEvent.Type.KeyPress or not isinstance(event, QKeyEvent):
            return False
        if view.state() == QAbstractItemView.State.EditingState:
            # An inline editor owns the keyboard.
            return False

        key_event = event
        key = key_event.key()
        modifiers = key_event.modifiers()
        if key == Qt.Key.Key_Escape and modifiers == Qt.KeyboardModifier.NoModifier:
            if self._parent_mode_depth is not None:
                self.exit_parent_mode()
                return True
            return False
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._edit_name_or_value_from_enter()
            return True
        if key == Qt.Key.Key_Space and modifiers == Qt.KeyboardModifier.NoModifier:
            self.toggle_current_row_expansion_with_space()
            return True
        if self.handle_type_shortcut(key, modifiers):
            return True
        if self.handle_insert_shortcut(key, modifiers):
            return True
        if self.handle_navigation_keys(key, modifiers):
            return True
        if self.handle_arrow_navigation(key, modifiers):
            return True
        return False

    def handle_type_shortcut(self, key: int | Qt.Key, modifiers: Qt.KeyboardModifier) -> bool:
        if key != Qt.Key.Key_T:
            return False
        if modifiers == Qt.KeyboardModifier.NoModifier:
            self._tab.editing.inline.open_type_menu_for_current_row(full=False)
            return True
        if modifiers == Qt.KeyboardModifier.ShiftModifier:
            self._tab.editing.inline.open_type_menu_for_current_row(full=True)
            return True
        if modifiers == Qt.KeyboardModifier.AltModifier:
            self._tab.editing.subtypes.open_for_current_row()
            return True
        return False

    def handle_insert_shortcut(self, key: int | Qt.Key, modifiers: Qt.KeyboardModifier) -> bool:
        # ``Alt+I`` is the tree-scoped smart end insert. The window-level
        # insert actions own Ctrl+I, Ctrl+Shift+I and Alt+Shift+I.
        if key == Qt.Key.Key_I and modifiers == Qt.KeyboardModifier.AltModifier:
            self._tab.editing.do_insert_smart_end()
            return True
        return False

    def handle_navigation_keys(self, key: int | Qt.Key, modifiers: Qt.KeyboardModifier) -> bool:
        ctrl = Qt.KeyboardModifier.ControlModifier
        alt = Qt.KeyboardModifier.AltModifier
        shift = Qt.KeyboardModifier.ShiftModifier
        if modifiers == ctrl:
            if key == Qt.Key.Key_Down:
                self.go_next_sibling()
                return True
            if key == Qt.Key.Key_Up:
                self.go_previous_sibling()
                return True
            return False
        if modifiers == alt:
            if key == Qt.Key.Key_Up:
                self.go_to_parent()
                return True
            if key == Qt.Key.Key_Down:
                self.go_to_child()
                return True
            if key == Qt.Key.Key_G:
                self.go_to_sibling()
                return True
            if key == Qt.Key.Key_Left:
                self.history_back()
                return True
            if key == Qt.Key.Key_Right:
                self.history_forward()
                return True
            return False
        if modifiers == (ctrl | alt):
            if key == Qt.Key.Key_Left:
                self.enter_parent_mode(toward_root=True)
                return True
            if key == Qt.Key.Key_Right:
                self.enter_parent_mode(toward_root=False)
                return True
            return False
        if modifiers == (ctrl | shift):
            if key == Qt.Key.Key_Home:
                self.go_first_sibling()
                return True
            if key == Qt.Key.Key_End:
                self.go_last_sibling()
                return True
            if key == Qt.Key.Key_PageUp:
                self.jump_ten_rows(up=True)
                return True
            if key == Qt.Key.Key_PageDown:
                self.jump_ten_rows(up=False)
                return True
            return False
        return False

    def toggle_current_row_expansion_with_space(self) -> None:
        view = self._tab.view
        if view is None:
            return
        current = view.currentIndex()
        if not current.isValid():
            return
        row_anchor = current.siblingAtColumn(0)
        if not row_anchor.isValid():
            return
        view.setExpanded(row_anchor, not view.isExpanded(row_anchor))

    def handle_arrow_navigation(self, key: int | Qt.Key, modifiers: Qt.KeyboardModifier) -> bool:
        """Use arrows for cell navigation without expanding or collapsing rows."""
        if modifiers != Qt.KeyboardModifier.NoModifier:
            return False

        view = self._tab.view
        if view is None:
            return False
        current = view.currentIndex()
        if not current.isValid():
            return False

        if key in (Qt.Key.Key_PageUp, Qt.Key.Key_PageDown):
            self._reset_navigation_context()
            self.finish_run()
            origin = self.current_source_row()
            moved = self._move_visible(up=key == Qt.Key.Key_PageUp, steps=1)
            target = self.current_source_row()
            if origin.isValid() and target.isValid():
                self._record_selection(origin, target)
            return True

        navigation_key = NavigationKey.from_qt_key(key)
        if navigation_key is None:
            return False

        if navigation_key in (NavigationKey.UP, NavigationKey.DOWN):
            if self._parent_mode_depth is not None:
                delta = -1 if navigation_key is NavigationKey.UP else 1
                self.navigate_active_parent_sibling(delta=delta)
                return True
            return self._handle_smart_row_move(navigation_key)

        self._reset_navigation_context()
        target = QModelIndex(current)
        if navigation_key is NavigationKey.LEFT:
            target = current.siblingAtColumn(max(0, current.column() - 1))
        elif navigation_key is NavigationKey.RIGHT:
            model = view.model()
            if model is None:
                return True
            last_col = max(0, model.columnCount(current.parent()) - 1)
            target = current.siblingAtColumn(min(last_col, current.column() + 1))

        self._set_current_view_index(target, target.column())
        return True

    def _handle_smart_row_move(self, navigation_key: NavigationKey) -> bool:
        self._reset_navigation_context()
        origin = self.current_source_row()
        if not origin.isValid():
            return True
        origin_path = self._tab.view_controller.index_path(origin)
        direction = "up" if navigation_key is NavigationKey.UP else "down"
        moved = self._move_visible(up=direction == "up", steps=1)
        if not moved:
            return True
        new_row0 = self.current_source_row()
        if not new_row0.isValid():
            return True
        new_path = self._tab.view_controller.index_path(new_row0)
        self._begin_run(direction, origin, origin_path)
        self._after_run_move(new_path)
        return True


__all__ = ["JsonTabNavigationController", "NavigationKey"]

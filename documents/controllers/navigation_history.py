"""Bounded per-tab navigation history for tree-node jumps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QModelIndex, QPersistentModelIndex


@dataclass(slots=True)
class NavigationEntry:
    """One recorded node.

    The persistent index is a fast path; ``path`` and ``name`` are the
    fallback used to detect an entry whose row was deleted or re-sorted.
    """

    index: QPersistentModelIndex | None
    path: tuple[int, ...]
    name: Any


class NavigationHistory:
    """A bounded back/forward list of document nodes for one tab."""

    MAX_ENTRIES = 100

    def __init__(self, tab) -> None:
        self._tab = tab
        self._entries: list[NavigationEntry] = []
        self._cursor = -1

    # ------------------------------------------------------------------
    # Read state
    # ------------------------------------------------------------------
    @property
    def entries(self) -> list[NavigationEntry]:
        return list(self._entries)

    @property
    def cursor(self) -> int:
        return self._cursor

    @property
    def can_back(self) -> bool:
        return self._cursor > 0

    @property
    def can_forward(self) -> bool:
        return 0 <= self._cursor < len(self._entries) - 1

    def current_entry(self) -> NavigationEntry | None:
        if 0 <= self._cursor < len(self._entries):
            return self._entries[self._cursor]
        return None

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------
    def clear(self) -> None:
        self._entries.clear()
        self._cursor = -1

    def record(self, source_index: QModelIndex | QPersistentModelIndex) -> bool:
        """Append *source_index* unless it repeats the current entry.

        Returns ``True`` when a new entry was appended.
        """
        if not source_index.isValid():
            return False
        source = QModelIndex(source_index) if isinstance(source_index, QPersistentModelIndex) else source_index
        row0 = source.siblingAtColumn(0)
        if not row0.isValid():
            return False

        tab = self._tab
        path = tab.view_controller.index_path(row0)
        item = tab.model.get_item(row0)
        name = item.name

        current = self.current_entry()
        if current is not None and current.path == path and current.name == name:
            # Refresh the persistent index so a later sort still has a chance
            # of resolving through the fast path.
            current.index = QPersistentModelIndex(row0)
            return False

        # A new jump discards everything that was ahead of the cursor.
        del self._entries[self._cursor + 1 :]
        self._entries.append(NavigationEntry(QPersistentModelIndex(row0), path, name))
        if len(self._entries) > self.MAX_ENTRIES:
            overflow = len(self._entries) - self.MAX_ENTRIES
            del self._entries[:overflow]
        self._cursor = len(self._entries) - 1
        return True

    def reset_to(self, source_index: QModelIndex | QPersistentModelIndex) -> None:
        self.clear()
        self.record(source_index)

    # ------------------------------------------------------------------
    # Walk
    # ------------------------------------------------------------------
    def back(self) -> tuple[int, ...] | None:
        """Move the cursor back, skipping stale entries."""
        i = self._cursor - 1
        while i >= 0:
            path = self._resolved_path(self._entries[i])
            if path is not None:
                self._cursor = i
                return path
            i -= 1
        return None

    def forward(self) -> tuple[int, ...] | None:
        """Move the cursor forward, skipping stale entries."""
        i = self._cursor + 1
        while i < len(self._entries):
            path = self._resolved_path(self._entries[i])
            if path is not None:
                self._cursor = i
                return path
            i += 1
        return None

    def _resolved_path(self, entry: NavigationEntry) -> tuple[int, ...] | None:
        tab = self._tab
        model = tab.model
        if model is None:
            return None

        persistent = entry.index
        if persistent is not None and persistent.isValid():
            source = QModelIndex(persistent)
            row0 = source.siblingAtColumn(0)
            if row0.isValid():
                item = model.get_item(row0)
                if item is not None and item.name == entry.name:
                    path = tab.view_controller.index_path(row0)
                    if path == entry.path:
                        return path

        source = tab.view_controller.index_from_path(entry.path)
        if not source.isValid():
            return None
        item = model.get_item(source)
        if item is None or item.name != entry.name:
            return None
        return entry.path


__all__ = ["NavigationEntry", "NavigationHistory"]

"""Canonical, zero-based selectors for tree nodes."""

from __future__ import annotations

from tree.types import JsonType


def _escape_name(name: str) -> str:
    return name.replace("\\", "\\\\").replace('"', '\\"')


def selector_for_item(item) -> str:
    """Return the canonical selector for *item* (e.g. ``$.a[0].b``)."""
    parts: list[str] = []
    cursor = item
    while cursor is not None and cursor.parent_item is not None:
        parent = cursor.parent_item
        if parent.json_type is JsonType.ARRAY:
            parts.append(f"[{cursor.row()}]")
        else:
            name = cursor.name if isinstance(cursor.name, str) else str(cursor.name or "")
            if name.isidentifier():
                parts.append(f".{name}")
            else:
                parts.append(f'["{_escape_name(name)}"]')
        cursor = parent
    parts.reverse()
    return "$" + "".join(parts)


__all__ = ["selector_for_item"]

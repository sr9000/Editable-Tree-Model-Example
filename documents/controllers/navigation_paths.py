"""Typed comparison-path helpers for parent-node navigation.

A comparison path is the chain of child steps below a chosen parent. Object
levels are addressed by key name and array levels by index, so the same
relative branch can be re-applied under a different parent even when object
key order differs.
"""

from __future__ import annotations

from dataclasses import dataclass

from tree.types import JsonType


@dataclass(frozen=True, slots=True)
class KeyStep:
    """One object-level step, addressed by key name."""

    key: str


@dataclass(frozen=True, slots=True)
class IndexStep:
    """One array-level step, addressed by index."""

    index: int


PathStep = KeyStep | IndexStep


@dataclass(frozen=True, slots=True)
class ComparisonPath:
    """Remembered steps below a parent level.

    ``anchor_depth`` is the number of path rows from the document root to the
    parent the steps are relative to.
    """

    anchor_depth: int
    steps: tuple[PathStep, ...]


def item_at(tab, path: tuple[int, ...]) -> object | None:
    """Return the tree item at *path*, treating the empty path as the root."""
    path = tuple(path)
    if not path:
        return tab.model.root_item
    index = tab.view_controller.index_from_path(path)
    if not index.isValid():
        return None
    return tab.model.get_item(index)


def step_for_child(child) -> PathStep:
    """Return the typed step that addresses *child* from its parent."""
    parent = child.parent_item
    if parent is not None and parent.json_type is JsonType.ARRAY:
        return IndexStep(int(child.row()))
    return KeyStep(str(child.name))


def relative_steps(
    tab,
    anchor_path: tuple[int, ...],
    current_path: tuple[int, ...],
) -> tuple[PathStep, ...]:
    """Return the typed steps from *anchor_path* down to *current_path*."""
    anchor_path = tuple(anchor_path)
    current_path = tuple(current_path)
    if len(current_path) < len(anchor_path):
        return ()
    if current_path[: len(anchor_path)] != anchor_path:
        return ()
    steps: list[PathStep] = []
    for depth in range(len(anchor_path), len(current_path)):
        child = item_at(tab, current_path[: depth + 1])
        if child is None:
            break
        steps.append(step_for_child(child))
    return tuple(steps)


def apply_steps(
    tab,
    parent_path: tuple[int, ...],
    steps: tuple[PathStep, ...],
) -> tuple[int, ...]:
    """Walk *steps* below *parent_path* and return the deepest valid path.

    Matching stops at the first missing key, out-of-range index, or type
    mismatch. The returned path is always an existing node.
    """
    path = tuple(parent_path)
    item = item_at(tab, path)
    for step in steps:
        if item is None:
            break
        if isinstance(step, KeyStep):
            if item.json_type is not JsonType.OBJECT:
                break
            child_row = None
            for row, child in enumerate(item.child_items):
                if str(child.name) == step.key:
                    child_row = row
                    break
            if child_row is None:
                break
            item = item.child(child_row)
            if item is None:
                break
            path = path + (child_row,)
        else:
            if item.json_type is not JsonType.ARRAY:
                break
            if step.index < 0 or step.index >= item.child_count():
                break
            item = item.child(step.index)
            if item is None:
                break
            path = path + (step.index,)
    return path


def first_step_child_row(item, step: PathStep | None) -> int | None:
    """Return the child row addressed by *step* under *item*, if any."""
    if item is None or step is None:
        return None
    if isinstance(step, KeyStep):
        if item.json_type is not JsonType.OBJECT:
            return None
        for row, child in enumerate(item.child_items):
            if str(child.name) == step.key:
                return row
        return None
    if item.json_type is not JsonType.ARRAY:
        return None
    if 0 <= step.index < item.child_count():
        return step.index
    return None


__all__ = [
    "ComparisonPath",
    "IndexStep",
    "KeyStep",
    "PathStep",
    "apply_steps",
    "first_step_child_row",
    "item_at",
    "relative_steps",
    "step_for_child",
]

"""Canonical, zero-based selectors for tree nodes."""

from __future__ import annotations

from dataclasses import dataclass

from tree.types import JsonType


class SelectorError(ValueError):
    """Raised when selector text is malformed or does not resolve."""


@dataclass(frozen=True, slots=True)
class SelectorKeyStep:
    """One object-level step, addressed by key name."""

    key: str


@dataclass(frozen=True, slots=True)
class SelectorIndexStep:
    """One array-level step, addressed by a zero-based index."""

    index: int


SelectorStep = SelectorKeyStep | SelectorIndexStep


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


def _parse_quoted_key(source: str, position: int, steps: list[SelectorStep]) -> int:
    """Parse ``["key"]`` starting at *position* and return the next position."""
    index = position + 2
    chars: list[str] = []
    while index < len(source):
        char = source[index]
        if char == "\\":
            if index + 1 >= len(source):
                raise SelectorError("Invalid selector: unterminated escape in quoted key")
            escaped = source[index + 1]
            if escaped not in ("\\", '"'):
                raise SelectorError(f"Invalid selector: unsupported escape at position {index}")
            chars.append(escaped)
            index += 2
            continue
        if char == '"':
            if index + 1 >= len(source) or source[index + 1] != "]":
                raise SelectorError("Invalid selector: expected ']' after quoted key")
            steps.append(SelectorKeyStep("".join(chars)))
            return index + 2
        chars.append(char)
        index += 1
    raise SelectorError("Invalid selector: unterminated quoted key")


def _parse_bracket(source: str, position: int, steps: list[SelectorStep]) -> int:
    """Parse a quoted key or array index step and return the next position."""
    if position + 1 >= len(source):
        raise SelectorError("Invalid selector: missing ']'")
    if source[position + 1] == '"':
        return _parse_quoted_key(source, position, steps)
    end = source.find("]", position + 1)
    if end == -1:
        raise SelectorError("Invalid selector: missing ']'")
    token = source[position + 1 : end]
    if not token or not token.isdigit():
        raise SelectorError(f"Invalid selector: invalid array index at position {position}")
    steps.append(SelectorIndexStep(int(token)))
    return end + 1


def parse_selector(text: str) -> tuple[SelectorStep, ...]:
    """Parse a canonical selector into typed steps.

    Accepts ``$`` followed by ``.name``, ``["escaped key"]`` and ``[index]``
    steps. Surrounding whitespace is ignored; any other syntax raises
    :class:`SelectorError`.
    """
    source = text.strip()
    if not source.startswith("$"):
        raise SelectorError("Invalid selector: expected '$' at the start")
    steps: list[SelectorStep] = []
    position = 1
    while position < len(source):
        char = source[position]
        if char == ".":
            end = position + 1
            while end < len(source) and source[end] not in ".[":
                end += 1
            name = source[position + 1 : end]
            if not name or not name.isidentifier():
                raise SelectorError(f"Invalid selector: invalid key name at position {position + 1}")
            steps.append(SelectorKeyStep(name))
            position = end
        elif char == "[":
            position = _parse_bracket(source, position, steps)
        else:
            raise SelectorError(f"Invalid selector: unexpected character {char!r} at position {position}")
    return tuple(steps)


def resolve_selector(root_item, text: str) -> tuple[int, ...]:
    """Resolve *text* against *root_item* and return a zero-based path."""
    return resolve_steps(root_item, parse_selector(text))


def resolve_steps(root_item, steps: tuple[SelectorStep, ...]) -> tuple[int, ...]:
    """Resolve already-parsed *steps* against *root_item*."""
    item = root_item
    path: list[int] = []
    for step in steps:
        if isinstance(step, SelectorKeyStep):
            if item.json_type is not JsonType.OBJECT:
                raise SelectorError(f"Invalid selector: key {step.key!r} cannot address a {item.json_type}")
            row = next(
                (row for row, child in enumerate(item.child_items) if str(child.name) == step.key),
                None,
            )
            if row is None:
                raise SelectorError(f"Invalid selector: missing key {step.key!r}")
        else:
            if item.json_type is not JsonType.ARRAY:
                raise SelectorError(f"Invalid selector: index {step.index} cannot address a {item.json_type}")
            if step.index < 0 or step.index >= item.child_count():
                raise SelectorError(f"Invalid selector: index {step.index} is out of range")
            row = step.index
        child = item.child(row)
        if child is None:
            raise SelectorError(f"Invalid selector: no child at position {row}")
        item = child
        path.append(row)
    return tuple(path)


__all__ = [
    "SelectorError",
    "SelectorIndexStep",
    "SelectorKeyStep",
    "SelectorStep",
    "parse_selector",
    "resolve_selector",
    "resolve_steps",
    "selector_for_item",
]

from typing import Any, Final

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core.raw_numeric import RawNumericValue, describe_reason
from settings import SECRET_MASK_CHAR, SECRET_MASK_GLYPHS
from tree.formatting.value_view import format_value
from tree.subtypes import classify_subtype, type_label
from tree.types import SECRET_FAMILY, JsonType

JSON_TYPE_ROLE = Qt.ItemDataRole.UserRole + 1
VALIDATION_SEVERITY_ROLE: Final = Qt.ItemDataRole.UserRole + 2  # "error" | "warning" | None


def font_role_for_name(item, is_root_item: bool) -> QFont | None:
    if is_root_item:
        return None
    if isinstance(item.name, str) and any(ord(ch) > 127 for ch in item.name):
        font = QFont()
        font.setItalic(True)
        return font
    return None


def tooltip_role_for_value(item) -> str | None:
    if item.json_type in SECRET_FAMILY:
        return SECRET_MASK_CHAR * SECRET_MASK_GLYPHS

    if item.json_type is JsonType.RAW_FLOAT and isinstance(item.value, RawNumericValue):
        return (
            "Unsupported as a regular number: "
            f"{describe_reason(item.value.reason)}.\n"
            "Edit it into a normal number, or leave it unchanged to preserve "
            "the raw value for external software that accepts it."
        )

    raw = item.data(2)
    text = "" if raw is None else str(raw)
    if len(text) <= 80:
        return None
    return text[:4096] + ("…" if len(text) > 4096 else "")


def edit_role_value(item, column: int, is_root_item: bool) -> Any:
    if is_root_item and column == 0:
        return "<root>"
    return item.data(column)


def display_role_value(item, column: int, is_root_item: bool, array_index_base: int = 1) -> str:
    if is_root_item and column == 0:
        return "<root>"

    if column == 0 and item.parent_item is not None and item.parent_item.json_type is JsonType.ARRAY:
        return f"#{item.row() + array_index_base}"

    if column == 2:
        return format_value(item.value, item.json_type, item=item, show_preview=True).text

    if column == 1:
        json_type = item.json_type
        child_count = item.child_count() if json_type in (JsonType.ARRAY, JsonType.OBJECT) else 0
        label = type_label(classify_subtype(json_type, item.value, child_count), json_type, item.value, child_count)
        if label is not None:
            return label

    data = item.data(column)
    match data:
        case bool():
            return "true" if data else "false"
        case None:
            return "null"

    return str(data)

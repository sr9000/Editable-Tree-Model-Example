from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from PySide6.QtWidgets import QMessageBox, QWidget


def format_lossy_renames(lossy: Iterable[Mapping[str, Any]]) -> str:
    return "\n".join(f"{rec['old_name']} -> {rec['new_name']}" for rec in lossy)


def show_lossy_warning(parent: QWidget | None, lossy: Iterable[Mapping[str, Any]]) -> None:
    records = list(lossy)
    if not records:
        return
    QMessageBox.warning(
        parent,
        "Lossy field-name conversion",
        "These field names were joined without a recoverable word boundary:\n\n" + format_lossy_renames(records),
    )

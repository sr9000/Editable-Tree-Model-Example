"""Persisted display preferences for the tree and the status-bar navbar."""

from __future__ import annotations

from PySide6.QtCore import QSettings

from settings import APPLICATION_ID

_ARRAY_INDEX_BASE_KEY = "view/array_index_base"
_MAX_NAVBAR_ITEMS_KEY = "view/max_navbar_items"

DEFAULT_ARRAY_INDEX_BASE = 1
DEFAULT_MAX_NAVBAR_ITEMS = 7
MIN_MAX_NAVBAR_ITEMS = 3


def _settings() -> QSettings:
    return QSettings(APPLICATION_ID, "app")


def _coerce_array_index_base(value) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return DEFAULT_ARRAY_INDEX_BASE
    return number if number in (0, 1) else DEFAULT_ARRAY_INDEX_BASE


def _coerce_max_navbar_items(value) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return DEFAULT_MAX_NAVBAR_ITEMS
    return max(MIN_MAX_NAVBAR_ITEMS, number)


def get_array_index_base() -> int:
    return _coerce_array_index_base(_settings().value(_ARRAY_INDEX_BASE_KEY))


def set_array_index_base(base: int) -> None:
    _settings().setValue(_ARRAY_INDEX_BASE_KEY, _coerce_array_index_base(base))


def get_max_navbar_items() -> int:
    return _coerce_max_navbar_items(_settings().value(_MAX_NAVBAR_ITEMS_KEY))


def set_max_navbar_items(limit: int) -> None:
    _settings().setValue(_MAX_NAVBAR_ITEMS_KEY, _coerce_max_navbar_items(limit))

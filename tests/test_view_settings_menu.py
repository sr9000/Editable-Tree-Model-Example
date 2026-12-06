"""Tests for View > Display Options and the persisted display preferences."""

from __future__ import annotations

from PySide6.QtCore import QSettings

from app.main_window import MainWindow
from documents.tab import JsonTab
from settings import APPLICATION_ID, BINARY_INFERENCE_MIN_BYTES
from state.display_preferences import (
    DEFAULT_ARRAY_INDEX_BASE,
    DEFAULT_MAX_NAVBAR_ITEMS,
    MIN_MAX_NAVBAR_ITEMS,
    get_array_index_base,
    get_max_navbar_items,
    set_array_index_base,
    set_max_navbar_items,
)
from state.edit_limits import get_binary_inference_min_bytes, set_binary_inference_min_bytes
from units import format_bytes


def _window(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    return win


# ── persisted values ─────────────────────────────────────────────────────


def test_display_preference_defaults():
    assert get_array_index_base() == DEFAULT_ARRAY_INDEX_BASE
    assert get_max_navbar_items() == DEFAULT_MAX_NAVBAR_ITEMS


def test_display_preferences_persist():
    set_array_index_base(0)
    set_max_navbar_items(4)

    assert get_array_index_base() == 0
    assert get_max_navbar_items() == 4

    settings = QSettings(APPLICATION_ID, "app")
    assert int(settings.value("view/array_index_base")) == 0
    assert int(settings.value("view/max_navbar_items")) == 4


def test_invalid_array_index_base_falls_back_to_default():
    set_array_index_base(2)
    assert get_array_index_base() == DEFAULT_ARRAY_INDEX_BASE

    QSettings(APPLICATION_ID, "app").setValue("view/array_index_base", "not-a-number")
    assert get_array_index_base() == DEFAULT_ARRAY_INDEX_BASE


def test_max_navbar_items_is_clamped_to_minimum():
    set_max_navbar_items(2)
    assert get_max_navbar_items() == MIN_MAX_NAVBAR_ITEMS

    QSettings(APPLICATION_ID, "app").setValue("view/max_navbar_items", "not-a-number")
    assert get_max_navbar_items() == DEFAULT_MAX_NAVBAR_ITEMS


# ── menu contents ────────────────────────────────────────────────────────


def test_display_options_lives_in_the_view_menu(qtbot):
    win = _window(qtbot)
    presenter = win._view_settings

    menu_action = presenter.display_options_menu.menuAction()
    assert menu_action in win.viewMenu.actions()
    assert menu_action.text() == "Display Options"

    labels = [action.text() for action in presenter.display_options_menu.actions()]
    assert presenter.base64_min_action.text() in labels
    assert presenter.max_navbar_action.text() in labels
    assert "Array indices" in labels

    index_labels = [action.text() for action in presenter.array_indices_menu.actions()]
    assert index_labels == ["0-based", "1-based"]


def test_base64_inference_leaves_edit_warning_limits(qtbot):
    win = _window(qtbot)

    limits = [action.text() for action in win._app_settings.limits_menu.actions()]
    assert len(limits) == 4
    assert all("Base64" not in text for text in limits)


def test_display_options_show_current_values_and_checked_state(qtbot):
    set_array_index_base(0)
    set_max_navbar_items(5)
    set_binary_inference_min_bytes(5005)

    win = _window(qtbot)
    presenter = win._view_settings
    presenter.refresh_display_options_menu_entries()

    assert presenter.array_index_actions[0].isChecked()
    assert not presenter.array_index_actions[1].isChecked()
    assert "(5)" in presenter.max_navbar_action.text()
    assert format_bytes(5005) in presenter.base64_min_action.text()


# ── menu actions ─────────────────────────────────────────────────────────


def test_array_index_choice_persists_and_updates_check_state(qtbot):
    win = _window(qtbot)
    presenter = win._view_settings

    presenter.array_index_actions[0].trigger()
    assert get_array_index_base() == 0
    assert presenter.array_index_actions[0].isChecked()

    presenter.array_index_actions[1].trigger()
    assert get_array_index_base() == 1
    assert presenter.array_index_actions[1].isChecked()


def test_new_tab_uses_persisted_index_base(qtbot):
    set_array_index_base(0)
    tab = JsonTab(lambda *_: None, data={"a": [10]}, show_root=True)
    qtbot.addWidget(tab)

    index = tab.view_controller.index_from_path((0, 0))
    assert tab.model.data(index.siblingAtColumn(0)) == "#0"


def test_max_navigation_items_prompt_persists(qtbot, monkeypatch):
    win = _window(qtbot)
    presenter = win._view_settings

    monkeypatch.setattr("app.view_settings.QInputDialog.getInt", lambda *_a, **_k: (4, True))
    presenter.max_navbar_action.trigger()

    assert get_max_navbar_items() == 4
    assert "(4)" in presenter.max_navbar_action.text()


def test_max_navigation_items_below_minimum_is_clamped(qtbot, monkeypatch):
    win = _window(qtbot)
    presenter = win._view_settings

    monkeypatch.setattr("app.view_settings.QInputDialog.getInt", lambda *_a, **_k: (2, True))
    presenter.max_navbar_action.trigger()

    assert get_max_navbar_items() == MIN_MAX_NAVBAR_ITEMS


def test_base64_inference_prompt_persists(qtbot, monkeypatch):
    win = _window(qtbot)
    presenter = win._view_settings

    monkeypatch.setattr("app.view_settings.QInputDialog.getInt", lambda *_a, **_k: (777, True))
    presenter.base64_min_action.trigger()

    assert get_binary_inference_min_bytes() == 777
    assert format_bytes(777) in presenter.base64_min_action.text()


def test_base64_inference_default_is_unchanged(qtbot):
    win = _window(qtbot)
    win._view_settings.refresh_display_options_menu_entries()

    assert get_binary_inference_min_bytes() == BINARY_INFERENCE_MIN_BYTES

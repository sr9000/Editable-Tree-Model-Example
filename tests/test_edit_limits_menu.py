from __future__ import annotations

from PySide6.QtCore import QSettings

from app.main_window import MainWindow
from settings import APPLICATION_ID, BINARY_INFERENCE_MIN_BYTES
from state.edit_limits import (
    get_attach_file_warning_limit_bytes,
    get_binary_edit_warning_limit_bytes,
    get_binary_inference_min_bytes,
    get_multiline_edit_warning_limit_chars,
    get_string_edit_warning_limit_chars,
    set_attach_file_warning_limit_bytes,
    set_binary_edit_warning_limit_bytes,
    set_binary_inference_min_bytes,
    set_multiline_edit_warning_limit_chars,
    set_string_edit_warning_limit_chars,
)


def _clear_limits_settings() -> None:
    settings = QSettings(APPLICATION_ID, "app")
    settings.remove("edit_limits")


def test_file_menu_limit_actions_persist_updates(qtbot, monkeypatch):
    _clear_limits_settings()
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)

    picks = iter([111, 222, 333, 444, 555])

    def _pick(*_args, **_kwargs):
        return next(picks), True

    monkeypatch.setattr("app.app_settings.QInputDialog.getInt", _pick)

    win._app_settings.limit_string_action.trigger()
    win._app_settings.limit_multiline_action.trigger()
    win._app_settings.limit_binary_action.trigger()
    win._app_settings.limit_attach_action.trigger()

    assert get_string_edit_warning_limit_chars() == 111
    assert get_multiline_edit_warning_limit_chars() == 222
    assert get_binary_edit_warning_limit_bytes() == 333
    assert get_attach_file_warning_limit_bytes() == 444
    assert get_binary_inference_min_bytes() == BINARY_INFERENCE_MIN_BYTES
    assert all("Base64" not in action.text() for action in win._app_settings.limits_menu.actions())

    win._view_settings.base64_min_action.trigger()
    assert get_binary_inference_min_bytes() == 555


def test_file_menu_limit_actions_restore_after_restart(qtbot):
    _clear_limits_settings()
    set_string_edit_warning_limit_chars(1001)
    set_multiline_edit_warning_limit_chars(2002)
    set_binary_edit_warning_limit_bytes(3003)
    set_attach_file_warning_limit_bytes(4004)
    set_binary_inference_min_bytes(5005)

    first = MainWindow(yaml_filename="")
    qtbot.addWidget(first)
    first._app_settings.refresh_edit_limits_menu_entries()
    assert "1.00K" in first._app_settings.limit_string_action.text()
    assert "2.00K" in first._app_settings.limit_multiline_action.text()
    assert "KiB" in first._app_settings.limit_binary_action.text()
    assert "KiB" in first._app_settings.limit_attach_action.text()
    assert all("Base64" not in action.text() for action in first._app_settings.limits_menu.actions())
    first._view_settings.refresh_display_options_menu_entries()
    assert "4.89 KiB" in first._view_settings.base64_min_action.text()
    first.close()
    first.deleteLater()

    second = MainWindow(yaml_filename="")
    qtbot.addWidget(second)
    second._app_settings.refresh_edit_limits_menu_entries()
    assert "1.00K" in second._app_settings.limit_string_action.text()
    assert "2.00K" in second._app_settings.limit_multiline_action.text()
    assert "KiB" in second._app_settings.limit_binary_action.text()
    assert "KiB" in second._app_settings.limit_attach_action.text()
    second._view_settings.refresh_display_options_menu_entries()
    assert "4.89 KiB" in second._view_settings.base64_min_action.text()


def test_binary_inference_min_bytes_default():
    _clear_limits_settings()
    assert get_binary_inference_min_bytes() == BINARY_INFERENCE_MIN_BYTES


def test_legacy_base64_char_key_is_ignored():
    _clear_limits_settings()
    settings = QSettings(APPLICATION_ID, "app")
    settings.setValue("edit_limits/base64_min_length_chars", 5)
    try:
        assert get_binary_inference_min_bytes() == BINARY_INFERENCE_MIN_BYTES
    finally:
        _clear_limits_settings()

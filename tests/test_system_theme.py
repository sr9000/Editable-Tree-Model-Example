from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtGui import QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from settings import APPLICATION_ID
from state.theme_settings import set_follow_system, set_manual_theme_name
from themes.auto import parse_gsettings_color_scheme, parse_portal_color_scheme


def _theme_settings() -> QSettings:
    return QSettings(APPLICATION_ID, "theme")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, "dark"),
        (2, "light"),
        (0, None),
        (None, None),
        (True, None),
        ("1", None),
    ],
)
def test_parse_portal_color_scheme(value, expected):
    assert parse_portal_color_scheme(value) == expected


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("'prefer-dark'\n", "dark"),
        ('"prefer-light"\n', "light"),
        ("'default'\n", None),
        ("", None),
    ],
)
def test_parse_gsettings_color_scheme(output, expected):
    assert parse_gsettings_color_scheme(output) == expected


def test_theme_applies_full_window_palette(qtbot, tmp_path, monkeypatch):
    QStandardPaths.setTestModeEnabled(True)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    _theme_settings().clear()
    set_follow_system(False)

    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)

    dark_theme = win._theme_registry.default_for_mode("dark")
    win._apply_theme(dark_theme)

    app = QApplication.instance()
    assert isinstance(app, QApplication)
    pal = app.palette()
    p = dark_theme.palette
    muted = p.affix_text if p.affix_text is not None else p.base_fg

    assert pal.color(QPalette.ColorRole.Window).name().lower() == p.alternate_bg.name().lower()
    assert pal.color(QPalette.ColorRole.Button).name().lower() == p.alternate_bg.name().lower()
    assert pal.color(QPalette.ColorRole.ButtonText).name().lower() == p.base_fg.name().lower()
    assert pal.color(QPalette.ColorRole.ToolTipBase).name().lower() == p.alternate_bg.name().lower()
    assert pal.color(QPalette.ColorRole.ToolTipText).name().lower() == p.base_fg.name().lower()
    assert pal.color(QPalette.ColorRole.PlaceholderText).name().lower() == muted.name().lower()

    light_theme = win._theme_registry.default_for_mode("light")
    win._apply_theme(light_theme)
    pal = app.palette()
    assert pal.color(QPalette.ColorRole.Window).name().lower() == light_theme.palette.alternate_bg.name().lower()
    assert pal.color(QPalette.ColorRole.ButtonText).name().lower() == light_theme.palette.base_fg.name().lower()


def test_system_theme_change_reloads_followed_theme(qtbot, tmp_path, monkeypatch):
    QStandardPaths.setTestModeEnabled(True)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    _theme_settings().clear()
    set_follow_system(True)

    mode = {"value": "light"}
    monkeypatch.setattr("app.theme_controller.detect_system_mode", lambda _app: mode["value"])
    monkeypatch.setattr("state.theme_settings.detect_system_mode", lambda _app: mode["value"])

    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    assert win._theme.mode == "light"

    mode["value"] = "dark"
    win._theme_controller.on_system_color_scheme_changed()

    assert win._theme.mode == "dark"
    app = QGuiApplication.instance()
    assert isinstance(app, QGuiApplication)
    win.close()


def test_system_theme_change_ignored_when_not_following(qtbot, tmp_path, monkeypatch):
    QStandardPaths.setTestModeEnabled(True)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    _theme_settings().clear()
    set_follow_system(False)
    set_manual_theme_name("Default Light")

    mode = {"value": "light"}
    monkeypatch.setattr("app.theme_controller.detect_system_mode", lambda _app: mode["value"])
    monkeypatch.setattr("state.theme_settings.detect_system_mode", lambda _app: mode["value"])

    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    assert win._theme.mode == "light"

    mode["value"] = "dark"
    win._theme_controller.on_system_color_scheme_changed()

    assert win._theme.mode == "light"
    win.close()

from __future__ import annotations

import os

import main as main_module


def test_configure_bundled_qt_plugins_sets_bundled_paths(monkeypatch, tmp_path):
    plugins = tmp_path / "PySide6" / "Qt" / "plugins"
    platforms = plugins / "platforms"
    platforms.mkdir(parents=True)
    monkeypatch.setattr(main_module, "meipass_root", lambda: tmp_path)
    monkeypatch.setenv("QT_PLUGIN_PATH", "/some/other/plugins")
    monkeypatch.setenv("QT_QPA_PLATFORM_PLUGIN_PATH", "/some/other/platforms")

    main_module._configure_bundled_qt_plugins()

    assert os.environ["QT_PLUGIN_PATH"] == str(plugins)
    assert os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] == str(platforms)


def test_configure_bundled_qt_plugins_leaves_source_runs_alone(monkeypatch):
    monkeypatch.setattr(main_module, "meipass_root", lambda: None)
    monkeypatch.setenv("QT_PLUGIN_PATH", "/kept/plugins")
    monkeypatch.delenv("QT_QPA_PLATFORM_PLUGIN_PATH", raising=False)

    main_module._configure_bundled_qt_plugins()

    assert os.environ["QT_PLUGIN_PATH"] == "/kept/plugins"
    assert "QT_QPA_PLATFORM_PLUGIN_PATH" not in os.environ


def test_configure_linux_system_dialogs_prefers_portal(monkeypatch):
    monkeypatch.setattr(main_module.sys, "platform", "linux")
    monkeypatch.setenv("DBUS_SESSION_BUS_ADDRESS", "unix:path=/run/user/1000/bus")
    monkeypatch.delenv("QT_QPA_PLATFORMTHEME", raising=False)

    main_module._configure_linux_system_dialogs()

    assert os.environ["QT_QPA_PLATFORMTHEME"] == "xdgdesktopportal"


def test_configure_linux_system_dialogs_respects_override_and_non_linux(monkeypatch):
    monkeypatch.setattr(main_module.sys, "platform", "linux")
    monkeypatch.setenv("DBUS_SESSION_BUS_ADDRESS", "unix:path=/run/user/1000/bus")
    monkeypatch.setenv("QT_QPA_PLATFORMTHEME", "gtk3")

    main_module._configure_linux_system_dialogs()
    assert os.environ["QT_QPA_PLATFORMTHEME"] == "gtk3"

    monkeypatch.delenv("QT_QPA_PLATFORMTHEME", raising=False)
    monkeypatch.setattr(main_module.sys, "platform", "darwin")
    main_module._configure_linux_system_dialogs()
    assert "QT_QPA_PLATFORMTHEME" not in os.environ

from __future__ import annotations

import os
import subprocess
from typing import Literal

from PySide6.QtCore import Qt
from PySide6.QtDBus import QDBus, QDBusConnection, QDBusMessage, QDBusVariant
from PySide6.QtGui import QGuiApplication

from app.runtime_compat import system_color_scheme

ColorSchemeName = Literal["light", "dark"]

_PORTAL_SERVICE = "org.freedesktop.portal.Desktop"
_PORTAL_PATH = "/org/freedesktop/portal/desktop"
_PORTAL_SETTINGS_INTERFACE = "org.freedesktop.portal.Settings"
_APPEARANCE_NAMESPACE = "org.freedesktop.appearance"
_COLOR_SCHEME_KEY = "color-scheme"
_PORTAL_CALL_TIMEOUT_MS = 300


def parse_portal_color_scheme(value: object) -> ColorSchemeName | None:
    """Map an ``org.freedesktop.appearance color-scheme`` value to a mode.

    The portal defines ``1`` as prefer-dark, ``2`` as prefer-light, and ``0``
    as no preference.  DBus variants are unwrapped at every nesting level
    because Qt bindings and portal implementations differ on how many layers
    they expose.
    """
    while isinstance(value, QDBusVariant):
        value = value.variant()
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value == 1:
        return "dark"
    if value == 2:
        return "light"
    return None


def parse_gsettings_color_scheme(output: str) -> ColorSchemeName | None:
    """Parse ``gsettings get org.gnome.desktop.interface color-scheme``."""
    value = output.strip().strip("'\"")
    if value == "prefer-dark":
        return "dark"
    if value == "prefer-light":
        return "light"
    return None


def portal_color_scheme() -> ColorSchemeName | None:
    """Read the color-scheme preference from the XDG desktop portal."""
    bus = QDBusConnection.sessionBus()
    if not bus.isConnected():
        return None
    message = QDBusMessage.createMethodCall(
        _PORTAL_SERVICE,
        _PORTAL_PATH,
        _PORTAL_SETTINGS_INTERFACE,
        "Read",
    )
    message.setArguments([_APPEARANCE_NAMESPACE, _COLOR_SCHEME_KEY])
    reply = bus.call(message, QDBus.CallMode.Block, _PORTAL_CALL_TIMEOUT_MS)
    if reply.type() == QDBusMessage.MessageType.ErrorMessage:
        return None
    arguments = reply.arguments()
    if not arguments:
        return None
    return parse_portal_color_scheme(arguments[0])


def gsettings_color_scheme() -> ColorSchemeName | None:
    """Read the GNOME color-scheme preference via ``gsettings``."""
    try:
        result = subprocess.run(
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
            capture_output=True,
            text=True,
            timeout=1.0,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return parse_gsettings_color_scheme(result.stdout)


def desktop_color_scheme() -> ColorSchemeName | None:
    """Return the desktop's explicit light/dark preference when available.

    On Wayland a Qt platform-theme plugin may be missing (notably from
    AppImage bundles), leaving ``QStyleHints.colorScheme()`` at ``Unknown``.
    Asking the desktop portal / GNOME settings directly avoids depending on
    that plugin and also reflects system changes independently of the color
    scheme the app itself pushed into Qt.
    """
    mode = portal_color_scheme()
    if mode is not None:
        return mode
    if os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        return gsettings_color_scheme()
    return None


def detect_system_mode(app: QGuiApplication) -> ColorSchemeName:
    """Resolve the system light/dark preference.

    Prefer the desktop's own setting (portal / GSettings), then Qt's platform
    color scheme, and finally the application palette as a last resort.
    """
    desktop_mode = desktop_color_scheme()
    if desktop_mode is not None:
        return desktop_mode

    hints = app.styleHints()
    color_scheme = system_color_scheme(hints)
    if color_scheme == Qt.ColorScheme.Dark:
        return "dark"
    if color_scheme == Qt.ColorScheme.Light:
        return "light"

    window_color = app.palette().window().color()
    return "light" if window_color.lightness() >= 128 else "dark"

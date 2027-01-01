import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.runtime_compat import meipass_root


def _configure_bundled_qt_plugins() -> None:
    """Force frozen builds to use the Qt plugins bundled inside the executable.

    Host-shell Qt environment variables (notably an inherited
    ``QT_QPA_PLATFORM_PLUGIN_PATH``) can otherwise point Qt at a system plugin
    directory that lacks the Wayland QPA plugin, making
    ``QT_QPA_PLATFORM=wayland`` fail inside the AppImage.
    """
    root = meipass_root()
    if root is None:
        return
    plugins = root / "PySide6" / "Qt" / "plugins"
    platforms = plugins / "platforms"
    if platforms.is_dir():
        os.environ["QT_PLUGIN_PATH"] = str(plugins)
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(platforms)


def _resolve_app_icon() -> QIcon:
    """Return the bundled application icon, or an empty QIcon if missing.

    In a PyInstaller one-file build the data tree is unpacked under
    ``sys._MEIPASS``; in a normal source checkout it lives next to the
    repository root.
    """
    base = meipass_root() or Path(__file__).resolve().parent
    icon_path = base / "packaging" / "linux" / "editabletreemodel.png"
    if icon_path.is_file():
        return QIcon(str(icon_path))
    return QIcon()


def main():
    filename = ""

    if len(sys.argv) == 2:
        filename = sys.argv[1]

    _configure_bundled_qt_plugins()
    app = QApplication(sys.argv)
    # Force the cross-platform Fusion style so hover/selection palettes are
    # consistent and themable on every platform. Notably it tames the bright
    # blue native ``State_MouseOver`` highlight on Windows (issue #05).
    if sys.platform.startswith("win"):
        app.setStyle("Fusion")
    icon = _resolve_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)
    window = MainWindow(filename)
    window.show_with_restored_mode()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

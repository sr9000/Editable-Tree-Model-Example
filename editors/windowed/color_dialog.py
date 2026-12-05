from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QColorDialog, QWidget


def _focus_target(parent: QWidget) -> QWidget:
    """Pick the widget that should regain focus when the picker closes.

    Inline editors are parented to the item view's viewport, so the owning
    scroll area is the deterministic choice. Contract editors that pass a
    plain widget fall back to whatever had focus before the dialog opened.
    """
    owner = parent.parentWidget()
    if isinstance(owner, QAbstractScrollArea):
        return owner
    focused = QApplication.focusWidget()
    return focused if focused is not None else parent


def _restore_focus(target: QWidget) -> None:
    target.setFocus(Qt.FocusReason.OtherFocusReason)


def create_color_picker(
    parent: QWidget,
    *,
    initial: QColor,
    with_alpha: bool,
    title: str,
    callback: Callable[[QColor], None],
) -> QColorDialog:
    """Create a colour picker backed by a plain ``QColorDialog``.

    ``initial`` is the item's current colour, so adjusting an existing value
    starts from that colour instead of a default.

    Deliberately *not* a Python subclass: in PySide6 6.11 a subclassed
    ``QColorDialog`` leaves its window-modal blocker in the application's
    modal stack after it closes, which freezes the parent window even though
    the dialog is hidden. A plain instance releases the blocker correctly.
    """
    dialog = QColorDialog(parent)
    # Use the Qt widget picker everywhere: the native picker on some desktops
    # remembers an unrelated last colour (e.g. BF4040) and does not reliably
    # start from the item's current value.
    dialog.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog, True)
    if with_alpha:
        # Enable alpha before setting the colour: the constructor's
        # currentColor path drops the alpha when the channel is disabled.
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, True)
    dialog.setCurrentColor(initial)
    dialog.setWindowTitle(title)
    dialog.colorSelected.connect(callback)
    focus_target = _focus_target(parent)
    dialog.finished.connect(lambda _result: _restore_focus(focus_target))
    return dialog

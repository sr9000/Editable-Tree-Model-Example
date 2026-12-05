from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractScrollArea, QApplication, QColorDialog, QWidget


class _InitialColorSync(QObject):
    """Re-apply the colour after a native picker finishes showing.

    Native pickers may build their palette during ``show`` and visually keep
    the previous selection even though ``currentColor`` was set before
    ``open()``. Re-applying on the next event turn keeps the visible
    selection and the committed value on the item's colour.
    """

    def __init__(self, dialog: QColorDialog, initial: QColor) -> None:
        super().__init__(dialog)
        self._dialog = dialog
        self._initial = QColor(initial)

    def eventFilter(self, obj, event):  # type: ignore[override]
        if event.type() == QEvent.Type.Show:
            QTimer.singleShot(0, self._apply)
        return False

    def _apply(self) -> None:
        if self._dialog.isVisible():
            self._dialog.setCurrentColor(self._initial)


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
    starts from that colour instead of a default. It is applied before
    ``open()`` so the platform-native picker starts from it too.

    Deliberately *not* a Python subclass: in PySide6 6.11 a subclassed
    ``QColorDialog`` leaves its window-modal blocker in the application's
    modal stack after it closes, which freezes the parent window even though
    the dialog is hidden. A plain instance releases the blocker correctly.
    """
    dialog = QColorDialog(parent)
    if with_alpha:
        # Enable alpha before setting the colour: the constructor's
        # currentColor path drops the alpha when the channel is disabled.
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, True)
    dialog.setCurrentColor(initial)
    dialog.setWindowTitle(title)
    dialog.colorSelected.connect(callback)
    color_sync = _InitialColorSync(dialog, initial)
    dialog.installEventFilter(color_sync)
    dialog._initial_color_sync = color_sync  # keep the Python wrapper alive
    focus_target = _focus_target(parent)
    dialog.finished.connect(lambda _result: _restore_focus(focus_target))
    return dialog

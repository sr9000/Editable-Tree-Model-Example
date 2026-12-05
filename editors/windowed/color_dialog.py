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
    if focused is not None:
        return focused
    return parent


class ColorPickerDialog(QColorDialog):
    """Thin, app-agnostic ``QColorDialog`` wrapper.

    The host supplies the initial colour, whether alpha is editable, a
    window title, and a callback invoked with the selected ``QColor``.
    Encoding/committing the picked colour stays with the host.
    """

    def __init__(
        self,
        parent: QWidget,
        *,
        initial: QColor,
        with_alpha: bool,
        title: str,
        callback: Callable[[QColor], None],
    ) -> None:
        super().__init__(parent, currentColor=initial)
        if with_alpha:
            self.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, True)
        self.setWindowTitle(title)
        self.colorSelected.connect(callback)
        self._restore_focus_to = _focus_target(parent)
        self.finished.connect(self._restore_focus)

    def _restore_focus(self, _result: int) -> None:
        target = self._restore_focus_to
        if target is not None:
            target.setFocus(Qt.FocusReason.OtherFocusReason)

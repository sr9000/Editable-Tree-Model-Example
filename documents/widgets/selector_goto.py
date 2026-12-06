"""Dialog for jumping to a node by its canonical selector."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QLineEdit, QVBoxLayout, QWidget


class SelectorGotoDialog(QDialog):
    """Text prompt that validates a selector before accepting."""

    def __init__(
        self,
        parent: QWidget | None,
        initial_text: str,
        validator: Callable[[str], str | None],
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Go to Selector")
        self.setModal(True)
        self._validator = validator

        self._edit = QLineEdit(initial_text, self)
        self._edit.setPlaceholderText('e.g. $.a[0].b or $["key with spaces"]')
        self._error = QLabel("", self)
        self._error.setWordWrap(True)
        self._error.setStyleSheet("color: #c62828;")
        self._error.setVisible(False)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Selector:", self))
        layout.addWidget(self._edit)
        layout.addWidget(self._error)
        layout.addWidget(self._buttons)

        self._edit.textChanged.connect(self._validate)
        self._validate(initial_text)

    @property
    def edit(self) -> QLineEdit:
        return self._edit

    @property
    def error_label(self) -> QLabel:
        return self._error

    @property
    def buttons(self) -> QDialogButtonBox:
        return self._buttons

    def text(self) -> str:
        return self._edit.text()

    def _validate(self, text: str) -> bool:
        message = self._validator(text)
        self._error.setText(message or "")
        self._error.setVisible(bool(message))
        self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(not message)
        return not message

    def accept(self) -> None:  # type: ignore[override]
        if not self._validate(self._edit.text()):
            return
        super().accept()


def prompt_selector(
    parent: QWidget | None,
    initial_text: str,
    validator: Callable[[str], str | None],
) -> str | None:
    dialog = SelectorGotoDialog(parent, initial_text, validator)
    try:
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.text()
    finally:
        dialog.deleteLater()


__all__ = ["SelectorGotoDialog", "prompt_selector"]

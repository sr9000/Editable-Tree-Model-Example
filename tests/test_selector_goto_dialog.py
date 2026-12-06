"""Tests for the Go to Selector dialog."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox

from documents.widgets.selector_goto import SelectorGotoDialog, prompt_selector


def _validator(text: str) -> str | None:
    if text.startswith("$"):
        return None
    return "Invalid selector: expected '$' at the start"


def test_valid_selector_enables_accept_and_hides_error(qtbot):
    dialog = SelectorGotoDialog(None, "$.a[0].b", _validator)
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.text() == "$.a[0].b"
    assert dialog.error_label.text() == ""
    assert not dialog.error_label.isVisible()
    assert dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()


def test_invalid_selector_shows_inline_error_and_blocks_accept(qtbot):
    dialog = SelectorGotoDialog(None, "a.b", _validator)
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert "Invalid selector" in dialog.error_label.text()
    assert dialog.error_label.isVisible()
    assert not dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()

    dialog.accept()
    assert dialog.result() != int(QDialog.DialogCode.Accepted)


def test_typing_a_valid_selector_clears_the_error(qtbot):
    dialog = SelectorGotoDialog(None, "a.b", _validator)
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    dialog.edit.setText("$")
    QApplication.processEvents()

    assert dialog.error_label.text() == ""
    assert not dialog.error_label.isVisible()
    assert dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()

    dialog.accept()
    assert dialog.result() == int(QDialog.DialogCode.Accepted)


def test_prompt_selector_returns_accepted_text(qtbot, monkeypatch):
    monkeypatch.setattr(SelectorGotoDialog, "exec", lambda self: int(QDialog.DialogCode.Accepted))

    assert prompt_selector(None, "$.a", _validator) == "$.a"


def test_prompt_selector_returns_none_on_cancel(qtbot, monkeypatch):
    monkeypatch.setattr(SelectorGotoDialog, "exec", lambda self: int(QDialog.DialogCode.Rejected))

    assert prompt_selector(None, "$.a", _validator) is None

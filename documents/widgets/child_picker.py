"""Small pickers for jumping to a direct child of an object or array."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PySide6.QtCore import QSortFilterProxyModel, QStringListModel, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QListView,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class ObjectChildPickerDialog(QDialog):
    """Filterable list of an object's direct child names."""

    def __init__(
        self,
        parent: QWidget | None,
        names: Sequence[str],
        initial_selection: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Go to Child")
        self.setModal(True)
        self._names = list(names)
        self._initial_selection = initial_selection

        self._filter_edit = QLineEdit(self)
        self._filter_edit.setPlaceholderText("Filter keys")
        self._list_view = QListView(self)
        self._model = QStringListModel(self._names, self)
        self._proxy = QSortFilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._proxy.setFilterFixedString("")
        self._list_view.setModel(self._proxy)
        self._list_view.setEditTriggers(QListView.EditTrigger.NoEditTriggers)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self._filter_edit)
        layout.addWidget(self._list_view, 1)
        layout.addWidget(self._buttons)

        self._filter_edit.textChanged.connect(self._on_filter_changed)
        self._list_view.doubleClicked.connect(lambda _index: self.accept())
        self._on_filter_changed("")

    @property
    def proxy(self) -> QSortFilterProxyModel:
        return self._proxy

    def _on_filter_changed(self, text: str) -> None:
        self._proxy.setFilterFixedString(text)
        if not text and self._initial_selection is not None:
            try:
                row = self._names.index(self._initial_selection)
            except ValueError:
                row = -1
            if row >= 0:
                source = self._model.index(row, 0)
                index = self._proxy.mapFromSource(source)
                if index.isValid():
                    self._list_view.setCurrentIndex(index)
                    self._list_view.scrollTo(index, QAbstractItemView.ScrollHint.PositionAtCenter)
                    return
        if self._proxy.rowCount() > 0:
            self._list_view.setCurrentIndex(self._proxy.index(0, 0))
        else:
            self._list_view.clearSelection()

    def selected_name(self) -> str | None:
        index = self._list_view.currentIndex()
        if not index.isValid():
            if self._proxy.rowCount() == 0:
                return None
            index = self._proxy.index(0, 0)
        source = self._proxy.mapToSource(index)
        if not source.isValid():
            return None
        return self._model.data(source, Qt.ItemDataRole.DisplayRole)

    def accept(self) -> None:  # type: ignore[override]
        if self.selected_name() is None:
            return
        super().accept()


class ArrayChildPickerDialog(QDialog):
    """Numeric index prompt for an array's direct children."""

    def __init__(
        self,
        parent: QWidget | None,
        count: int,
        label_for_index: Callable[[int], str] | None = None,
        initial_index: int | None = None,
        index_base: int = 0,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Go to Child")
        self.setModal(True)
        self._count = max(0, int(count))
        self._label_for_index = label_for_index
        self._index_base = 1 if int(index_base) == 1 else 0

        self._spin = QSpinBox(self)
        if self._count > 0:
            self._spin.setRange(self._index_base, self._index_base + self._count - 1)
            initial = initial_index if initial_index is not None else 0
            initial = max(0, min(int(initial), self._count - 1))
            self._spin.setValue(self._index_base + initial)
        else:
            self._spin.setRange(self._index_base, self._index_base)
            self._spin.setEnabled(False)
        self._preview = QLabel(self)
        self._preview.setWordWrap(True)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)
        if self._count <= 0:
            self._buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Array index ({self._index_base}-based):", self))
        layout.addWidget(self._spin)
        layout.addWidget(self._preview)
        layout.addWidget(self._buttons)

        self._spin.valueChanged.connect(self._update_preview)
        self._update_preview(self._spin.value())

    @property
    def spin(self) -> QSpinBox:
        return self._spin

    def _update_preview(self, index: int) -> None:
        if self._count <= 0:
            self._preview.setText("This array has no children.")
            return
        if self._label_for_index is not None:
            detail = self._label_for_index(int(index) - self._index_base)
        else:
            detail = f"[{index}]"
        self._preview.setText(f"Target: {detail}")

    def selected_index(self) -> int | None:
        if self._count <= 0:
            return None
        return int(self._spin.value()) - self._index_base

    def accept(self) -> None:  # type: ignore[override]
        if self.selected_index() is None:
            return
        super().accept()


def prompt_child_name(
    parent: QWidget | None,
    names: Sequence[str],
    initial_selection: str | None = None,
) -> str | None:
    dialog = ObjectChildPickerDialog(parent, names, initial_selection=initial_selection)
    try:
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.selected_name()
    finally:
        dialog.deleteLater()


def prompt_child_index(
    parent: QWidget | None,
    count: int,
    label_for_index: Callable[[int], str] | None = None,
    initial_index: int | None = None,
    index_base: int = 0,
) -> int | None:
    dialog = ArrayChildPickerDialog(
        parent,
        count,
        label_for_index=label_for_index,
        initial_index=initial_index,
        index_base=index_base,
    )
    try:
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        return dialog.selected_index()
    finally:
        dialog.deleteLater()


__all__ = [
    "ArrayChildPickerDialog",
    "ObjectChildPickerDialog",
    "prompt_child_index",
    "prompt_child_name",
]

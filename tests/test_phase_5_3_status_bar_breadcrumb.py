import base64

from PySide6.QtCore import QModelIndex

from documents.tab import JsonTab


def test_breadcrumb_hint_updates_on_selection_and_clears(qtbot):
    tab = JsonTab(lambda *_: None, data={"foo": {"bar": [1, "xyz"]}})
    qtbot.addWidget(tab)

    foo_index = tab.model.index(0, 0, QModelIndex())
    bar_index = tab.model.index(0, 0, foo_index)
    leaf_index = tab.model.index(1, 0, bar_index)

    tab.view.setCurrentIndex(tab.view_controller.source_to_view(leaf_index))
    assert tab.view_state.breadcrumb.hint_text() == "(string, 3 chars)"

    tab.view.selectionModel().clearCurrentIndex()
    assert tab.view_state.breadcrumb.hint_text() == ""


def test_breadcrumb_size_hints_for_container_and_binary(qtbot):
    blob = base64.b64encode(b"my lovely bytes!" * 8).decode("ascii")

    tab = JsonTab(lambda *_: None, data={"obj": {"k": "v"}, "blob": blob})
    qtbot.addWidget(tab)

    obj_index = tab.model.index(0, 0, QModelIndex())
    tab.view.setCurrentIndex(tab.view_controller.source_to_view(obj_index))
    assert tab.view_state.breadcrumb.hint_text() == "(object, 1 keys)"

    blob_name_index = tab.model.index(1, 0, QModelIndex())
    tab.view.setCurrentIndex(tab.view_controller.source_to_view(blob_name_index))
    assert tab.view_state.breadcrumb.hint_text() == "(bytes, 128 byte)"


def test_breadcrumb_size_hint_for_urlsafe_binary(qtbot):
    raw = bytes((i * 137 + 29) % 256 for i in range(128))
    blob = base64.urlsafe_b64encode(raw).decode("ascii")

    tab = JsonTab(lambda *_: None, data={"blob": blob})
    qtbot.addWidget(tab)

    blob_index = tab.model.index(0, 0, QModelIndex())
    tab.view.setCurrentIndex(tab.view_controller.source_to_view(blob_index))
    assert tab.view_state.breadcrumb.hint_text() == "(bytes (url), 128 byte)"

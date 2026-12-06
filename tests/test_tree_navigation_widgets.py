from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QLabel, QToolButton

from documents.controllers import navigation as navigation_module
from documents.tab import JsonTab
from documents.widgets.child_picker import ArrayChildPickerDialog, ObjectChildPickerDialog
from state.display_preferences import get_max_navbar_items, set_array_index_base, set_max_navbar_items
from tree.selector import selector_for_item


def _make_tab(qtbot, data, *, show_root: bool = True, statuses=None):
    if statuses is None:
        tab = JsonTab(lambda *_: None, data=data, show_root=show_root)
    else:
        tab = JsonTab(
            None,
            lambda message, _timeout=0: statuses.append(message),
            data=data,
            show_root=show_root,
        )
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()
    return tab


def _select(tab: JsonTab, *path: int) -> None:
    index = tab.view_controller.index_from_path(path)
    view_index = tab.view_controller.source_to_view(index)
    sm = tab.view.selectionModel()
    sm.setCurrentIndex(
        view_index,
        QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows,
    )
    QApplication.processEvents()


def test_navbar_shows_root_to_current_and_marks_current(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": {"c": 1}}})
    _select(tab, 0, 0, 0)

    navbar = tab.view_state.navbar
    assert navbar.isVisible()
    assert navbar.item_labels() == ["$", "a", "b", "c"]
    assert navbar.current_labels() == ["c"]


def test_navbar_uses_array_indices(qtbot):
    set_array_index_base(1)
    tab = _make_tab(qtbot, {"a": [10, {"b": 2}]})
    _select(tab, 0, 0)

    navbar = tab.view_state.navbar
    assert navbar.item_labels() == ["$", "a", "[1]"]

    set_array_index_base(0)
    navbar.refresh_from_current()
    assert navbar.item_labels() == ["$", "a", "[0]"]


def test_navbar_array_menu_labels_honour_index_base(qtbot):
    set_array_index_base(1)
    tab = _make_tab(qtbot, {"a": [10, 20]})
    _select(tab, 0, 0)

    assert tab.navigation.sibling_label((0, 0), 1) == "[2]"

    set_array_index_base(0)
    assert tab.navigation.sibling_label((0, 0), 1) == "[1]"


def test_qualified_name_stays_zero_based_under_display_base(qtbot):
    tab = _make_tab(qtbot, {"a": [10, 20]})
    index = tab.view_controller.index_from_path((0, 0))

    set_array_index_base(1)
    assert tab.view_controller.qualified_name(index).endswith(".a[0]")

    set_array_index_base(0)
    assert tab.view_controller.qualified_name(index).endswith(".a[0]")


def test_navbar_button_click_selects_ancestor(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}, "c": 2})
    _select(tab, 0, 0)

    navbar = tab.view_state.navbar
    navbar.pathActivated.emit((0,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == (0,)
    assert tab.navigation.history.entries[-1].path == (0,)


def test_navbar_caps_deep_paths_and_exposes_overflow(qtbot):
    data = 1
    for _ in range(12):
        data = {"k": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 12))

    navbar = tab.view_state.navbar
    assert len(navbar.item_labels()) == 13
    assert navbar.item_labels()[:3] == ["$", "k", "k"]
    assert len(navbar._hidden_items) == 6
    assert any(button.text() == "…" for button in navbar.findChildren(QToolButton))


def test_navbar_honours_custom_navigation_limit(qtbot):
    set_max_navbar_items(4)
    data = 1
    for _ in range(6):
        data = {"k": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 6))

    navbar = tab.view_state.navbar
    labels = ["…" if isinstance(entry, list) else entry.label for entry in navbar._visible_entries()]
    assert labels == ["$", "k", "…", "k", "k"]
    assert len(navbar._hidden_items) == 3


def test_navbar_limit_below_minimum_clamps_to_three(qtbot):
    set_max_navbar_items(2)
    assert get_max_navbar_items() == 3
    data = 1
    for _ in range(6):
        data = {"k": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 6))

    navbar = tab.view_state.navbar
    labels = ["…" if isinstance(entry, list) else entry.label for entry in navbar._visible_entries()]
    assert labels == ["$", "k", "…", "k"]
    assert len(navbar._hidden_items) == 4


def test_navbar_overflow_item_is_a_nested_action_menu(qtbot):
    set_max_navbar_items(4)
    data = 1
    for _ in range(6):
        data = {"k": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 6))

    navbar = tab.view_state.navbar
    button = navbar._make_overflow_button(navbar._hidden_items)
    submenus = [action.menu() for action in button.menu().actions()]

    assert len(submenus) == len(navbar._hidden_items)
    assert all(submenu is not None for submenu in submenus)
    texts = [action.text() for action in submenus[0].actions()]
    assert texts[0] == "Go To This Node"
    assert "Go To Prev" in texts
    assert "Go To Next" in texts
    assert "Go To Sibling" in texts
    assert "Go To Child" in texts
    assert submenus[0].actions()[0].isEnabled()


def test_navbar_copy_selector_on_visible_and_root_items(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": 1}})
    _select(tab, 0, 0)

    navbar = tab.view_state.navbar
    visible_menu = navbar.build_item_menu(navbar.items[1])
    texts = [action.text() for action in visible_menu.actions()]
    assert "Copy Selector" in texts
    assert "Copy Path" not in texts

    copy_action = next(action for action in visible_menu.actions() if action.text() == "Copy Selector")
    assert copy_action.isEnabled()
    copy_action.trigger()
    assert QApplication.clipboard().text() == "$.a"

    root_menu = navbar.build_item_menu(navbar.items[0])
    root_copy = next(action for action in root_menu.actions() if action.text() == "Copy Selector")
    root_copy.trigger()
    assert QApplication.clipboard().text() == "$"


def test_navbar_copy_selector_on_hidden_item(qtbot):
    set_max_navbar_items(4)
    data = 1
    for _ in range(6):
        data = {"k": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 6))

    navbar = tab.view_state.navbar
    hidden_item = navbar._hidden_items[0]
    button = navbar._make_overflow_button(navbar._hidden_items)
    first_submenu = button.menu().actions()[0].menu()
    copy_action = next(action for action in first_submenu.actions() if action.text() == "Copy Selector")
    assert copy_action.isEnabled()
    copy_action.trigger()

    index = tab.view_controller.index_from_path(hidden_item.path)
    expected = selector_for_item(tab.model.get_item(index))
    assert QApplication.clipboard().text() == expected


def test_navbar_copy_selector_disabled_without_a_path(qtbot):
    tab = _make_tab(qtbot, {"a": 1}, show_root=False)
    _select(tab, 0)

    navbar = tab.view_state.navbar
    menu = navbar.build_item_menu(navbar.items[0])
    copy_action = next(action for action in menu.actions() if action.text() == "Copy Selector")
    assert not copy_action.isEnabled()


def test_navbar_keeps_active_item_visible_when_capped(qtbot):
    data = "leaf"
    for index in reversed(range(12)):
        data = {f"k{index}": data}
    tab = _make_tab(qtbot, data)
    _select(tab, *([0] * 12))

    navbar = tab.view_state.navbar
    navbar.set_active_depth(5)

    assert len(navbar.gaps) >= 2
    entries = navbar._visible_entries()
    visible_items = [entry for entry in entries if not isinstance(entry, list)]
    assert any(item.depth == 5 for item in visible_items)
    active = [button for button in navbar.findChildren(QToolButton) if button.property("navbarActive")]
    assert len(active) == 1
    assert active[0].text() == "k4"


def test_go_to_this_node_drops_child_suffix(qtbot):
    tab = _make_tab(qtbot, {"a": {"b": {"c": 1}}})
    _select(tab, 0, 0, 0)

    navbar = tab.view_state.navbar
    navbar.handle_action("goto", (0,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == (0,)
    assert tab.navigation.history.entries[-1].path == (0,)


def test_navbar_menu_lists_parent_node_actions(qtbot):
    tab = _make_tab(qtbot, {"alpha": {"b": 1}, "beta": {"c": 2}, "gamma": 3})
    _select(tab, 0, 0)

    navbar = tab.view_state.navbar
    menu = navbar.build_item_menu(navbar.items[1])
    texts = [action.text() for action in menu.actions()]

    assert texts == [
        "Go To This Node",
        "",
        "Go To Prev",
        "Go To Next (beta)",
        "Go To Sibling",
        "",
        "Go To Child",
        "",
        "Copy Selector",
    ]
    assert all(action.text() != "Copy Path" for action in menu.actions())
    assert menu.actions()[2].isEnabled() is False
    assert menu.actions()[3].isEnabled() is True
    assert menu.actions()[4].isEnabled() is True
    assert menu.actions()[6].isEnabled() is True


def test_navbar_menu_names_previous_and_next_siblings(qtbot):
    tab = _make_tab(qtbot, {"alpha": 1, "beta": 2, "gamma": 3})
    _select(tab, 1)

    navbar = tab.view_state.navbar
    menu = navbar.build_item_menu(navbar.items[1])
    texts = [action.text() for action in menu.actions()]

    assert "Go To Prev (alpha)" in texts
    assert "Go To Next (gamma)" in texts

    _select(tab, 2)
    end_menu = navbar.build_item_menu(navbar.items[1])
    end_texts = [action.text() for action in end_menu.actions()]
    assert "Go To Prev (beta)" in end_texts
    assert "Go To Next" in end_texts
    assert end_menu.actions()[3].isEnabled() is False


def test_navbar_menu_disables_child_for_scalars(qtbot):
    tab = _make_tab(qtbot, {"alpha": 1, "beta": 2})
    _select(tab, 0)

    navbar = tab.view_state.navbar
    menu = navbar.build_item_menu(navbar.items[-1])
    child = next(action for action in menu.actions() if action.text() == "Go To Child")
    assert not child.isEnabled()


def test_object_child_picker_filters_and_returns_selection(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta", "gamma"])
    qtbot.addWidget(dialog)
    dialog.show()
    dialog._filter_edit.setText("be")
    QApplication.processEvents()

    assert dialog.proxy.rowCount() == 1
    assert dialog.selected_name() == "beta"

    dialog.reject()
    assert dialog.result() == int(QDialog.DialogCode.Rejected)


def test_array_child_picker_constrains_range_and_preview(qtbot):
    dialog = ArrayChildPickerDialog(None, 5, label_for_index=lambda index: f"[{index}] value")
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.spin.setValue(3)
    QApplication.processEvents()

    assert dialog.selected_index() == 3
    assert "3" in dialog._preview.text()

    empty = ArrayChildPickerDialog(None, 0)
    qtbot.addWidget(empty)
    empty.show()
    QApplication.processEvents()
    assert empty.selected_index() is None
    assert not empty._buttons.button(QDialogButtonBox.StandardButton.Ok).isEnabled()
    assert "no children" in empty._preview.text().lower()


def test_object_child_picker_preselects_initial_name(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta", "gamma"], initial_selection="beta")
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.selected_name() == "beta"


def test_array_child_picker_preselects_initial_index(qtbot):
    dialog = ArrayChildPickerDialog(None, 5, initial_index=3)
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.selected_index() == 3


def test_array_child_picker_renders_zero_based_range_and_returns_zero_based(qtbot):
    seen: list[int] = []
    dialog = ArrayChildPickerDialog(
        None,
        3,
        label_for_index=lambda index: seen.append(index) or f"[{index}] child",
        initial_index=2,
        index_base=0,
    )
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.spin.minimum() == 0
    assert dialog.spin.maximum() == 2
    assert dialog.spin.value() == 2
    assert dialog.selected_index() == 2
    assert seen[-1] == 2


def test_array_child_picker_renders_one_based_range_and_returns_zero_based(qtbot):
    seen: list[int] = []
    dialog = ArrayChildPickerDialog(
        None,
        3,
        label_for_index=lambda index: seen.append(index) or f"[{index + 1}] child",
        index_base=1,
    )
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.spin.minimum() == 1
    assert dialog.spin.maximum() == 3
    assert dialog.spin.value() == 1
    assert dialog.selected_index() == 0
    assert seen[-1] == 0
    assert dialog._preview.text().startswith("Target: [1]")

    dialog.spin.setValue(3)
    QApplication.processEvents()
    assert dialog.selected_index() == 2
    assert seen[-1] == 2


def test_array_child_picker_one_based_preselects_initial_zero_based_index(qtbot):
    dialog = ArrayChildPickerDialog(None, 5, initial_index=3, index_base=1)
    qtbot.addWidget(dialog)
    dialog.show()
    QApplication.processEvents()

    assert dialog.spin.value() == 4
    assert dialog.selected_index() == 3


def test_array_child_picker_labels_its_field_with_the_display_base(qtbot):
    one_based = ArrayChildPickerDialog(None, 2, index_base=1)
    qtbot.addWidget(one_based)
    zero_based = ArrayChildPickerDialog(None, 2, index_base=0)
    qtbot.addWidget(zero_based)

    one_texts = [label.text() for label in one_based.findChildren(QLabel)]
    zero_texts = [label.text() for label in zero_based.findChildren(QLabel)]
    assert any("1-based" in text for text in one_texts)
    assert any("0-based" in text for text in zero_texts)


def test_go_to_child_object_uses_prompt(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"obj": {"a": 1, "b": 2}, "tail": 3})
    _select(tab, 0)
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_name",
        lambda parent, names, initial_selection=None: "b",
    )

    assert tab.navigation.go_to_child()
    assert tab.view_controller.current_path() == (0, 1)


def test_go_to_child_array_uses_index_prompt(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"arr": [10, 20, 30]})
    _select(tab, 0)
    monkeypatch.setattr(
        navigation_module,
        "prompt_child_index",
        lambda parent, count, label_for_index=None, initial_index=None, index_base=0: 2,
    )

    assert tab.navigation.go_to_child()
    assert tab.view_controller.current_path() == (0, 2)


def test_go_to_child_array_uses_the_configured_display_base(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"arr": [10, 20, 30]})
    _select(tab, 0)
    captured: dict[str, object] = {}

    def _prompt(parent, count, label_for_index=None, initial_index=None, index_base=0):
        captured["count"] = count
        captured["index_base"] = index_base
        captured["label0"] = label_for_index(0) if label_for_index is not None else None
        captured["label2"] = label_for_index(2) if label_for_index is not None else None
        return 0

    monkeypatch.setattr(navigation_module, "prompt_child_index", _prompt)

    set_array_index_base(1)
    assert tab.navigation.go_to_child()
    assert captured["count"] == 3
    assert captured["index_base"] == 1
    assert str(captured["label0"]).startswith("[1]")
    assert str(captured["label2"]).startswith("[3]")
    assert tab.view_controller.current_path() == (0, 0)

    set_array_index_base(0)
    _select(tab, 0)
    assert tab.navigation.go_to_child()
    assert captured["index_base"] == 0
    assert str(captured["label0"]).startswith("[0]")
    assert str(captured["label2"]).startswith("[2]")
    assert tab.view_controller.current_path() == (0, 0)


def test_go_to_child_leaf_reports_status(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": 1}, statuses=statuses)
    _select(tab, 0)

    assert tab.navigation.go_to_child() is False
    assert "No children" in statuses[-1]


def test_go_to_child_blocked_while_filtering(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"obj": {"a": 1}}, statuses=statuses)
    _select(tab, 0)
    tab.search_edit.setText("a")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    assert tab.navigation.go_to_child() is False
    assert "Clear filter to navigate" in statuses


def test_navbar_click_is_blocked_while_filtering(qtbot):
    statuses: list[str] = []
    tab = _make_tab(qtbot, {"a": {"b": 1}, "d": 2}, statuses=statuses)
    _select(tab, 0, 0)
    tab.search_edit.setText("b")
    tab.view_controller.apply_filter()
    QApplication.processEvents()

    before = tab.view_controller.current_path()
    tab.view_state.navbar.pathActivated.emit((0,))
    QApplication.processEvents()

    assert tab.view_controller.current_path() == before
    assert "Clear filter to navigate" in statuses


def test_object_child_picker_enter_accepts_first_filtered_match(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta", "gamma"])
    qtbot.addWidget(dialog)
    dialog.show()
    dialog._filter_edit.setText("ga")
    QApplication.processEvents()

    QTest.keyClick(dialog._filter_edit, Qt.Key.Key_Return)
    QApplication.processEvents()

    assert dialog.result() == int(QDialog.DialogCode.Accepted)
    assert dialog.selected_name() == "gamma"


def test_array_child_picker_enter_accepts_selected_index(qtbot):
    dialog = ArrayChildPickerDialog(None, 5)
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.spin.setValue(2)
    QApplication.processEvents()

    QTest.keyClick(dialog.spin, Qt.Key.Key_Return)
    QApplication.processEvents()

    assert dialog.result() == int(QDialog.DialogCode.Accepted)
    assert dialog.selected_index() == 2


def test_child_picker_escape_cancels(qtbot):
    dialog = ObjectChildPickerDialog(None, ["alpha", "beta"])
    qtbot.addWidget(dialog)
    dialog.show()
    QTest.keyClick(dialog, Qt.Key.Key_Escape)
    QApplication.processEvents()
    assert dialog.result() == int(QDialog.DialogCode.Rejected)

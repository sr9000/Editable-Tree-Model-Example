from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel
from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from documents.tab import JsonTab
from tree_actions.context_menu import show_context_menu
from tree_actions.field_case import (
    FIELD_CASE_GROUPS,
    FIELD_CASE_LABELS,
    FIELD_CASE_ORDER,
    conversion_is_lossy,
    convert_field_name,
)
from tree_actions.structure import switch_document_case, switch_selection_case
from undo.commands import _SwitchFieldCaseCmd


def _make_tab(qtbot, data, *, show_root: bool = False) -> JsonTab:
    tab = JsonTab(lambda *_: None, data=data, show_root=show_root)
    qtbot.addWidget(tab)
    tab.show()
    return tab


def _select_rows(tab: JsonTab, *paths: tuple[int, ...]) -> None:
    sm = tab.view.selectionModel()
    first, *rest = paths
    first_view = tab.view_controller.source_to_view(tab.view_controller.index_from_path(first))
    sm.select(first_view, QItemSelectionModel.SelectionFlag.ClearAndSelect)
    sm.setCurrentIndex(first_view, QItemSelectionModel.SelectionFlag.NoUpdate)
    for path in rest:
        sm.select(
            tab.view_controller.source_to_view(tab.view_controller.index_from_path(path)),
            QItemSelectionModel.SelectionFlag.Select,
        )


def _close_window(win: MainWindow) -> None:
    tab = win._current_tab()
    if tab is not None:
        tab.undo_stack.setClean()
    win.close()
    win.deleteLater()
    QApplication.processEvents()


def test_field_case_group_order_and_labels():
    assert FIELD_CASE_ORDER == (
        "snake_case",
        "SNAKE_CASE_UPPER",
        "kebab-case",
        "KEBAB-CASE-UPPER",
        "camelCase",
        "PascalCase",
        "words_lower",
        "words_sentence",
        "words_title",
        "words_upper",
    )
    assert [FIELD_CASE_LABELS[style] for style in FIELD_CASE_ORDER] == [
        "snake_case",
        "SNAKE_CASE_UPPER",
        "kebab-case",
        "KEBAB-CASE-UPPER",
        "camelCase",
        "PascalCase",
        "lowercase words",
        "Sentence case",
        "Title Case",
        "UPPERCASE WORDS",
    ]
    assert FIELD_CASE_ORDER == tuple(style for group in FIELD_CASE_GROUPS for style in group)


def test_convert_field_name_variants():
    assert convert_field_name("someHTTPField-id", "snake_case") == "some_http_field_id"
    assert convert_field_name("someHTTPField-id", "SNAKE_CASE_UPPER") == "SOME_HTTP_FIELD_ID"
    assert convert_field_name("someHTTPField-id", "kebab-case") == "some-http-field-id"
    assert convert_field_name("someHTTPField-id", "KEBAB-CASE-UPPER") == "SOME-HTTP-FIELD-ID"
    assert convert_field_name("some_http_field-id", "camelCase") == "someHttpFieldId"
    assert convert_field_name("some_http_field-id", "PascalCase") == "SomeHttpFieldId"
    assert convert_field_name("api.v1_field-name", "snake_case") == "api.v1_field_name"
    assert convert_field_name("api:v1_field-name", "kebab-case") == "api:v1-field-name"


def test_convert_field_name_preserves_non_standard_separators_per_segment():
    assert convert_field_name("many_words", "camelCase") == "manyWords"
    assert convert_field_name("manyWords", "kebab-case") == "many-words"

    assert convert_field_name("non_standard:approach", "PascalCase") == "NonStandard:Approach"
    assert convert_field_name("NonStandard:Approach", "kebab-case") == "non-standard:approach"

    assert convert_field_name("NonStandard.VeryLong.Approach", "camelCase") == "nonStandard.veryLong.approach"
    assert convert_field_name("nonStandard.veryLong.approach", "kebab-case") == "non-standard.very-long.approach"


def test_convert_field_name_supports_unicode_letters():
    assert convert_field_name("привет_мир", "camelCase") == "приветМир"
    assert convert_field_name("ПриветМир:ОченьДлинный.Путь", "snake_case") == "привет_мир:очень_длинный.путь"
    assert convert_field_name("очень_длинный:путь", "PascalCase") == "ОченьДлинный:Путь"


def test_convert_field_name_word_styles():
    assert convert_field_name("someHTTPField-id", "words_lower") == "some http field id"
    assert convert_field_name("someHTTPField-id", "words_sentence") == "Some http field id"
    assert convert_field_name("someHTTPField-id", "words_title") == "Some Http Field Id"
    assert convert_field_name("someHTTPField-id", "words_upper") == "SOME HTTP FIELD ID"


def test_convert_field_name_sentence_case_uses_whole_key_position():
    assert convert_field_name("api.v1_field-name", "words_sentence") == "Api.v1 field name"


def test_convert_field_name_title_case_across_dotted_segments():
    assert convert_field_name("api.v1_field-name", "words_title") == "Api.V1 Field Name"


def test_convert_field_name_sentence_case_with_leading_digit():
    assert convert_field_name("3d_model", "words_sentence") == "3d model"


def test_convert_field_name_title_case_capitalises_small_words():
    assert convert_field_name("state_of_the_art", "words_title") == "State Of The Art"


def test_convert_field_name_word_styles_preserve_non_standard_separators():
    assert convert_field_name("foo  bar", "words_lower") == "foo  bar"
    assert convert_field_name("api.v1_field-name", "words_lower") == "api.v1 field name"
    assert convert_field_name("api:v1_field-name", "words_upper") == "API:V1 FIELD NAME"


def test_convert_field_name_snake_pascal_snake_roundtrip_keeps_digits():
    original = "http2_server_v1"
    pascal = convert_field_name(original, "PascalCase")
    back = convert_field_name(pascal, "snake_case")
    assert pascal == "Http2ServerV1"
    assert back == original


def test_convert_field_name_camel_pascal_join_word_and_number():
    assert convert_field_name("level-1", "camelCase") == "level1"
    assert convert_field_name("level_1", "camelCase") == "level1"
    assert convert_field_name("level 1", "camelCase") == "level1"
    assert convert_field_name("level-1", "PascalCase") == "Level1"
    assert convert_field_name("some level 2", "camelCase") == "someLevel2"
    assert convert_field_name("some level 2", "PascalCase") == "SomeLevel2"


def test_convert_field_name_reverse_conversion_keeps_trailing_digits_attached():
    assert convert_field_name("someLevel2", "snake_case") == "some_level2"
    assert convert_field_name("someLevel2", "kebab-case") == "some-level2"


def test_convert_field_name_accepts_lossy_word_number_join():
    assert convert_field_name("x1 123", "camelCase") == "x1123"
    assert convert_field_name("x1123", "snake_case") == "x1123"


def test_conversion_is_lossy_detects_word_number_merges():
    assert conversion_is_lossy("level-1", "camelCase")
    assert conversion_is_lossy("some level 2", "camelCase")
    assert conversion_is_lossy("x1 123", "camelCase")
    assert conversion_is_lossy("x1 123", "PascalCase")
    assert not conversion_is_lossy("some_http_field", "camelCase")
    assert not conversion_is_lossy("http2Server", "kebab-case")
    assert not conversion_is_lossy("some level 2", "snake_case")


def test_switch_selection_case_non_recursive(qtbot):
    tab = _make_tab(qtbot, {"outerNode": {"innerKey": 1}, "tailValue": 2})
    _select_rows(tab, (0,))

    assert switch_selection_case(tab.view, "snake_case", recursive=False)
    assert tab.model.root_item.to_json() == {"outer_node": {"innerKey": 1}, "tailValue": 2}


def test_switch_selection_case_recursive(qtbot):
    tab = _make_tab(qtbot, {"outerNode": {"innerKey": 1}, "tailValue": 2})
    _select_rows(tab, (0,))

    assert switch_selection_case(tab.view, "snake_case", recursive=True)
    assert tab.model.root_item.to_json() == {"outer_node": {"inner_key": 1}, "tailValue": 2}


def test_switch_document_case_undo_redo_and_typed_command(qtbot):
    tab = _make_tab(qtbot, {"myKey": {"innerKey": 1}, "Another-Key": 2})
    before = tab.model.root_item.to_json()

    assert switch_document_case(tab.view, "PascalCase")
    after = tab.model.root_item.to_json()
    assert after == {"MyKey": {"InnerKey": 1}, "AnotherKey": 2}

    cmd = tab.undo_stack.command(tab.undo_stack.count() - 1)
    assert isinstance(cmd, _SwitchFieldCaseCmd)

    tab.undo_stack.undo()
    assert tab.model.root_item.to_json() == before
    tab.undo_stack.redo()
    assert tab.model.root_item.to_json() == after


def test_switch_document_case_rejects_name_collision(qtbot):
    tab = _make_tab(qtbot, {"myKey": 1, "my_key": 2})
    before = tab.model.root_item.to_json()
    count_before = tab.undo_stack.count()

    assert not switch_document_case(tab.view, "snake_case")
    assert tab.model.root_item.to_json() == before
    assert tab.undo_stack.count() == count_before


def test_context_menu_contains_switch_case_submenus(qtbot):
    tab = _make_tab(qtbot, {"obj": {"xKey": 1}, "tailValue": 3}, show_root=True)
    tab.view.expandAll()
    _select_rows(tab, (0, 0))

    nested = tab.view_controller.index_from_path((0, 0))
    position = tab.view.visualRect(tab.view_controller.source_to_view(nested)).center()
    menu = show_context_menu(tab.view, position, execute=False)

    top_titles = [action.text() for action in menu.actions() if action.text()]
    assert "Switch Case" in top_titles
    assert "Switch Case (Recursive)" in top_titles

    seen: dict[str, int] = {}

    def _collect(submenu):
        for action in submenu.actions():
            child = action.menu()
            if child is not None:
                _collect(child)
                continue
            text = action.text()
            if text:
                seen[text] = seen.get(text, 0) + 1

    _collect(menu)
    assert seen["snake_case"] == 2
    assert seen["SNAKE_CASE_UPPER"] == 2
    assert seen["kebab-case"] == 2
    assert seen["KEBAB-CASE-UPPER"] == 2
    assert seen["camelCase"] == 2
    assert seen["PascalCase"] == 2


def _menu_groups(menu) -> list[list[str]]:
    groups: list[list[str]] = [[]]
    for action in menu.actions():
        if action.isSeparator():
            groups.append([])
        elif action.text():
            groups[-1].append(action.text())
    return groups


def _expected_case_groups() -> list[list[str]]:
    return [[FIELD_CASE_LABELS[style] for style in group] for group in FIELD_CASE_GROUPS]


def _find_submenu(menu, title: str):
    for action in menu.actions():
        child = action.menu()
        if child is not None and action.text() == title:
            return child
    raise AssertionError(f"Submenu {title!r} not found")


def test_actions_menu_groups_switch_case_styles(qtbot):
    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        assert _menu_groups(win.switchCaseMenu) == _expected_case_groups()
    finally:
        _close_window(win)


def test_context_menu_groups_switch_case_styles(qtbot):
    tab = _make_tab(qtbot, {"obj": {"xKey": 1}, "tailValue": 3}, show_root=True)
    tab.view.expandAll()
    _select_rows(tab, (0, 0))

    nested = tab.view_controller.index_from_path((0, 0))
    position = tab.view.visualRect(tab.view_controller.source_to_view(nested)).center()
    menu = show_context_menu(tab.view, position, execute=False)

    expected = _expected_case_groups()
    assert _menu_groups(_find_submenu(menu, "Switch Case")) == expected
    assert _menu_groups(_find_submenu(menu, "Switch Case (Recursive)")) == expected


def test_switch_document_case_word_style_converts_every_object_key(qtbot):
    tab = _make_tab(qtbot, {"someHTTPField-id": {"innerKey": 1}, "tailList": [1, 2]})

    assert switch_document_case(tab.view, "words_title")
    assert tab.model.root_item.to_json() == {
        "Some Http Field Id": {"Inner Key": 1},
        "Tail List": [1, 2],
    }


def test_switch_selection_case_word_style_converts_only_selection(qtbot):
    tab = _make_tab(qtbot, {"outerNode": {"innerKey": 1}, "tailValue": 2})
    _select_rows(tab, (0,))

    assert switch_selection_case(tab.view, "words_sentence", recursive=False)
    assert tab.model.root_item.to_json() == {"Outer node": {"innerKey": 1}, "tailValue": 2}


def test_switch_selection_case_word_style_recursive_skips_array_elements(qtbot):
    tab = _make_tab(qtbot, {"outerObj": {"valueList": [1, 2]}, "tailKey": 3})
    _select_rows(tab, (0,))

    assert switch_selection_case(tab.view, "words_upper", recursive=True)
    assert tab.model.root_item.to_json() == {
        "OUTER OBJ": {"VALUE LIST": [1, 2]},
        "tailKey": 3,
    }


def test_convert_field_name_word_style_output_converts_back_to_identifier_styles():
    for source in (
        "some http field id",
        "Some http field id",
        "Some Http Field Id",
        "SOME HTTP FIELD ID",
    ):
        assert convert_field_name(source, "snake_case") == "some_http_field_id"
        assert convert_field_name(source, "SNAKE_CASE_UPPER") == "SOME_HTTP_FIELD_ID"
        assert convert_field_name(source, "kebab-case") == "some-http-field-id"
        assert convert_field_name(source, "KEBAB-CASE-UPPER") == "SOME-HTTP-FIELD-ID"
        assert convert_field_name(source, "camelCase") == "someHttpFieldId"
        assert convert_field_name(source, "PascalCase") == "SomeHttpFieldId"


def test_convert_field_name_identifier_styles_collapse_space_runs():
    assert convert_field_name("Some   http\tfield", "kebab-case") == "some-http-field"
    assert convert_field_name("Some   http\tfield", "camelCase") == "someHttpField"


def test_switch_document_case_round_trips_word_style_to_kebab(qtbot):
    tab = _make_tab(qtbot, {"someHTTPField-id": 1, "api.v1_field-name": 2})

    assert switch_document_case(tab.view, "words_sentence")
    assert tab.model.root_item.to_json() == {
        "Some http field id": 1,
        "Api.v1 field name": 2,
    }

    assert switch_document_case(tab.view, "kebab-case")
    assert tab.model.root_item.to_json() == {
        "some-http-field-id": 1,
        "api.v1-field-name": 2,
    }


def test_switch_document_case_word_style_rejects_name_collision(qtbot):
    tab = _make_tab(qtbot, {"foo_bar": 1, "foo bar": 2})
    before = tab.model.root_item.to_json()
    count_before = tab.undo_stack.count()

    assert not switch_document_case(tab.view, "words_lower")
    assert tab.model.root_item.to_json() == before
    assert tab.undo_stack.count() == count_before


def test_switch_document_case_word_style_undoes_as_one_step(qtbot):
    tab = _make_tab(qtbot, {"firstKey": 1, "secondKey": 2, "thirdKey": 3})
    before = tab.model.root_item.to_json()
    count_before = tab.undo_stack.count()

    assert switch_document_case(tab.view, "words_upper")
    assert tab.model.root_item.to_json() == {
        "FIRST KEY": 1,
        "SECOND KEY": 2,
        "THIRD KEY": 3,
    }
    assert tab.undo_stack.count() == count_before + 1

    tab.undo_stack.undo()
    assert tab.model.root_item.to_json() == before
    tab.undo_stack.redo()
    assert tab.model.root_item.to_json() == {
        "FIRST KEY": 1,
        "SECOND KEY": 2,
        "THIRD KEY": 3,
    }


def test_switch_document_case_word_style_noop_adds_no_undo_entry(qtbot):
    tab = _make_tab(qtbot, {"foo bar": 1, "baz": 2})
    count_before = tab.undo_stack.count()

    assert not switch_document_case(tab.view, "words_lower")
    assert tab.undo_stack.count() == count_before


def test_switch_document_case_reports_lossy_renames(qtbot):
    tab = _make_tab(qtbot, {"level-1": 1, "x1 123": 2, "plain_key": 3})
    before = tab.model.root_item.to_json()
    count_before = tab.undo_stack.count()

    result = switch_document_case(tab.view, "camelCase")

    assert result
    assert result.changed
    assert {rec["old_name"] for rec in result.lossy} == {"level-1", "x1 123"}
    assert tab.model.root_item.to_json() == {"level1": 1, "x1123": 2, "plainKey": 3}
    assert tab.undo_stack.count() == count_before + 1

    tab.undo_stack.undo()
    assert tab.model.root_item.to_json() == before


def test_switch_selection_case_recursive_aggregates_lossy_keys(qtbot):
    tab = _make_tab(qtbot, {"container": {"x1 123": 1, "some level 2": 2}})
    _select_rows(tab, (0,))

    result = switch_selection_case(tab.view, "camelCase", recursive=True)

    assert result
    assert len(result.lossy) == 2
    assert {rec["old_name"] for rec in result.lossy} == {"x1 123", "some level 2"}
    assert tab.model.root_item.to_json() == {"container": {"x1123": 1, "someLevel2": 2}}


def test_switch_document_case_reports_no_lossy_for_reversible_conversion(qtbot):
    tab = _make_tab(qtbot, {"some_http_field": 1})

    result = switch_document_case(tab.view, "camelCase")

    assert result
    assert result.lossy == ()
    assert tab.model.root_item.to_json() == {"someHttpField": 1}


def test_actions_menu_shows_one_lossy_warning_for_document(qtbot, monkeypatch):
    warnings: list[list[dict]] = []
    monkeypatch.setattr(
        "app.main_window.show_lossy_warning",
        lambda _parent, lossy: warnings.append(list(lossy)),
    )

    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        win._add_tab(data={"level-1": 1, "x1 123": 2})
        tab = win._current_tab()

        win._switch_case_actions["camelCase"].trigger()

        assert len(warnings) == 1
        assert {rec["old_name"] for rec in warnings[0]} == {"level-1", "x1 123"}
        assert tab.model.root_item.to_json() == {"level1": 1, "x1123": 2}
    finally:
        _close_window(win)


def test_actions_menu_does_not_warn_for_reversible_conversion(qtbot, monkeypatch):
    warnings: list[list[dict]] = []
    monkeypatch.setattr(
        "app.main_window.show_lossy_warning",
        lambda _parent, lossy: warnings.append(list(lossy)),
    )

    win = MainWindow(yaml_filename="")
    qtbot.addWidget(win)
    try:
        win._add_tab(data={"some_http_field": 1})
        tab = win._current_tab()

        win._switch_case_actions["camelCase"].trigger()

        assert warnings == []
        assert tab.model.root_item.to_json() == {"someHttpField": 1}
    finally:
        _close_window(win)


def _trigger_switch_case_action(tab: JsonTab, title: str, label: str) -> None:
    tab.view.expandAll()
    source = tab.view_controller.index_from_path((0,))
    position = tab.view.visualRect(tab.view_controller.source_to_view(source)).center()
    menu = show_context_menu(tab.view, position, execute=False)
    submenu = _find_submenu(menu, title)
    action = next(action for action in submenu.actions() if action.text() == label)
    action.trigger()


def test_context_menu_selection_shows_lossy_warning(qtbot, monkeypatch):
    warnings: list[list[dict]] = []
    monkeypatch.setattr(
        "tree_actions.context_menu.show_lossy_warning",
        lambda _parent, lossy: warnings.append(list(lossy)),
    )
    tab = _make_tab(qtbot, {"level-1": {"inner": 1}})
    _select_rows(tab, (0,))

    _trigger_switch_case_action(tab, "Switch Case", "camelCase")

    assert len(warnings) == 1
    assert [rec["old_name"] for rec in warnings[0]] == ["level-1"]
    assert tab.model.root_item.to_json() == {"level1": {"inner": 1}}


def test_context_menu_recursive_shows_one_warning_with_all_lossy_keys(qtbot, monkeypatch):
    warnings: list[list[dict]] = []
    monkeypatch.setattr(
        "tree_actions.context_menu.show_lossy_warning",
        lambda _parent, lossy: warnings.append(list(lossy)),
    )
    tab = _make_tab(qtbot, {"container": {"x1 123": 1, "some level 2": 2}})
    _select_rows(tab, (0,))

    _trigger_switch_case_action(tab, "Switch Case (Recursive)", "camelCase")

    assert len(warnings) == 1
    assert {rec["old_name"] for rec in warnings[0]} == {"x1 123", "some level 2"}
    assert tab.model.root_item.to_json() == {"container": {"x1123": 1, "someLevel2": 2}}

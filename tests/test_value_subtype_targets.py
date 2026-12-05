"""Catalog and mutation tests for derived value subtype targets."""

from __future__ import annotations

import pytest
from gmpy2 import mpq
from PySide6.QtCore import QItemSelectionModel, QModelIndex, Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from documents.tab import JsonTab
from tree.codecs.bytes_codec import decode_bytes, encode_bytes
from tree.formatting.value_view import format_value
from tree.item import JsonTreeItem
from tree.subtypes import classify_subtype, type_label
from tree.types import BinaryContent, BinaryEncoding, JsonType
from tree_actions.subtypes import SubmenuTarget, TargetOption, build_targets, family_for, new_value_for

_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
_LEAP_MONTHS = ["February  leap day" if name == "February" else name for name in _MONTHS]


def _item(value, *, json_type: JsonType | None = None) -> JsonTreeItem:
    item = JsonTreeItem(None, value, "row")
    if json_type is not None:
        item.json_type = json_type
        item.value = value
        item.explicit_type = True
    return item


def _labels(options) -> list[str]:
    return [option.label for option in options]


def _option(options, label: str, *, parent: str | None = None) -> TargetOption:
    matches = []
    for entry in options:
        if not isinstance(entry, TargetOption):
            continue
        if entry.label != label and entry.target.label != label:
            continue
        if parent is not None and entry.target.parent != parent:
            continue
        matches.append(entry)
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise AssertionError(f"missing target {label!r} (parent {parent!r}) in {_labels(options)}")
    raise AssertionError(f"ambiguous target {label!r} (parent {parent!r}) in {_labels(options)}")


def _submenu(options, label: str) -> SubmenuTarget:
    for entry in options:
        if isinstance(entry, SubmenuTarget) and entry.label == label:
            return entry
    raise AssertionError(f"missing submenu {label!r} in {_labels(options)}")


def _fraction_index(labels: list[str], glyph: str) -> int:
    for index, label in enumerate(labels):
        if label == glyph or label.startswith(f"{glyph}  "):
            return index
    raise AssertionError(f"missing fraction {glyph!r} in {labels}")


def _make_tab(qtbot, data, *, show_root: bool = False, statuses=None) -> JsonTab:
    if statuses is None:
        tab = JsonTab(lambda *_: None, data=data, show_root=show_root)
    else:
        tab = JsonTab(None, lambda message, _timeout=0: statuses.append(message), data=data, show_root=show_root)
    qtbot.addWidget(tab)
    tab.show()
    tab.view.expandAll()
    QApplication.processEvents()
    return tab


def _select(tab: JsonTab, *paths: tuple[int, ...]) -> None:
    sm = tab.view.selectionModel()
    first, *rest = paths
    source = tab.view_controller.index_from_path(first).siblingAtColumn(0)
    view = tab.view_controller.source_to_view(source)
    sm.setCurrentIndex(view, QItemSelectionModel.SelectionFlag.ClearAndSelect | QItemSelectionModel.SelectionFlag.Rows)
    for path in rest:
        source = tab.view_controller.index_from_path(path).siblingAtColumn(0)
        sm.select(
            tab.view_controller.source_to_view(source),
            QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows,
        )


def _row_index(tab: JsonTab, *path: int) -> QModelIndex:
    return tab.view_controller.index_from_path(path).siblingAtColumn(0)


def _item_at(tab: JsonTab, *path: int) -> JsonTreeItem:
    return tab.model.get_item(_row_index(tab, *path))


def _rows_for(tab: JsonTab, *paths: tuple[int, ...]) -> list[QModelIndex]:
    return [_row_index(tab, *path) for path in paths]


def _apply(tab: JsonTab, path: tuple[int, ...], label: str, *, parent: str | None = None) -> bool:
    rows = _rows_for(tab, path)
    options = tab.editing.subtypes.options_for_rows(rows)
    option = _option(options, label, parent=parent)
    assert option.enabled
    return tab.editing.subtypes.apply(option.target, rows)


def _pin_bytes(tab: JsonTab, path: tuple[int, ...], text: str) -> JsonTreeItem:
    row = _row_index(tab, *path)
    type_index = tab.model.index(row.row(), 1, row.parent())
    value_index = tab.model.index(row.row(), 2, row.parent())
    assert tab.model.setData(type_index, JsonType.BYTES, Qt.ItemDataRole.EditRole)
    assert tab.model.setData(value_index, text, Qt.ItemDataRole.EditRole)
    return tab.model.get_item(row)


# ---------------------------------------------------------------------------
# Pure catalog
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, ["Zero", "Null"]),
        (4, ["Zero", "Negate", "Null"]),
        (3.7, ["Zero", "Round", "Round negative", "Negate", "Null"]),
        ("x", ["Empty", "Null"]),
        (True, ["False", "Null"]),
        (None, ["Null"]),
        ("2024-06-18", ["1st", *_MONTHS, "Last day", *_LEAP_MONTHS, "Leap day", "Null"]),
        ("2023-06-18", ["1st", *_MONTHS, "Last day", *_MONTHS, "Null"]),
        ("14:37:12", ["Midnight", "Noon", "Zero sub-second", "Null"]),
    ],
)
def test_catalog_per_family(value, expected):
    assert _labels(build_targets([_item(value)])) == expected


def test_percent_catalog_has_inverse_zero_and_eighteen_fractions():
    options = build_targets([_item(mpq(33, 100))])
    labels = _labels(options)
    assert labels[:2] == ["Zero", "Inverse"]
    assert labels[-1] == "Null"
    assert len([label for label in labels if label[0].isdigit()]) == 18
    assert _fraction_index(labels, "1/10") < _fraction_index(labels, "1/2") < _fraction_index(labels, "7/8")


def test_fraction_presentation_marks_featured_bold_and_simple_annotations():
    options = build_targets([_item(mpq(1, 2))])
    featured = {option.label.split()[0]: option.target.bold for option in options if option.target.fraction}
    assert featured["1/10"] is True
    assert featured["1/9"] is True
    assert featured["1/8"] is False
    assert _option(options, "1/2  half").target.fraction is not None
    assert _option(options, "1/4  quarter").target.fraction is not None
    assert _option(options, "1/8  eighth").target.fraction is not None


def test_exact_close_and_no_percent_fraction_states():
    exact = build_targets([_item(mpq(1, 2))])
    assert _option(exact, "1/2  half").checked is True
    assert _option(exact, "1/3").checked is False

    close = build_targets([_item(mpq(33, 100))])
    close_option = _option(close, "1/3  percent ~1/3")
    assert close_option.checked is True
    assert close_option.annotation == "percent ~1/3"

    none = build_targets([_item(mpq(42, 100))])
    assert not any(option.checked for option in none if option.target.fraction)


def test_actions_are_not_checkable_but_state_targets_are():
    options = build_targets([_item(4)])
    assert _option(options, "Negate").checkable is False
    assert _option(options, "Zero").checkable is True
    assert _option(options, "Zero").checked is False

    float_options = build_targets([_item(3.7)])
    assert _option(float_options, "Round negative").checkable is False
    assert _option(float_options, "Round negative").checked is False


def test_zero_and_round_states_are_checked():
    zero = _option(build_targets([_item(0)]), "Zero")
    assert zero.checked is True
    rounded = _option(build_targets([_item(3.0)]), "Round")
    assert rounded.checked is True
    negative = _option(build_targets([_item(-3.0)]), "Round negative")
    assert negative.checkable is False
    assert negative.checked is False


def test_family_resolution():
    assert family_for(JsonType.INTEGER) == "integer"
    assert family_for(JsonType.FLOAT) == "float"
    assert family_for(JsonType.PERCENT) == "percent"
    assert family_for(JsonType.SECRET_TEXT) == "text"
    assert family_for(JsonType.DATE) == "date"
    assert family_for(JsonType.TIME) == "time"
    assert family_for(JsonType.DATETIMEZONE) == "datetime"
    assert family_for(JsonType.BYTES) == "bytes"
    assert family_for(JsonType.BOOLEAN) is None
    assert family_for(JsonType.INTEGER_CURRENCY) is None
    assert family_for(JsonType.RAW_FLOAT) is None
    assert family_for(JsonType.NULL) is None


def test_multi_select_shares_targets_only_within_one_family():
    assert _labels(build_targets([_item(1), _item(2)])) == ["Zero", "Negate", "Null"]
    assert _labels(build_targets([_item(1), _item("x")])) == ["Null"]
    assert _labels(build_targets([_item(mpq(1, 2)), _item(1)])) == ["Null"]


def test_checkmark_requires_full_agreement():
    options = build_targets([_item(0), _item(4)])
    assert _option(options, "Zero").checked is False
    assert _option(options, "Null").checked is False
    same = build_targets([_item(0), _item(0)])
    assert _option(same, "Zero").checked is True


def test_affix_numbers_are_excluded_entirely():
    currency = _item(5)
    currency.json_type = JsonType.INTEGER_CURRENCY
    assert build_targets([currency]) == ()


def test_multi_containers_offer_clear_but_not_null():
    array = _item([1])
    obj = _item({"a": 1})
    assert _labels(build_targets([array, obj])) == ["Clear"]
    assert _labels(build_targets([array, _item(1)])) == []


def test_clear_is_disabled_when_every_container_is_empty():
    clear = _option(build_targets([_item([])]), "Clear")
    assert clear.enabled is False
    mixed = build_targets([_item([]), _item({"a": 1})])
    assert _option(mixed, "Clear").enabled is True


def test_mixed_datetime_selection_shares_midnight():
    naive = _item("2024-06-01 12:00:00")
    zoned = _item("2024-06-01T12:00:00+05:30")
    utc = _item("2024-06-01T12:00:00Z")
    assert _labels(build_targets([naive, zoned, utc])) == ["Midnight", "Null"]


@pytest.mark.parametrize(
    "json_type,value,expected",
    [
        (JsonType.DATETIME, "2024-06-01 12:00:00", ["Midnight", "Null"]),
        (
            JsonType.DATETIMEZONE,
            "2024-06-01T12:00:00+05:30",
            ["Midnight", "UTC timezone", "Midnight UTC", "Null"],
        ),
        (JsonType.DATETIMEUTC, "2024-06-01T12:00:00Z", ["Midnight UTC", "Null"]),
    ],
)
def test_single_datetime_catalog(json_type, value, expected):
    assert _labels(build_targets([_item(value, json_type=json_type)])) == expected


def test_utc_timezone_target_keeps_a_utc_value_utc():
    zoned = _item("2024-06-01T12:34:56+05:30", json_type=JsonType.DATETIMEZONE)
    target = _option(build_targets([zoned]), "UTC timezone").target
    utc = _item("2024-06-01T12:34:56Z", json_type=JsonType.DATETIMEUTC)
    ok, value = new_value_for(target, utc)
    assert ok
    assert value == "2024-06-01T12:34:56Z"


def test_bytes_catalog_checks_current_facets():
    raw = b"\xfb\xff binary payload " * 20
    text = encode_bytes(raw, BinaryContent.ZLIB, BinaryEncoding.URLSAFE)
    item = _item(text, json_type=JsonType.BYTES)
    options = build_targets([item])
    assert _labels(options) == ["bytes", "zlib", "gzip", "base64", "urlsafe", "Null"]
    assert _option(options, "zlib").checked is True
    assert _option(options, "urlsafe").checked is True
    assert _option(options, "bytes").checked is False


def test_invalid_bytes_offer_only_raw_reencode_and_null():
    item = _item("hello", json_type=JsonType.BYTES)
    assert _labels(build_targets([item])) == ["Raw re-encode", "Null"]


def test_new_values_for_numeric_and_text_targets():
    assert new_value_for(_option(build_targets([_item(4)]), "Negate").target, _item(4)) == (True, -4)

    inverse = _option(build_targets([_item(mpq(1, 3))]), "Inverse").target
    ok, value = new_value_for(inverse, _item(mpq(1, 3)))
    assert ok and value == mpq(2, 3)

    negative = _option(build_targets([_item(3.7)]), "Round negative").target
    ok, value = new_value_for(negative, _item(3.7))
    assert ok and value == mpq(-3)

    fraction = _option(build_targets([_item(mpq(0))]), "1/3").target
    ok, value = new_value_for(fraction, _item(mpq(0)))
    assert ok and value == mpq(3333, 10000)


# ---------------------------------------------------------------------------
# Mutations and undo
# ---------------------------------------------------------------------------


def test_negate_single_row_and_undo(qtbot):
    tab = _make_tab(qtbot, {"a": 4})
    assert _apply(tab, (0,), "Negate")
    assert _item_at(tab, 0).value == -4
    tab.undo_stack.undo()
    assert _item_at(tab, 0).value == 4


def test_multi_row_action_is_one_undo_macro(qtbot):
    tab = _make_tab(qtbot, {"a": 1, "b": 2})
    rows = _rows_for(tab, (0,), (1,))
    options = tab.editing.subtypes.options_for_rows(rows)
    assert tab.editing.subtypes.apply(_option(options, "Negate").target, rows)
    assert _item_at(tab, 0).value == -1
    assert _item_at(tab, 1).value == -2
    assert tab.undo_stack.count() == 1
    tab.undo_stack.undo()
    assert _item_at(tab, 0).value == 1
    assert _item_at(tab, 1).value == 2


def test_null_mixed_leaves_is_one_undo_step(qtbot):
    tab = _make_tab(qtbot, {"i": 1, "s": "x"})
    rows = _rows_for(tab, (0,), (1,))
    options = tab.editing.subtypes.options_for_rows(rows)
    labels = _labels(options)
    assert labels == ["Null"]
    assert tab.editing.subtypes.apply(_option(options, "Null").target, rows)
    assert _item_at(tab, 0).json_type is JsonType.NULL
    assert _item_at(tab, 1).json_type is JsonType.NULL
    assert tab.undo_stack.count() == 1
    tab.undo_stack.undo()
    assert _item_at(tab, 0).to_json() == 1
    assert _item_at(tab, 1).to_json() == "x"


def test_null_container_confirmation_can_cancel(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"obj": {"a": 1}})
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.No)

    rows = _rows_for(tab, (0,))
    options = tab.editing.subtypes.options_for_rows(rows)
    assert not tab.editing.subtypes.apply(_option(options, "Null").target, rows)
    assert _item_at(tab, 0).to_json() == {"a": 1}
    assert tab.undo_stack.count() == 0


def test_null_container_with_children_and_undo(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"obj": {"a": 1}})
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.Yes)

    assert _apply(tab, (0,), "Null")
    assert _item_at(tab, 0).json_type is JsonType.NULL
    tab.undo_stack.undo()
    assert _item_at(tab, 0).to_json() == {"a": 1}


def test_clear_container_and_undo(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"arr": [1, 2], "obj": {"a": 1}})
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.Yes)

    assert _apply(tab, (0,), "Clear")
    assert _item_at(tab, 0).to_json() == []
    assert _item_at(tab, 0).json_type is JsonType.ARRAY
    tab.undo_stack.undo()
    assert _item_at(tab, 0).to_json() == [1, 2]

    assert _apply(tab, (1,), "Clear")
    assert _item_at(tab, 1).to_json() == {}
    tab.undo_stack.undo()
    assert _item_at(tab, 1).to_json() == {"a": 1}


def test_clear_multiple_containers_is_one_macro_and_skips_empty(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": [1], "b": [], "c": {"x": 1}})
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.Yes)

    rows = _rows_for(tab, (0,), (1,), (2,))
    options = tab.editing.subtypes.options_for_rows(rows)
    assert tab.editing.subtypes.apply(_option(options, "Clear").target, rows)
    assert _item_at(tab, 0).to_json() == []
    assert _item_at(tab, 1).to_json() == []
    assert _item_at(tab, 2).to_json() == {}
    assert tab.undo_stack.count() == 1
    tab.undo_stack.undo()
    assert _item_at(tab, 0).to_json() == [1]
    assert _item_at(tab, 2).to_json() == {"x": 1}


def test_clear_cancel_leaves_every_container_unchanged(qtbot, monkeypatch):
    tab = _make_tab(qtbot, {"a": [1], "b": [2]})
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.No)
    rows = _rows_for(tab, (0,), (1,))
    options = tab.editing.subtypes.options_for_rows(rows)
    assert not tab.editing.subtypes.apply(_option(options, "Clear").target, rows)
    assert _item_at(tab, 0).to_json() == [1]
    assert _item_at(tab, 1).to_json() == [2]
    assert tab.undo_stack.count() == 0


def test_percent_fraction_assignment_rounds_and_undoes(qtbot):
    tab = _make_tab(qtbot, {"p": mpq(1, 10)})
    assert _apply(tab, (0,), "1/3")
    assert _item_at(tab, 0).value == mpq(3333, 10000)
    assert format_value(_item_at(tab, 0).value, JsonType.PERCENT).text == "33.33%"
    tab.undo_stack.undo()
    assert _item_at(tab, 0).value == mpq(1, 10)


def test_percent_inverse(qtbot):
    tab = _make_tab(qtbot, {"p": mpq(33, 100)})
    assert _apply(tab, (0,), "Inverse")
    assert _item_at(tab, 0).value == mpq(67, 100)


def test_date_targets(qtbot):
    tab = _make_tab(qtbot, {"d": "2024-06-18"})
    assert _apply(tab, (0,), "June", parent="1st")
    assert _item_at(tab, 0).value == "2024-06-01"
    assert _apply(tab, (0,), "June", parent="Last day")
    assert _item_at(tab, 0).value == "2024-06-30"
    assert _apply(tab, (0,), "Leap day")
    assert _item_at(tab, 0).value == "2024-02-29"


def test_date_catalog_headers_own_twelve_month_leaves():
    options = build_targets([_item("2024-06-18")])
    first = _submenu(options, "1st")
    last = _submenu(options, "Last day")
    assert first.order == 10
    assert last.order == 30
    leaves = [entry for entry in options if isinstance(entry, TargetOption) and entry.target.parent]
    assert [entry.target.month for entry in leaves if entry.target.parent == "1st"] == list(range(1, 13))
    assert [entry.target.month for entry in leaves if entry.target.parent == "Last day"] == list(range(1, 13))


def test_menu_month_names_match_the_type_column_names():
    options = build_targets([_item("2024-06-01")])
    june = _option(options, "June", parent="1st")
    subtype = classify_subtype(JsonType.DATE, "2024-06-01")
    assert june.target.label == "June"
    assert type_label(subtype, JsonType.DATE, "2024-06-01") == "1st June date"


def test_month_targets_apply_and_undo(qtbot):
    tab = _make_tab(qtbot, {"d": "2024-03-18"})
    assert _apply(tab, (0,), "June", parent="1st")
    assert _item_at(tab, 0).value == "2024-06-01"
    tab.undo_stack.undo()
    assert _item_at(tab, 0).value == "2024-03-18"

    assert _apply(tab, (0,), "June", parent="Last day")
    assert _item_at(tab, 0).value == "2024-06-30"
    tab.undo_stack.undo()
    assert _item_at(tab, 0).value == "2024-03-18"


def test_last_day_of_february_and_leap_day_availability(qtbot):
    tab = _make_tab(qtbot, {"leap": "2024-02-10", "plain": "2023-02-10"})
    assert _apply(tab, (0,), "February", parent="Last day")
    assert _item_at(tab, 0).value == "2024-02-29"

    plain_options = tab.editing.subtypes.options_for_rows(_rows_for(tab, (1,)))
    assert "Leap day" not in _labels(plain_options)


def test_february_last_day_annotation_tracks_leap_years():
    leap = _option(build_targets([_item("2024-02-10")]), "February", parent="Last day")
    assert leap.annotation == "leap day"
    assert leap.label == "February  leap day"

    plain = _option(build_targets([_item("2023-02-10")]), "February", parent="Last day")
    assert plain.annotation is None
    assert plain.label == "February"

    mixed = build_targets([_item("2023-02-10"), _item("2024-02-10")])
    option = _option(mixed, "February", parent="Last day")
    assert option.annotation is None
    assert option.label == "February"
    assert "Leap day" not in _labels(mixed)


def test_leap_day_is_a_plain_action_and_last_day_february_is_checked(qtbot):
    tab = _make_tab(qtbot, {"d": "2024-02-29"})
    options = tab.editing.subtypes.options_for_rows(_rows_for(tab, (0,)))

    leap = _option(options, "Leap day")
    assert leap.checkable is False
    assert leap.checked is False

    february = _option(options, "February", parent="Last day")
    assert february.checked is True
    assert [option.label for option in options if isinstance(option, TargetOption) and option.checked] == [
        "February  leap day"
    ]


def test_month_targets_preserve_each_rows_year(qtbot):
    tab = _make_tab(qtbot, {"a": "2023-01-05", "b": "2024-08-09"})
    rows = _rows_for(tab, (0,), (1,))
    options = tab.editing.subtypes.options_for_rows(rows)
    assert tab.editing.subtypes.apply(_option(options, "June", parent="1st").target, rows)
    assert _item_at(tab, 0).value == "2023-06-01"
    assert _item_at(tab, 1).value == "2024-06-01"
    assert tab.undo_stack.count() == 1
    tab.undo_stack.undo()
    assert _item_at(tab, 0).value == "2023-01-05"
    assert _item_at(tab, 1).value == "2024-08-09"


def test_mixed_leap_years_resolve_february_per_row(qtbot):
    tab = _make_tab(qtbot, {"a": "2023-01-05", "b": "2024-08-09"})
    rows = _rows_for(tab, (0,), (1,))
    options = tab.editing.subtypes.options_for_rows(rows)
    february = _option(options, "February", parent="Last day")
    assert february.annotation is None
    assert "Leap day" not in _labels(options)

    assert tab.editing.subtypes.apply(february.target, rows)
    assert _item_at(tab, 0).value == "2023-02-28"
    assert _item_at(tab, 1).value == "2024-02-29"
    assert tab.undo_stack.count() == 1


def test_time_targets(qtbot):
    tab = _make_tab(qtbot, {"t": "14:37:12.5"})
    assert _apply(tab, (0,), "Zero sub-second")
    assert _item_at(tab, 0).value == "14:37:00.000000000"
    assert _apply(tab, (0,), "Midnight")
    assert _item_at(tab, 0).value == "00:00:00.000000000"
    assert _apply(tab, (0,), "Noon")
    assert _item_at(tab, 0).value == "12:00:00.000000000"


def test_datetime_wall_clock_targets(qtbot):
    tab = _make_tab(qtbot, {"dt": "2024-06-01T12:34:56+05:30", "utc": "2024-06-01T12:34:56Z"})
    assert _apply(tab, (0,), "UTC timezone")
    assert _item_at(tab, 0).value == "2024-06-01T12:34:56+00:00"
    assert _apply(tab, (0,), "Midnight UTC")
    assert _item_at(tab, 0).value == "2024-06-01T00:00:00+00:00"

    assert _apply(tab, (1,), "Midnight UTC")
    assert _item_at(tab, 1).value == "2024-06-01T00:00:00Z"


def test_bytes_content_change_preserves_decoded_bytes(qtbot):
    raw = b"decoded payload " * 20
    payload = encode_bytes(raw, BinaryContent.ZLIB, BinaryEncoding.BASE64)
    tab = _make_tab(qtbot, {"b": "placeholder"})
    item = _pin_bytes(tab, (0,), payload)
    assert item.json_type is JsonType.BYTES

    assert _apply(tab, (0,), "gzip")
    updated = _item_at(tab, 0).value
    assert decode_bytes(updated, BinaryContent.GZIP, BinaryEncoding.BASE64) == raw


def test_bytes_encoding_change_preserves_decoded_bytes(qtbot):
    raw = b"\xfb\xff binary payload " * 20
    payload = encode_bytes(raw, BinaryContent.BYTES, BinaryEncoding.BASE64)
    tab = _make_tab(qtbot, {"b": "placeholder"})
    _pin_bytes(tab, (0,), payload)

    assert _apply(tab, (0,), "urlsafe")
    updated = _item_at(tab, 0).value
    assert decode_bytes(updated, BinaryContent.BYTES, BinaryEncoding.URLSAFE) == raw


def test_bytes_raw_reencode_clears_invalid_state(qtbot):
    tab = _make_tab(qtbot, {"b": "placeholder"})
    item = _pin_bytes(tab, (0,), "hello")
    item.value = "hello"
    item.editable = True
    QApplication.processEvents()

    assert _apply(tab, (0,), "Raw re-encode")
    assert _item_at(tab, 0).value == "aGVsbG8="
    assert tab.editing.subtypes.options_for_rows(_rows_for(tab, (0,)))
    labels = _labels(tab.editing.subtypes.options_for_rows(_rows_for(tab, (0,))))
    assert "base64" in labels


def test_bytes_multi_content_change_is_one_undo_step(qtbot):
    raw_a = b"first payload " * 20
    raw_b = b"second payload " * 20
    tab = _make_tab(qtbot, {"a": "placeholder", "b": "placeholder"})
    _pin_bytes(tab, (0,), encode_bytes(raw_a, BinaryContent.ZLIB, BinaryEncoding.BASE64))
    _pin_bytes(tab, (1,), encode_bytes(raw_b, BinaryContent.ZLIB, BinaryEncoding.BASE64))

    rows = _rows_for(tab, (0,), (1,))
    options = tab.editing.subtypes.options_for_rows(rows)
    assert tab.editing.subtypes.apply(_option(options, "gzip").target, rows)
    assert decode_bytes(_item_at(tab, 0).value, BinaryContent.GZIP, BinaryEncoding.BASE64) == raw_a
    assert decode_bytes(_item_at(tab, 1).value, BinaryContent.GZIP, BinaryEncoding.BASE64) == raw_b
    assert tab.undo_stack.count() == 1
    tab.undo_stack.undo()
    assert decode_bytes(_item_at(tab, 0).value, BinaryContent.ZLIB, BinaryEncoding.BASE64) == raw_a

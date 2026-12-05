# Tasks

## 1. Date catalog and mutation logic

- [x] 1.1 Add `month: int | None = None` to `SubtypeTarget` and a `SubmenuTarget` data type (`id`, `label`, `group`, `order`) in `tree_actions/subtypes.py`; verify both import and construct in a quick Python check.
- [x] 1.2 Replace the flat `_DATE_FIRST` / `_DATE_LAST` targets with `1st` and `Last day` submenu headers plus twelve month leaves each, and set `Leap day` to `checkable=False`; verify the catalog test in `tests/test_value_subtype_targets.py` lists the new order for leap and non-leap years.
- [x] 1.3 Make `_date_result`, `_matches` and `new_value_for` month-aware through `target.month`, preserving each row's year; verify apply-and-undo tests for `1st -> June` and `Last day -> June`.
- [x] 1.4 Compute the `February  leap day` annotation only when every selected row's year is a leap year; verify all-leap, non-leap and mixed-year cases in `tests/test_value_subtype_targets.py`.
- [x] 1.5 Update the test lookup helper to select a leaf by parent and label (because `June` now appears twice) and verify existing date tests use the parent-qualified helper.

## 2. Type-column date subtypes

- [x] 2.1 Add a fixed `MONTH_NAMES` tuple, `ValueSubtype.DATE_FIRST`, `DATE_LAST` and `DATE_LEAP_DAY`, plus a `JsonType.DATE` branch in `classify_subtype` with leap-day precedence in `tree/subtypes.py`; verify classification cases in `tests/test_subtype_display_labels.py`.
- [x] 2.2 Format the labels in `type_label` as `1st <Month> date`, `<Month> last date` and `leap day date`; verify `2024-06-01`, `2024-06-30`, `2024-02-29`, `2023-02-28`, `2024-06-18`, `2024-01-01` and `2024-12-31`.
- [x] 2.3 Reuse `MONTH_NAMES` for the menu month labels in `tree_actions/subtypes.py`; verify a menu label and its Type-column label use the same month name.
- [x] 2.4 Verify the model Type cell shows the date label while the stored type stays `JsonType.DATE`; add a model-level assertion to `tests/test_subtype_display_labels.py`.
- [x] 2.5 Update the README `The Type cell names the derived interpretation` paragraph with the three date labels; verify the examples match `specs/value-subtypes/spec.md`.

## 3. Nested menu rendering

- [x] 3.1 Extend `SubtypeController.populate_menu` in `documents/states/editing/subtype_controller.py` to render `SubmenuTarget` headers as `QMenu` rows and route month leaves into them; verify `tests/test_value_subtype_menu.py` builds a date menu with `1st` and `Last day` submenus of twelve actions each.
- [x] 3.2 Keep one exclusive `QActionGroup` across the root menu and its submenus; verify `2024-06-01` checks `1st -> June`, and `2024-02-29` checks only `Last day -> February` while `Leap day` stays plain.
- [x] 3.3 Insert separators only between top-level groups and apply the `✔` fallback inside submenus; verify the fallback test and that no separator appears between month entries.
- [x] 3.4 Verify the right-click `Subtype` submenu nests identically and applies a month target to the whole selection in one undo step.
- [x] 3.5 Update the Date row in `README.md` to describe the month submenus, the leap-day annotation and the plain `Leap day` action; verify the table matches `specs/value-subtypes/spec.md`.

## 4. Gate and commit

- [x] 4.1 Run `QT_QPA_PLATFORM=offscreen pytest tests/test_value_subtype_targets.py tests/test_value_subtype_menu.py tests/test_subtype_display_labels.py -q` and verify every test passes.
- [x] 4.2 Run `timeout 1200 make gate` and verify lint, reflection/isolation checks and the full suite pass (2294 existing tests plus the new cases).
- [x] 4.3 Commit on a feature branch with a message referencing `date-family-month-subtypes`; verify with `git show --stat` that only the intended files changed.

## Workflow follow-up

- Run `openspec validate --change date-family-month-subtypes` before review.
- Archive the change with `openspec archive` after review and merge.

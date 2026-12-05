# Proposal

## Why

The date family's `1st` and `Last day` targets only act on the month already in
the value, and their labels never name that month. A user cannot move a date to
another month's boundary, cannot see that February's last day is the leap day
before choosing it, and cannot tell why `Leap day` appears in some years and not
others. Grouping month choices under `1st` and `Last day` makes the operation
explicit without making the top-level menu longer.

The Type column has the same blind spot: a month boundary or leap day still
reads the flat family label `date`, so the special shape is invisible unless the
value text is read.

## What Changes

- `1st` and `Last day` become submenus listing January through December.
  Choosing a month sets that month's first or last date while keeping the row's
  current year.
- The `Last day` submenu annotates `February` with `leap day` on leap years, so
  the special case is visible before selection.
- `Leap day` remains a top-level shortcut, but becomes a plain action that never
  carries a checked state. It stays available only when every selected row's
  year is a leap year.
- The Type column labels dates by shape: `1st <Month> date` for a month's first
  day, `<Month> last date` for its last date, and `leap day date` for
  29 February. `leap day date` takes precedence over `<Month> last date`. Other
  dates keep `date`.
- `Null` keeps its place at the end of the menu.

No datetime or time Type-column changes; no persistence, undo or JSON changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `value-subtypes`: the `Date targets` requirement gains month submenus, the
  February leap-day annotation and the plain-action `Leap day`; the `The subtype
  menu lists applicable targets` requirement drops the blanket "flat menu"
  wording so the date family can nest month entries. A new requirement adds DATE
  classifications and the `1st <Month> date`, `<Month> last date` and
  `leap day date` Type-column labels.

## Impact

- `tree_actions/subtypes.py`: month-indexed date targets, month-aware result and
  match logic, `Leap day` checkability, dynamic February annotation.
- `tree/subtypes.py`: DATE classification for first date, last date and leap day,
  plus their Type-column label formatting.
- `documents/states/editing/subtype_controller.py`: nested `QMenu` rendering and
  per-menu state indicators.
- `tree_actions/context_menu.py`: unchanged, because it renders the same options
  through `populate_menu`.
- `tests/test_value_subtype_targets.py`: date catalog expectations, parent-aware
  label lookup, leap annotation and 29 February state coverage.
- `tests/test_subtype_display_labels.py`: DATE Type-column label cases.
- `README.md`: the Date row of the target table and the Type-cell examples.
- No document format, undo or persistence changes.

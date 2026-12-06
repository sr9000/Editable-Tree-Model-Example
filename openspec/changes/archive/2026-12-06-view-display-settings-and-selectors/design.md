# Design

## Context

See `proposal.md` for motivation and the three delta specs for required
behaviour. The current implementation has these constraints:

- `documents/widgets/navbar.py` (renamed from `breadcrumb_bar.py`) owns the
  navbar. It currently keeps `_LEADING_SEGMENTS = 2` and
  `_TRAILING_SEGMENTS = 5` as module constants and builds a flat overflow menu
  whose entries only emit `pathActivated`. The per-item action menu is
  `build_item_menu()` (currently `build_segment_menu()`).
- The tree Name column is rendered through `JsonTreeModel.data()` ->
  `tree.model_roles.display_role_value()` -> `JsonTreeItem.data(0)`, which
  returns `#{row + 1}` for array children. Search and filtering read the same
  model `DisplayRole`, so a delegate-only fix would leave filtering on the old
  numbering.
- `documents/controllers/view.py:qualified_name()` produces the zero-based
  `$.a[0]` path used by validation messages. `app/validation_panel_model.py`
  has a second, escaped fallback formatter. Selectors must stay zero-based.
- Settings live in `state/` modules backed by `QSettings`. The base64 minimum
  already uses `edit_limits/binary_min_bytes`; moving its menu entry does not
  require a new key.
- `tree/` must not import `app/`, `documents/`, `editors/`, `delegates/`,
  `state/` or `validation/`. `tree/types.py` already reads `QSettings` directly
  for its own guard, but a per-paint settings read in the tree display path
  would be wasteful.
- The rename is part of this change. The existing `tree-navigation` requirement
  titles are renamed through `RENAMED` entries. OpenSpec requires a `MODIFIED`
  block to retain the current scenario headings, so two legacy scenario
  headings still contain the word `parent-nodes`; their bodies and all
  requirement descriptions use `navbar`.

## Goals / Non-Goals

**Goals**

- Remove `breadcrumb` from the widget's file, class, attribute, test and menu
  vocabulary; the element is the navbar.
- Keep the tree display path fast by making the index base a model value, not a
  `QSettings` read per painted cell.
- Reuse the existing item-menu builder for both visible and compacted navbar
  items, so the two surfaces cannot drift.
- Keep selectors, stored paths and child-picker input zero-based while allowing
  display numbering to change.
- Reuse the existing base64 settings key and accessors; move only the menu
  entry.
- Apply display preference changes to all open tabs without reloading.

**Non-Goals**

- No change to `qualified_name()` or schema-error selector formatting.
- No change to the array child picker's zero-based input range or preview.
- No per-tab display preferences; the settings are global.
- No Copy Path action; Copy Selector is a separate, zero-based selector.
- No change to document data, undo, serialization or base64 classification.

## Decisions

### Terminology: the widget is `NavBar`

Rename the widget and its members mechanically:

| Current | New |
|---|---|
| `documents/widgets/breadcrumb_bar.py` | `documents/widgets/navbar.py` |
| `BreadcrumbBar` | `NavBar` |
| `BreadcrumbSegment` | `NavBarItem` |
| `view_state.breadcrumb` | `view_state.navbar` |
| `_status_breadcrumb_stack` | `_status_navbar_stack` |
| `statusBreadcrumbStack` | `statusNavBarStack` |
| `breadcrumbHint` / `breadcrumbCurrent` / `breadcrumbActive` | `navbarHint` / `navbarCurrent` / `navbarActive` |
| `get_max_breadcrumb_items()` | `get_max_navbar_items()` |
| `view/max_breadcrumb_items` | `view/max_navbar_items` |
| `activate_breadcrumb_path()` | `activate_navbar_item()` |
| `_build_segments()` / `build_segment_menu()` / `segment_labels()` / `segments` | `_build_items()` / `build_item_menu()` / `item_labels()` / `items` |

The word `segment` may remain only where it means a segment of the document
path, not where it names the widget. The existing `tree-navigation` requirement
titles are renamed in the delta; the main spec adopts the new names at archive.

*Alternative considered:* keep the class name and rename only user-facing text.
Rejected: the request is to name the element navbar in prose and code, and a
split vocabulary would keep the old name in every import and test.

### 1. Store the new preferences in `state/display_preferences.py`

Create `state/display_preferences.py` with:

- `view/array_index_base`, default `1`, coerced to `0` or `1`;
- `view/max_navbar_items`, default `7`, coerced to at least `3`.

Use the same `_coerce_*` style already used by `state/edit_limits.py`. Leave
`edit_limits/binary_min_bytes` and its accessors in `state/edit_limits.py`;
only the QAction moves.

*Alternative considered:* move the base64 key to a new namespace. Rejected:
it silently drops every user's saved value for a cosmetic menu move.

*Alternative considered:* store all three in one new module. Rejected: the
base64 key is already established and its accessors are used by type
inference; moving it creates churn without benefit.

### 2. Add a dedicated `ViewSettingsPresenter`

Create `app/view_settings.py` with `ViewSettingsPresenter`. It owns a
`Display Options` `QMenu` inserted into `viewMenu` after the zoom actions and
before the monospace/font section.

The menu contains:

```
Display Options
  Base64 inference minimum bytes... (N B)
  Max navigation items... (7)
  Array indices
    0-based
    1-based (checked by default)
```

The presenter owns the `QActionGroup` for the two index choices and uses
`QInputDialog.getInt` for the navigation limit, matching the existing edit
limit prompts. Remove the base64 action and its setter from
`AppSettingsPresenter`; that presenter keeps the four edit-warning limits.

*Alternative considered:* leave the base64 action in `AppSettingsPresenter`
and insert it into `viewMenu`. Rejected: one presenter would own actions in
two menus with different lifetimes and refresh paths.

### 3. Array index base lives on `JsonTreeModel`

Add `array_index_base` to `JsonTreeModel`, default `1`. Pass it through
`display_role_value(item, column, is_root_item, array_index_base=1)`; for
column 0 array children return `#{item.row() + array_index_base - 1}`. Leave
`JsonTreeItem.data(0)` returning `#{row + 1}` for direct-item compatibility;
the model is the single display path used by the view, proxy filter and tests.

`documents` bootstrap sets the model's base from
`state/display_preferences.py` when a tab is created. On a preference change,
`MainWindow` iterates open tabs, sets the new base, repaints the tree viewport
and re-runs the filter if one is active.

*Alternative considered:* format in `NameDelegate`. Rejected: search and
filtering consume the model `DisplayRole`, so the tree and filtering would
disagree.

*Alternative considered:* read `QSettings` inside `tree/model_roles.py`.
Rejected: a settings read per cell paint is unnecessary, and the value must
change live without a reload.

### 4. Navbar labels read the same base

`NavBar._build_items()` and
`JsonTabNavigationController._label_for_path()` read
`get_array_index_base()` when an item or sibling label represents an array
child. The display value is `row + base - 1`, so `[0]` becomes `[1]` when the
base is `1`. `qualified_name()` and the validation panel are untouched.

The default stays `1` to preserve the tree Name column's existing numbering.
The visible consequence is that the navbar changes from `[0]` to `[1]` for
users who never touch the setting; the `0-based` choice restores the previous
navbar numbering.

### 5. Compaction uses a dynamic total limit

Keep the existing first-two/tail shape but derive the tail from the setting:

```
limit = get_max_navbar_items()
if len(items) <= limit: show all
else:
    leading = first 2
    trailing = last (limit - 2)
    visible = leading + trailing
    if active depth is hidden: add it
```

Because the limit has a minimum of `3`, the trailing group always includes the
current item. Adding an active hidden item can exceed the limit by one; this
preserves the existing "active parent always visible" rule.

*Alternative considered:* two independent settings for leading and trailing
counts. Rejected: one "max navigation items" value matches the user-facing
request and avoids a second control.

### 6. Overflow becomes nested action menus

`_make_overflow_button()` creates one submenu per hidden navbar item:

```
...
  +- [hidden item label] >
        Go To This Node
        ---
        Go To Prev (name)
        Go To Next (name)
        Go To Sibling
        ---
        Go To Child
        ---
        Copy Selector
```

Each submenu is `build_item_menu(item)`, so visible and compacted items share
one action list, shortcut labels, enabled states and selector copy. The
overflow button's tooltip still reports the hidden count. Clicking a hidden
item is now one level deeper, but preserves access to Go To This Node and all
sibling/child operations.

*Alternative considered:* keep the flat jump list and append the actions for
the current item only. Rejected: it does not give actions to the compacted
items the request names.

### 7. Canonical selectors live in a pure `tree/selector.py` helper

Add a pure function `selector_for_item(item)` that walks the item's parent
chain and builds:

- `$` for the root;
- `.name` when the key is an identifier;
- `["escaped"]` otherwise, escaping `\` and `"`;
- `[row]` when the parent is an array, always using the zero-based `row`.

The helper has no Qt or state dependency, so it is safe for `tree/` isolation
and can be reused by `tree_actions` and `documents` (both may import `tree`).

For the tree context menu, collect `selected_source_rows()`, resolve each row's
item, sort by `_index_path`, join one selector per line and set plain text on
the clipboard. For a navbar item, resolve `item_at(tab, path)` and copy the
same helper's result.

*Alternative considered:* reuse `qualified_name()`. Rejected: it always emits
`.name` even for names containing spaces or quotes, so it is not canonical, and
it would couple the selector action to view state.

*Alternative considered:* parse `ValidationIssue.instance_path`. Rejected:
the action starts from a tree item, not a validation issue, and rebuilding
`root_data()` is unnecessary.

### 8. Refresh path

Add `JsonTab.refresh_display_preferences()` (or an equivalent controller
method) that:

1. sets `model.array_index_base`;
2. repaints `view.viewport()`;
3. re-runs the proxy filter when filter text is present;
4. calls `view_state.navbar.refresh_from_current()`.

`ViewSettingsPresenter` calls `MainWindow._apply_display_preferences()` for the
navigation limit and index base. The base64 minimum does not trigger a refresh;
it is read by the next inference attempt.

## Risks / Trade-offs

- **Rename churn.** The navbar rename touches imports, Qt object/property names,
  tests and status-stack wiring. Mitigation: do the mechanical rename as its own
  first task group and verify with a repository-wide `grep` before feature work.
- **Legacy scenario headings.** OpenSpec requires `MODIFIED` blocks to retain
  the current scenario headings, so two headings still contain `parent-nodes`.
  Mitigation: the requirement titles and descriptions use navbar; a later
  change can replace those requirements wholesale if the headings must change.
- **Default `1-based` changes the navbar for existing users.** The tree already
  showed `#1`; making the navbar match changes `[0]` to `[1]`. Mitigation: the
  setting is one click away and the README documents it.
- **Active item can exceed the configured limit by one.** This is inherited
  from the current "active always visible" rule. Mitigation: keep the rule; a
  temporarily longer navbar is preferable to hiding the active parent.
- **Filtered views and the index base.** Changing the base while a filter is
  active could leave a stale filter result. Mitigation: re-run
  `invalidateFilter()`/`apply_filter()` from the refresh method.
- **QSettings test pollution.** New keys must be cleared in tests. Mitigation:
  remove `view/array_index_base` and `view/max_navbar_items` in the same
  fixtures that clear `edit_limits`.
- **Tree isolation.** The new selector helper must stay pure and must not import
  `state/`; the model receives the base as a value. Mitigation: add tests and
  run `make check-tree-isolation`.
- **Base64 key remains under `edit_limits/`.** The namespace no longer matches
  its menu, but avoids migration. Mitigation: comment the key at its accessor.

## Migration Plan

No data migration is required. The two new settings are additive; the base64
key is unchanged. Existing documents, undo history and saved files are
untouched. Rollback removes the menu entries and leaves the persisted keys
inert.

## Open Questions

None. The default base (`1-based`) and the nested overflow shape are fixed by
the proposal and specs.

# Proposal

## Why

The status-bar navbar compacts deep paths into a flat `...` jump list, so a
hidden item loses the navigation actions that every visible item has. The
navbar also has no way to choose how many items stay visible, and array indices
are numbered differently in the two main surfaces: the tree Name column shows
`#2` while the navbar shows `[1]`. Two controls that shape this behaviour are
either buried under edit warnings (the base64 inference minimum) or hardcoded
(the navigation-item limit). Finally, there is no way to copy a node's
canonical data selector from either the tree or the navbar.

## What Changes

- **Navbar overflow becomes actionable.** Each hidden middle item in the `...`
  menu becomes a nested submenu carrying the same actions as a visible item:
  Go To This Node, Prev, Next, Sibling, Child and Copy Selector. Copy Path
  remains absent.
- **New `Max navigation items` preference** (default `7`, minimum `3`) sets the
  total number of navbar items shown before the middle is compacted. The first
  two items and the tail are kept, and the active parent item always stays
  visible.
- **New array index display preference** (`0-based` or `1-based`, default
  `1-based`) applies to the tree Name column and the navbar, including the
  Prev/Next labels in an item menu. Paths, selectors and the go-to-child input
  stay zero-based.
- **New View > Display Options submenu** containing:
  - `Base64 inference minimum bytes...`, moved out of
    File > Edit Warning Limits;
  - `Max navigation items...`;
  - an exclusive `Array indices` choice between `0-based` and `1-based`.
  Changes persist and apply to open tabs immediately.
- **New Copy Selector action** in the tree context menu and in every navbar
  item menu. It copies the canonical zero-based selector (`$`, `.key`,
  `["odd key"]`, `[0]`) regardless of the display preference. A multi-row tree
  selection copies one selector per line.
- **Rename the widget and its vocabulary to navbar** in prose and code:
  `breadcrumb_bar.py` becomes `navbar.py`, `BreadcrumbBar` becomes `NavBar`,
  `BreadcrumbSegment` becomes `NavBarItem`, and the status-bar wiring follows.
- No document-format, undo, inference-rule or selector-semantics changes.

## Capabilities

### New Capabilities

- `display-preferences`: the View > Display Options menu, persistence of the
  navigation-item limit and array index display base, and how changes reach
  open tabs.
- `node-selectors`: the canonical zero-based selector format and the Copy
  Selector actions on the tree and navbar.

### Modified Capabilities

- `tree-navigation`: the navbar uses the configured visible-item limit, exposes
  the full per-item action set for hidden items through nested overflow menus,
  adds Copy Selector while still excluding Copy Path, and adopts the navbar
  name in its requirement titles.

## Impact

- `documents/widgets/navbar.py` (renamed from `breadcrumb_bar.py`) — `NavBar`
  and `NavBarItem`, configured compaction limit, index display base, nested
  overflow action menus and Copy Selector.
- `documents/states/view_state.py`, `documents/composition/setup.py` — the
  `view_state.navbar` field and widget construction.
- `documents/controllers/navigation.py` — navbar item menu labels honour the
  index display base; Copy Selector action dispatch; navbar activation method
  names.
- `documents/controllers/view.py` — `qualified_name` stays zero-based; no
  selector change.
- `tree/model.py`, `tree/model_roles.py`, `tree/item.py` — array index display
  base for the tree Name column, with model-level `dataChanged` on change.
- `app/view_settings.py` (new), `app/app_settings.py`, `app/main_window.py`,
  `app/main_window_actions.py`, `app/tab_lifecycle.py` — Display Options
  presenter, status-stack rename and live refresh.
- `state/display_preferences.py` (new), `state/edit_limits.py` — persisted
  settings; the existing `edit_limits/binary_min_bytes` key is reused so there
  is no migration.
- `tree/selector.py` (new) and `tree_actions/context_menu.py` — canonical
  selector formatting and Copy Selector wiring.
- Tests covering the navbar rename, View menu placement, persistence, index
  display, compaction, nested overflow actions, selector formatting and copy
  behaviour.
- `README.md` — document the Display Options menu and the array index setting.
- No changes to file formats, document data, undo or base64 classification
  rules; only the control's menu location moves.

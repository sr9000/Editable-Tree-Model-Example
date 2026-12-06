# Proposal

## Why

The navigation surface is inconsistent. The array child picker ignores the configured 0/1 display base and always presents zero-based indices, so it disagrees with the tree and navbar even though it asks the user to choose an array position. The tree context menu lacks the Go to Sibling picker that the navbar already offers, there is no way to jump directly to a node by its selector, and the two navigation menus mix row-local jumps with document-wide actions in an order that obscures the logical groups.

## What Changes

- Make the array child picker honor the configured 0/1 display base: the label, spin range, default value, and target preview all use the display base, while the returned index and every stored path remain zero-based.
- Add a **Go to Sibling** action to the tree context menu and the application Navigation menu. It opens the existing parent child-picker, preselected to the current node, and is bound to `Alt+G` when the tree has focus.
- Add a global **Go to Selector…** command bound to `Ctrl+G`, available from the application Navigation menu whenever a tab is open. It accepts a canonical zero-based selector (`$.a[0].b`), resolves it against the current tab, reveals the node, and clears an active filter. Invalid selectors produce an inline error and leave the dialog open.
- Reorder the menus into explicit groups:
  - Application Navigation menu: `Back`, `Forward`, `Go to Selector…`; then `Go to Parent`, `Go to Child`; then `Go to Sibling`, `Previous Sibling`, `Next Sibling`, `First Sibling`, `Last Sibling`; then `Up 10 Rows`, `Down 10 Rows`.
  - Tree context Navigation submenu: row-local jumps only — `Go to Parent`, `Go to Child`; then `Go to Sibling`, `Previous Sibling`, `Next Sibling`, `First Sibling`, `Last Sibling`. `Up 10 Rows`, `Down 10 Rows`, `Back`, and `Forward` are removed from this submenu and remain available in the application menu and by shortcut.
- Update the affected specs, tests, and user documentation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `display-preferences`: the array child picker input and preview follow the configured display base instead of staying zero-based.
- `tree-navigation`: Go to Sibling and Go to Selector actions, menu grouping and order, `Alt+G` / `Ctrl+G` bindings, selector jump behavior, and the reduced scope of the tree context Navigation submenu.
- `node-selectors`: add the read side of selectors — Go to Selector parses canonical selectors and resolves them to nodes.

## Impact

- `documents/widgets/child_picker.py` — base-aware array picker.
- `documents/controllers/navigation.py` — base-aware preview, `go_to_sibling()`, `go_to_selector()` / prompt flow, `Alt+G` event handling.
- `documents/widgets/selector_goto.py` — new selector dialog.
- `tree/selector.py` — selector parser, resolver, and error type.
- `tree_actions/context_menu.py` — Go to Sibling entry and reduced Navigation submenu.
- `ui/mainwindow.py`, `app/main_window.py`, `app/main_window_actions.py` — `Go to Sibling` and `Go to Selector…` actions, `Ctrl+G`, menu order.
- `README.md` — navigation shortcuts and menu behavior.
- Tests under `tests/` for selectors, pickers, navigation, context menus, and window actions.

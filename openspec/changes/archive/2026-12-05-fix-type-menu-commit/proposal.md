# Proposal

## Why

Choosing a type from the type-menu popup with the mouse leaves the row unchanged and the view stuck in editing state, and cancelling the RGB/RGBA color picker can leave the window unresponsive. The type menu is therefore unreliable for every type, and the RGB path appears broken even though the underlying type change and color commit work when driven by `Enter`.

## What Changes

- Make the type-menu combo commit on item activation, whether the item is chosen with the mouse or confirmed with `Enter`, then close the editor and return the view to `NoState`.
- Ensure choosing RGB or RGBA commits the type before the color picker opens, retain the picker for its lifetime, and restore focus and input to the tree after accept or cancel.
- Add regression tests for mouse selection, `Enter` selection, colour accept, colour cancel, and keyboard navigation after cancel.
- No new types, menu contents, data formats, or user-visible type-model changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `tree-type-actions`: choosing a type from the basic or full menu commits it, and cancelling the RGB/RGBA colour picker leaves the tree responsive with the committed type intact.

## Impact

- `delegates/type_delegate.py` — combo activation commit and editor lifecycle.
- `documents/states/editing/inline_edit_controller.py` — post-commit value-editor reopening and colour-picker launch.
- `editors/factory.py`, `editors/windowed/color_dialog.py` — colour-picker lifetime and focus restoration.
- `tests/test_tree_type_actions.py` — regression coverage for mouse and keyboard selection.
- No changes to file formats, persisted state, or external APIs.

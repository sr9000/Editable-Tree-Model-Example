# Tasks

## 1. Reproduce and pin the failure

- [x] 1.1 Add an offscreen regression test that opens the type menu, mouse-activates an entry in the combo popup, and asserts the row's type changes and the view leaves `EditingState`; verify it fails before the fix and passes after it
- [x] 1.2 Add an `Enter` activation test for the same menu and assert the type commits and the view leaves `EditingState`; verify it fails before the fix and passes after it
- [x] 1.3 Add a dismissal test that presses `Esc` without choosing and asserts the type and value are unchanged; verify it passes

## 2. Commit on activation

- [x] 2.1 Connect the type combo's `activated` signal to a helper that emits `commitData` and `closeEditor` with `NoHint`; verify the mouse-activation test from 1.1 passes
- [x] 2.2 Add a per-editor committed guard so activation plus focus-out cannot produce a second commit; verify the undo stack contains one type-change command per selection
- [x] 2.3 Confirm the basic, full and type-cell context-menu entry paths all use the same commit behavior; verify the existing type-menu tests and the new activation test pass

## 3. RGB/RGBA colour picker lifetime

- [x] 3.1 Retain the `ColorPickerDialog` for its lifetime, clear the reference on `finished`, and commit `colorSelected` to the persistent value index; verify the accept test stores the chosen colour
- [x] 3.2 Restore focus and input to the tree on reject or window close, and leave the committed type/value unchanged; verify the cancel test and a post-cancel navigation-key test pass
- [x] 3.3 Verify the picker cannot leave the view in `EditingState` and that opening it after a mouse-selected RGB type works; add the regression assertion if not already covered

## 4. Integration and gate

- [x] 4.1 Run the targeted type-menu and RGB tests together and verify they pass on Python 3.14 with `QT_QPA_PLATFORM=offscreen`
- [x] 4.2 Run `timeout 1200 make gate` and verify lint, reflection checks and the full suite pass
- [x] 4.3 Update the type-menu test documentation or comments only where the new interaction is not obvious; verify no stale "clicking does not commit" note remains

## Workflow follow-up

- Archive the change after review and a green gate.
- Verify the archived change and updated `tree-type-actions` spec.

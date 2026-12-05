# Design

## Context

The type menu is a `QComboBox` created by `JsonTypeDelegate` as a cell editor. Qt commits an item-delegate editor on `Enter` or focus-out; clicking an entry inside the combo popup changes the combo's current item and closes the popup, but does not by itself emit a commit. The view therefore stays in `EditingState` and the row keeps its old type. For RGB/RGBA the delegate opens a `ColorPickerDialog` from the value-editor path, and the dialog is launched without an explicit owning reference.

See `proposal.md` for motivation and `specs/tree-type-actions/spec.md` for the required behavior.

## Goals / Non-Goals

**Goals:**

- Commit on entry activation for both mouse and keyboard.
- Close the editor and return the view to `NoState` after every committed or dismissed choice.
- Make the RGB/RGBA picker lifetime deterministic and restore focus after accept or cancel.
- Cover both paths with regression tests.

**Non-Goals:**

- Changing the type menu contents, the type model, or the colour storage format.
- Redesigning the value-editor lifecycle or the colour picker UI.
- Adding a new capability or a new persisted state.

## Decisions

### Commit from the combo activation signal

Connect the type combo's `activated` signal to a helper that emits `commitData` and `closeEditor` with `NoHint`. `activated` is emitted only for user selection, so programmatic index changes and initial population cannot cause a commit.

Alternatives considered:

- **Rely on focus-out.** Mouse users click an entry and then often move to another cell; focus-out is delayed and the colour dialog can steal focus first, which is the observed failure mode.
- **Subclass `QComboBox`.** More code for the same behavior.
- **Call `setModelData` directly from the popup.** It bypasses the view's editor lifecycle and leaves the view state inconsistent.

### Guard against a double commit

Qt may also close the editor by focus-out after activation. Guard with a per-editor `_committed` flag (or disconnect the activation connection before emitting). The commit is idempotent in the model, but a second commit would create an unnecessary undo command, so the guard is required.

### Keep the colour dialog owned, plain, and deferred to the next event turn

Retain the dialog on the delegate (or a small owning container), open it with `open()`, and clear the reference on `finished`. The existing `on_type_changed` path already defers `reopen_value_editor` with `QTimer.singleShot(0, ...)`; keep that deferral so the type commit finishes before the picker is created.

On `colorSelected`, commit the colour to the persistent value index. On reject or window close, restore focus to the tree view and leave the committed type/value as they were when the picker opened. Pass the item's current colour as the picker's initial colour; for RGBA, enable the alpha channel before applying that colour so the existing alpha is preserved.

Do **not** subclass `QColorDialog`. In PySide6 6.11 on Wayland a Python subclass leaves the window-modal blocker in the application's modal stack after `accept()` or `reject()`: the dialog hides, but `QApplication.activeModalWidget()` still returns it and the parent window never gets input back. A plain `QColorDialog` instance with the same signal wiring releases the blocker. The editor factory therefore creates a plain dialog and keeps the focus-restore handler outside the class. This also avoids the Qt widget-dialog path resetting the constructed initial colour to white. The colour is applied before `open()` and re-applied on the first show, so the platform-native picker's visible selection and returned value both start from the item's value; the picker's remembered custom colours are not the current value.

Alternatives considered:

- **Fire-and-forget `Dialog(...).open()`.** Relies on parent ownership to keep the C++ object alive and gives no place to clear state or restore focus.
- **Modal `exec()`.** Blocks the tree and makes cancel/focus behavior harder to test.

### Test the interaction, not only the commit call

The existing tests exercise `setModelData` directly, which is why the popup path was never covered. Add tests that open the menu, drive the actual popup activation, and assert:

- the row's type changed;
- the view left `EditingState`;
- a following navigation key moves the current row;
- colour accept commits the value;
- colour cancel keeps the value and leaves navigation working.

An offscreen `QApplication` plus `QTest` is sufficient; the visible-state and focus assertions are deterministic even when the platform plugin reports only partial focus support.

## Risks / Trade-offs

- **[Double commit]** → Use a per-editor committed flag and reset it in `destroyEditor`.
- **[Dialog lifetime]** → Hold an explicit reference and clear it on `finished`; verify that cancel releases modality.
- **[Platform focus differences]** → Assert view state and widget focus where available; keep behavior tests independent of window-manager focus.
- **[Regression in Enter flow]** → Keep an Enter-path test alongside the new mouse-path test.

## Migration Plan

1. Land this change before `value-subtypes`, as its own commit.
2. No data migration or state format change.
3. Roll back by reverting the commit; the new tests stay valid.
4. Verify with the targeted type-menu tests and `timeout 1200 make gate`.

## Open Questions

None.

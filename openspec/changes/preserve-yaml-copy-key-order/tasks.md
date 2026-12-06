# Tasks

## 1. Preserve order in YAML clipboard text

- [x] 1.1 Pass `sort_keys=False` to both `yaml.dump` calls in `_dump_text` (`tree_actions/clipboard.py`): the primary path and the `RepresenterError` fallback. Verify with `grep -n "yaml.dump" tree_actions/clipboard.py` that every call includes `sort_keys=False`.
- [x] 1.2 Add regression tests in `tests/test_clipboard_yaml.py` that assert key order in the raw copied text (not via `yaml.safe_load`), covering a top-level object, a nested object, the non-representable-value fallback, and a multi-selection merge. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/pytest tests/test_clipboard_yaml.py -q`.

## 2. Integration verification

- [x] 2.1 Confirm existing clipboard and file-IO behaviour is unchanged. Verify with `QT_QPA_PLATFORM=offscreen .venv/bin/pytest tests/test_clipboard_yaml.py tests/test_tree_actions_clipboard.py tests/test_file_io_phase4.py -q`.
- [x] 2.2 Run the full gate. Verify with `timeout 1200 make gate`.

## Workflow follow-up

- Archive the change after review and a green gate.
- Verify the archived spec at `openspec/specs/clipboard-text-format/spec.md`.

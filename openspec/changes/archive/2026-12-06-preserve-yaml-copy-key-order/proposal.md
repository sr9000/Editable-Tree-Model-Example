# Proposal

## Why

"Copy as YAML text" silently reorders object keys alphabetically, because the clipboard serializer calls `yaml.dump` without `sort_keys=False` and PyYAML defaults to sorting mappings. Every other output path — YAML file save (`io_formats/dump.py`) and JSON clipboard copy — preserves the document's child order, so the YAML clipboard is the inconsistent one and copied text no longer matches what the user sees in the tree or has on disk. This is a UX/preservation defect rather than data loss, but it is surprising and untested.

## What Changes

- **Preserve document order in YAML clipboard text.** Pass `sort_keys=False` to both `yaml.dump` calls in `tree_actions/clipboard.py::_dump_text` (the primary path and the `RepresenterError` fallback).
- **Lock the behaviour with a regression test.** Assert key order in the raw copied text, not only in re-parsed dicts (existing tests use `yaml.safe_load`, which discards order and therefore missed this).
- **No behavioural change outside the clipboard text format.** File save already preserves order, JSON copy already preserves order, and paste/round-trip semantics are unchanged.
- **Not breaking**: YAML mappings are semantically unordered, and app-internal MIME metadata is unaffected.

## Capabilities

### New Capabilities

- `clipboard-text-format`: how selected tree data is serialized into `text/plain` when copied, including the JSON/YAML format preference and the ordering guarantee for object keys.

### Modified Capabilities

<!-- None: no existing spec owns clipboard text serialization. Node-selector clipboard requirements live in `tree-navigation` and are unaffected. -->

## Impact

- `tree_actions/clipboard.py` — `_dump_text` (the only production change).
- `tests/test_clipboard_yaml.py` — new ordering regression test.
- No API, dependency, schema, or settings changes; the stored `clipboard/text_format` preference is untouched.

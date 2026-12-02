# Proposal

## Why

Base64 inference has two defects. First, it has no character-class evidence: any string that is syntactically valid, meets the configured minimum, and decodes cleanly becomes `bytes`, which misclassifies long Latin/CamelCase names, hex digests, dashless UUIDs, digits-only tokens and Base32 text. Second, the minimum-size guard counts encoded characters instead of decoded payload bytes, so a 100-character string is really only ~75 bytes of payload — the limit has never measured what it claims to. The mirror problem is silence: base64 wrapped at 76 columns, space/tab-separated groups, indented payloads and any multiline payload are never detected, and URL-safe base64 (`-`, `_`) is not recognised at all, so JWT-style payloads stay text.

## What Changes

- Replace syntax-only detection with two checks that must **both** pass after whitespace normalisation: a strict class check (at least one lowercase letter, one uppercase letter, one digit and one symbol from `+ / =`) and a canonical round-trip check (decoding the payload and re-encoding it without padding reproduces the normalised symbols exactly). Explicitly pinned types are never re-evaluated.
- Measure the minimum payload size in **decoded bytes**, not encoded characters: new setting `edit_limits/binary_min_bytes` with a default of 100 bytes. The legacy character-count key is ignored rather than migrated, because its unit was wrong.
- Normalise whitespace before the size gate, syntax check and decode so LF/CRLF/space/tab-wrapped and indented payloads are recognised; the binary attempt must run before multiline text classification. Padded and unpadded forms of the same payload classify identically.
- Add user-selectable URL-safe binary types: `bytes (url)`, `zlib (url)` and `gzip (url)`, using the `-`/`_` alphabet; detection prefers standard base64, then URL-safe, and compression is checked in the same order as today.
- Route every decode through one shared helper so inference, editing, previews, status hints and attach/save all accept normalised text, both alphabets and the correct padding handling.
- **BREAKING** (display-only, no data migration): some values previously auto-inferred as binary now load as text, and wrapped text that normalises to valid payloads may load as binary. The size gate also becomes stricter because it now counts bytes. Inferred types are not persisted; explicitly pinned types keep their type.
- Commit the inference fixture corpus to the repository and drive both directions from it, so the false-positive and false-negative sets are executable acceptance criteria.

## Capabilities

### New Capabilities

- `binary-data-types`: evidence-based detection of binary payloads (strict classes plus canonical round-trip), decoded-byte size gating, whitespace-wrapped input, URL-safe and compressed URL-safe variants, and the shared encode/decode contract used by editors, previews, status and file actions.

### Modified Capabilities

<!-- None: the project has no existing specs. -->

## Impact

- Inference: `tree/types.py`, `tree/inference_limits.py`.
- Codec and coercion: `tree/codecs/bytes_codec.py`, `tree/item_coercion.py`.
- Settings and UI: `settings.py`, `state/edit_limits.py`, `app/app_settings.py` (new byte-based key and label).
- Presentation: `delegates/formatting/value_formatting.py`, `documents/controllers/status.py`, `tree_actions/context_menu.py` (`_BASE64_TYPES`), type combobox via `USER_SELECTABLE_TYPES`.
- Tests and fixtures: `tests/fixtures/`, `tests/test_inference_limits.py`, `tests/test_type_editing.py`, `tests/test_edit_limits_menu.py`, `tests/test_context_menu_base64_file_actions.py`, perf decode probes.
- Docs: `README.md` (binary/base64 section), `agents/repo-map.md`, `agents/pros-n-cons.md`.
- No new dependencies; no change to the on-disk JSON format (values remain strings).

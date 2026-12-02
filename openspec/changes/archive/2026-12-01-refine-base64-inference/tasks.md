# Tasks

Commit policy: one commit per group after its targeted tests and the full gate pass (6 feature commits plus a verification-only group 7; group 7 commits only if it lands fixes).

## 1. Type model and shared predicates

- [x] 1.1 Add `BYTES_URL = "bytes (url)"`, `ZLIB_URL = "zlib (url)"` and `GZIP_URL = "gzip (url)"` to `JsonType` in `tree/types.py`, after the existing binary members so combobox order stays stable. Verify: a unit test asserts the three labels and that `USER_SELECTABLE_TYPES` contains them.
- [x] 1.2 Add `BINARY_FAMILY` plus `is_binary`, `is_compressed`, `is_urlsafe`, `standard_equivalent` and `urlsafe_equivalent` helpers in `tree/types.py`; replace the literal `(JsonType.BYTES, JsonType.ZLIB, JsonType.GZIP)` checks in `tree/item_coercion.py`, `delegates/formatting/value_formatting.py`, `documents/controllers/status.py` and `tree_actions/context_menu.py` with `is_binary`. Verify: `grep` finds no remaining literal triple; a parametrized guard test iterates `BINARY_FAMILY`.
- [x] 1.3 Update `agents/repo-map.md` and `agents/pros-n-cons.md` to describe the strict-plus-canonical rule, the decoded-byte gate and the six binary types. Verify: both files mention `bytes (url)` and the decoded-byte gate.
- [x] 1.4 Run targeted tests and the full gate (`timeout 1200 make gate`), then commit group 1 with a message referencing this change. Verify: gate exit 0 and the commit exists.

## 2. Codec contract

- [x] 2.1 Implement `normalize_encoded_text(text)` (remove ASCII whitespace only; return the original object when no whitespace is present) in a module both the codec and inference can import without a cycle. Verify: tests cover LF/CRLF/space/tab/indent inputs, the unchanged fast path, and that non-ASCII separators are not stripped.
- [x] 2.2 Implement `canonical_core(text)` and a canonical-round-trip predicate: normalise, strip trailing `=`, decode with padding restored, re-encode without padding, require equality. Verify: tests accept padded and unpadded forms and reject a payload whose final symbol carries non-zero padding bits.
- [x] 2.3 Make `decode_bytes` and `encode_bytes` alphabet-aware for all six types: strict standard validation, URL-safe via `-`/`_` translation, decode after normalisation, single-line URL-safe output for `_URL` members. Verify: round-trip tests for all six types plus rejection of invalid characters and mismatched alphabets.
- [x] 2.4 Make `compute_editable` and `_looks_valid_for` delegate to `decode_bytes` so wrapped, unpadded and URL-safe values are editable only when they decode. Verify: tests cover valid wrapped/unpadded/URL-safe values and malformed input.
- [x] 2.5 Run targeted tests and the full gate, then commit group 2. Verify: gate exit 0 and the commit exists.

## 3. Decoded-byte size gate

- [x] 3.1 Replace the character-count setting with `edit_limits/binary_min_bytes` (default 100): rename `BASE64_INFERENCE_MIN_LENGTH_CHARS` to `BINARY_INFERENCE_MIN_BYTES`, update `state/edit_limits.py` accessors and the fallback read in `tree/types.py`, and leave the legacy key unread. Update every test reference to the renamed API in this commit. Verify: tests confirm the legacy key has no effect and the default is 100 bytes.
- [x] 3.2 Update the limits menu label in `app/app_settings.py` to report bytes using the existing byte formatter. Verify: `tests/test_edit_limits_menu.py` asserts the byte label and QSettings round-trip.
- [x] 3.3 Run targeted tests and the full gate, then commit group 3. Verify: gate exit 0 and the commit exists.

## 4. Inference pipeline

- [x] 4.1 Add the strict predicate to `tree/inference_limits.py` (one lowercase, one uppercase, one digit, and one symbol appropriate to the alphabet). Verify: unit tests reject long letters-only names, hex digests, dashless UUIDs, Base32 and digits-only tokens whose decoded size clears the gate.
- [x] 4.2 Combine strict and canonical so a candidate is binary only when both pass, after normalisation, with the cheap alphabet-and-whitespace prefilter ahead of decoding. Verify: a canonical letters-only payload stays text, a non-canonical payload with sufficient classes stays text, and a payload passing both is binary.
- [x] 4.3 Rework `parse_json_type` so binary detection runs before `_looks_like_multiline_text`; attempt standard base64 first and URL-safe second; accept padded and unpadded forms; return the `_URL` compressed variants for URL-safe payloads. Verify: tests cover wrapped variants, wrapped zlib, URL-safe bytes/zlib/gzip, padded/unpadded equivalence, and PEM staying multiline.
- [x] 4.4 Apply the gate to decoded payload bytes, before decompression, and add boundary tests showing 99 decoded bytes stays text and 100 decoded bytes is binary regardless of encoded length.
- [x] 4.5 Update `tests/test_inference_limits.py` and the perf fixtures for the new strict/canonical rule, byte gate and renamed settings API; record the intentionally undetected symbol-free payloads. Verify: those tests pass.
- [x] 4.6 Re-run the decode-amplification probes (`QT_QPA_PLATFORM=offscreen uv run --locked pytest -m perf tests/perf/test_decode_amplification.py -q`) and confirm no new super-linear scaling.
- [x] 4.7 Run targeted tests and the full gate, then commit group 4. Verify: gate exit 0 and the commit exists.

## 5. Decode consumers and presentation

- [x] 5.1 Update the value preview in `delegates/formatting/value_formatting.py` to estimate size from the normalised length and decode a normalised, re-padded prefix for all six types, keeping the existing preview cap. Verify: a `bytes (url)` preview renders and a wrapped payload previews like its unwrapped form.
- [x] 5.2 Confirm the status bar reports decoded size and Attach from/Save as are enabled for URL-safe types. Verify: tests cover `bytes (url)`, `zlib (url)` and `gzip (url)`.
- [x] 5.3 Verify the type combobox offers the new subtypes, pinning survives edits, and switching standard ↔ URL-safe preserves decoded bytes. Verify: `tests/test_type_editing.py` and `tests/test_kind_switch_coercion.py` pass with new cases.
- [x] 5.4 Update the `README.md` binary/base64 section: strict-plus-canonical detection, the 100-decoded-byte gate, wrapped/unpadded input, the three URL-safe subtypes, and the reload change.
- [x] 5.5 Update existing consumer tests touched by this group (`tests/test_phase_5_2_display_formatting.py`, `tests/test_phase_5_3_status_bar_breadcrumb.py`, `tests/test_context_menu_base64_file_actions.py`). Verify: those files pass.
- [x] 5.6 Run targeted tests and the full gate, then commit group 5. Verify: gate exit 0 and the commit exists.

## 6. Fixture corpus and acceptance tests

- [x] 6.1 Commit the fixture corpus as `tests/fixtures/binary_inference_cases.json`, regenerated so every binary entry clears 100 decoded bytes; record the canonical-but-symbol-free payloads (`hello20`, `x*75`, `a*75`, zero buffer) as `intentional_miss`, move sub-100-byte entries to `gate_below`, add URL-safe positives and negatives, and document the schema and byte gate in `_meta`.
- [x] 6.2 Add `tests/test_binary_inference_corpus.py` asserting every category, with ambiguous entries asserting their recorded classification.
- [x] 6.3 Run targeted tests and the full gate, then commit group 6. Verify: gate exit 0 and the commit exists.

## 7. Integration verification

- [x] 7.1 Run the full gate (`timeout 1200 make gate`) alone; confirm the suite count matches the canonical statement in `AGENTS.md` plus the new tests. Verify: exit 0.
- [x] 7.2 Open the committed fixture corpus in the app and confirm the Type column matches `expected`, including URL-safe rows and intended strict false negatives.
- [x] 7.3 If 7.1/7.2 required fixes, run the gate and commit them; otherwise leave group 7 uncommitted as a verification checkpoint.

## Workflow follow-up

- After each committed group: sweep for stale processes (`ps aux`), update `READ_AFTER_COMPACT.md`, and compact when possible.
- Record the final test count in the change summary before archiving.

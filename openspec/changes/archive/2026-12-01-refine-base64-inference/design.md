# Design

## Context

See `proposal.md` — Why. Current constraints that shape the approach:

- Inference is centralised in `parse_json_type` (`tree/types.py`), with the syntax predicate in `tree/inference_limits.py` and the persisted minimum in `QSettings`.
- The existing guard measures encoded characters (`edit_limits/base64_min_length_chars`, default 100). A 100-character payload is only ~75 decoded bytes, so the guard has never measured what its name implies.
- Decoding is duplicated: `tree/codecs/bytes_codec.py`, `tree/item_coercion.py` (three call sites), `delegates/formatting/value_formatting.py` (preview, truncating), and callers of `decode_bytes` in the status bar and context menu.
- Binary membership is tested as the literal tuple `(JsonType.BYTES, JsonType.ZLIB, JsonType.GZIP)` in six places; `USER_SELECTABLE_TYPES` is derived from the enum, so new members appear in the type combobox automatically.
- Preview decode is capped by `FORMAT_PREVIEW_DECODE_LIMIT_BYTES`; the perf suite measures decode amplification and lowers the gate.

## Goals / Non-Goals

**Goals:**

- One detection policy and one codec contract shared by inference, editing, previews, status and file actions.
- Deterministic, testable behaviour for standard, URL-safe, wrapped, padded/unpadded and compressed payloads.
- A size gate that measures decoded payload bytes.

**Non-Goals:**

- Maximising recall: strict precision is preferred, and payloads that are canonical but carry no digit or symbol are intentionally not detected.
- Judging whether decoded bytes are meaningful text — the canonical check is purely structural.
- PEM header/footer stripping (kept as text).
- Changing the persisted JSON format, inferring Base32/hex, or changing preview caps.

## Decisions

### Detection is conjunctive: strict classes AND canonical round-trip

A candidate is binary only when both checks pass on the normalised text:

1. **Strict**: at least one lowercase letter, one uppercase letter, one digit, and one symbol from `+ / =`.
2. **Canonical**: strip trailing `=`, decode (restoring padding), re-encode without padding, and require the result to equal the stripped core exactly. A payload whose final symbol carries non-zero padding bits decodes but re-encodes differently, so it fails.

- **Alternative — OR of the two variants:** rejected. Canonical round-trip alone accepts every syntactically valid payload, including `Konstantinos` and lowercase hex; making it an alternative would re-admit every false positive.
- **Alternative — mixed case plus digit-or-symbol:** rejected by decision; the strict variant is deliberately the four-class rule.
- **Alternative — require the decoded bytes to be meaningful text:** explicitly out of scope; the positive variant inspects symbols only.
- **Accepted consequence:** payloads that are canonical but lack a symbol — the demo `bytes` value (`b64("hello " * 20)`), `b64(b"x" * 75)`, `b64(b"a" * 75)`, the all-`A` zero buffer — become text. The fixture corpus reclassifies them as false negatives by design.

### Size gate measures decoded bytes

The gate applies to the payload returned by the alphabet-specific decode, before decompression for compressed subtypes. New key `edit_limits/binary_min_bytes`, default **100 bytes**. The legacy `edit_limits/base64_min_length_chars` key is ignored and left in place rather than migrated: its unit was wrong, so carrying the number over would preserve the defect.

- **Alternative — migrate `chars × 3/4`:** preserves the old (buggy) effective threshold; rejected once the unit was identified as a bug.
- Evaluation order is: cheap alphabet-and-whitespace prefilter → normalise → syntax (core length mod 4 in {0, 2, 3}) → strict classes → decode → byte gate → canonical re-encode → decompress. The cheap checks run before decoding, and the gate runs before the re-encode, so most text never pays the full cost.

### Normalise whitespace, and treat padding as optional on input

`normalize_encoded_text(text)` removes ASCII whitespace (`space`, `\t`, `\r`, `\n`, `\f`, `\v`); ASCII-only avoids letting exotic Unicode separators manufacture a payload. A whitespace-free string fast-paths without a copy.

Trailing `=` is stripped only for the canonical core. The strict check sees the whitespace-free string as written, so padding still counts as a symbol when present. Unpadded and padded forms of the same payload therefore classify identically, and both are accepted on input.

### Standard first, URL-safe second

Detection tries the standard alphabet; only if it fails does it try URL-safe (`-` → `+`, `_` → `/`, strict validation after translation). A standard payload that is also URL-safe-decodable is never reclassified. A URL-safe string containing neither `-` nor `_` is indistinguishable from standard and classifies as standard; re-encoding is byte-identical.

### Type model: three new enum members, one family helper

Add `BYTES_URL = "bytes (url)"`, `ZLIB_URL = "zlib (url)"`, `GZIP_URL = "gzip (url)"` after the existing binary members. Add `BINARY_FAMILY` and `is_binary`, `is_compressed`, `is_urlsafe`, `standard_equivalent`, `urlsafe_equivalent`; replace the six literal tuple checks. A parametrized guard test iterates `BINARY_FAMILY`.

### One codec: normalise, canonical core, decode, encode

The pure string/base64 helpers live in `tree/inference_limits.py` so both the inference layer and the codec can import them without a cycle (`tree/types.py` imports `tree/inference_limits`, and `tree/codecs/bytes_codec.py` imports `tree/types`):

- `normalize_encoded_text(text)`;
- `canonical_core(text)` (normalise, strip trailing `=`);
- `decode_core(core, urlsafe)` / `canonical_round_trip(text, urlsafe)`.

`tree/codecs/bytes_codec.py` builds on them:

- `decode_bytes(text, json_type)` (strict validation of the matching alphabet, decode, decompress);
- `encode_bytes(raw, json_type)` (compress, encode with the matching alphabet).

`compute_editable` and `_looks_valid_for` delegate to `decode_bytes`, so wrapped and URL-safe values are editable exactly when they decode. URL-safe validation translates the alphabet and uses `b64decode(..., validate=True)`; `urlsafe_b64decode` alone is never used because it ignores invalid characters.

### Wrapped input is normalised on write

A detected wrapped payload stays binary; editing or switching it writes the single-line form. Only edited values lose their wrapping.

### Truncated preview with wrapping

The preview estimates decoded size from the normalised length and decodes a normalised prefix re-padded to a group boundary, preserving `FORMAT_PREVIEW_DECODE_LIMIT_BYTES`.

## Risks / Trade-offs

- **Text-derived payloads with no symbol are no longer detected** → accepted, intentional strictness; explicit pinning is the escape hatch, and the spec records the behaviour.
- **The default gate becomes stricter** (100 bytes ≈ 134 encoded characters) → intentional; existing tests and fixtures are updated, and the setting is user-adjustable.
- **Legacy setting ignored** → documented; no silent unit reinterpretation.
- **Canonical check adds a decode and re-encode** → cheap prefilter, byte gate before re-encode, and the existing perf probes run as verification.
- **A new binary member missed at a call site** → `is_binary` plus the family guard test.
- **URL-safe payload with neither `-` nor `_`** → classifies as standard; byte-identical round-trip.
- **Behaviour change on reload** → no persisted inferred types; README release note.

## Migration Plan

No data migration. Inferred types are recomputed on load; the legacy character-count setting is ignored. Rollback is a straight revert: values on disk are unchanged and no new settings are required to read old files.

## Open Questions

None.

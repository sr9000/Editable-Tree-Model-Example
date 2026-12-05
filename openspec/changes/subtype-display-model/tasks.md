# Tasks

## 1. Subtype classification and display model

- [x] 1.1 Add the missing numeric and time subtypes to `tree/subtypes.py` — `NEGATIVE_INTEGER`, `NEGATIVE_FLOAT`, `NEGATIVE_ROUND`, `TIME_MIDNIGHT` and `TIME_NOON`; verify table-driven tests cover positive/zero/negative boundaries, precision-agnostic midnight/noon, fractional-second rejection, and the whole-value mute set for `midnight time`
- [x] 1.2 Change percent matching so only terminating catalog fractions are exact, repeating fractions are always approximate interpretations, and the `1/100th` window is inclusive; add the unicode `type_glyph` map; verify `50%` is `½`, `40%` is `⅖`, `51%` is `~½`, `33%`, `33.33%` and `0.3333` are `~⅓`, and `42%`/`52%` have no match
- [x] 1.3 Stop muting the `dt+timezone` offset in the classifier/formatter: a non-zero offset keeps the normal datetime style; keep `+00:00` (`dt+utc_timezone`), `T00:00:00` (`dt+midnight_tz`), and `T` to end (`dt+utc_midnight`, `midnight utc`) spans; verify `+05:30` has no span and each other case mutes exactly its component
- [x] 1.4 Add `type_label(subtype, json_type, value, child_count)` to `tree/subtypes.py` with the design's full label map, reusing `match_percent_fraction` and `detect_binary_facets`; verify a table-driven test covers every subtype, the family-specific datetime labels and every bytes facet combination
- [x] 1.5 Render empty string and empty multiline values as `""` in `tree/formatting/value_view.py` instead of `<empty>`; verify the formatter, model `DisplayRole` and delegate tests agree, and that whitespace-only previews are unchanged
- [x] 1.6 Use `type_label` in column 1 of `tree/model_roles.py::display_role_value`, falling back to the family label; verify the Type cell text for negative/round floats, time midnight/noon, empty containers, zero/false, exact/close percent, the four zoned datetime labels, `midnight date`, `midnight utc` and the six bytes labels, and that `EditRole` still returns the `JsonType` so the type combo commits normally
- [x] 1.7 Replace the percent preview's `:g` formatter with exact arithmetic: at or above `1%` show at most two decimals and trim trailing zeros, below `1%` show the full stored fraction in plain notation, and zero shows `0%`; keep the float preview at full stored precision with exact exponent notation allowed; verify `50%`, `33.33%`, `123.46%`, `50.5%`, `0.0123456789%`, `0.0000123%`, `-0.5%` and long finite floats
- [x] 1.8 Update the README value-display and type-column sections for `""`, the negative/time subtypes, the unicode fraction labels, the non-muted `dt+timezone` and the preview precision rules; verify each documented example matches the rendered text

## 2. Numeric type changes and decimal-only editing

- [ ] 2.1 Implement numeric type conversion in `tree/item_coercion.py` using `old_type`: integer→percent divides by 100, percent→integer multiplies by 100 and truncates toward zero, float↔percent keeps the value, preserving sign and out-of-range values; verify `3 ↔ 3%`, `1.2 ↔ 120%`, `-3 ↔ -3%`, `150 ↔ 150%`, `33.33% → 33`, one-step undo, and that `would_drop_fraction_on_type_change` warns for `33.33% → integer` but not for `3% → integer`
- [ ] 2.2 Reject rational `a/b` input in the FLOAT and PERCENT editors with an editor-level `allow_fraction` flag rather than changing `safe_mpq_from_text`; verify `1/3` and `100/3` do not commit, decimals and scientific notation do, and affix/YAML parsing still accepts fractions
- [ ] 2.3 Round a string rational through Python float precision when its type changes to FLOAT or PERCENT: normalise only when the reduced denominator has a factor other than 2 or 5, keep terminating rationals exact, and guard non-finite floats; verify string `1/3 → 0.3333333333333333`, `1/8 → 0.125`, and no denominator outside 2/5 factors remains in memory
- [ ] 2.4 Make the percent editor range include the current value so a converted `120%` opens as `120` and commits unchanged, while ordinary input still uses `0..100`; verify `-120%` and `120%` round-trip through open/edit/commit
- [ ] 2.5 Make the FLOAT and PERCENT editors show the full stored value, never the preview's rounding: `0.123456789` opens as `12.3456789%` while the preview is `12.35%`, and a long finite float opens with every digit; verify open/edit/commit preserves the stored value
- [ ] 2.6 Document decimal-only percent/float editing, editor fidelity, string-rational rounding and the integer/float/percent conversion rules in the README; verify every documented example against the rendered values

## 3. Menu indicators and span geometry

- [ ] 3.1 Put every checkable state target in one exclusive `QActionGroup` in `documents/states/editing/subtype_controller.py`, leaving `Negate`, `Inverse` and `Round negative` plain; verify at most one state is selected, disagreement selects none, and actions are not checkable
- [ ] 3.2 Add a cached exclusive-indicator probe and the `✔` bare-label fallback when a style draws no indicator; verify tests cover both the radio branch and the forced fallback branch
- [ ] 3.3 Align `delegates/value.py::_paint_spanned_value` to the style's text rectangle and baseline; verify image-based ink bounds match plain vs spanned cells for round floats and the `+00:00` datetime span, including selection, elision and RTL
- [ ] 3.4 Update the README `Alt+T` and context-menu sections to describe radio state targets and plain actions; verify the documented behavior matches the menu builder

## 4. Integration

- [ ] 4.1 Run the targeted suites for subtypes, formatting, model roles, type delegate, coercion, numeric editors, subtype menus and value painting on Python 3.14 with `QT_QPA_PLATFORM=offscreen`; verify they pass
- [ ] 4.2 Run `timeout 1200 make gate`; verify lint, reflection checks, isolation checks and the full suite pass
- [ ] 4.3 Smoke the demo document for `""`, negative/time/percent/bytes Type-column labels, the non-muted `+05:30` value, percent preview precision versus full editor digits, long finite floats, the radio menu, partial-span alignment, integer/float/percent conversions, rejected `1/3` input, converted `120%` editing, `Alt+T`, the context submenu, multi-select and undo
- [ ] 4.4 Update `agents/repo-map.md`, `agents/pros-n-cons.md` and `agents/todo-n-fixme.md` for the subtype label, numeric conversion and menu-indicator model; verify no stale `<empty>`, checkbox-menu or percent-stub references remain in live docs

## Workflow follow-up

- Sync the delta specs and archive the change after review and a green gate.
- Verify the archived result and the final suite count.

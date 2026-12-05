# Design

## Context

See `proposal.md` for motivation and `specs/value-subtypes/spec.md` for the
required behavior. The current date catalog is three flat targets in
`tree_actions/subtypes.py` (`_DATE_FIRST`, `_DATE_LAST`, `_DATE_LEAP`), each
resolved against the row's own month and year. `build_targets` returns a flat
`tuple[TargetOption, ...]`; `SubtypeController.populate_menu` renders that tuple
linearly into one `QMenu`, using `group` changes to insert separators and one
exclusive `QActionGroup` for every checkable entry. Both `Alt+T` and the
right-click `Subtype` submenu call the same `populate_menu`.

The catalog is UI-agnostic: it imports no Qt and returns plain data. The
controller owns all menu construction. This boundary must stay intact.

## Goals / Non-Goals

**Goals**

- Represent twenty-four month targets as catalog data without adding a new
  operation per month.
- Extend the flat catalog return type just enough to describe nesting, while
  keeping `apply`, `new_value_for` and the context-menu caller unchanged.
- Preserve one exclusive state set across root and submenus.
- Keep leap-day availability and annotation rules aligned with the existing
  all-rows-agree rule.
- Derive Type-column date labels from the same value classification used for
  the menu, so both surfaces agree.

**Non-Goals**

- No datetime or time Type-column changes and no persisted-subtype changes.
- No generic submenu framework for other families; only the date family nests.
- No changes to undo, the mutation gateway, or document serialization.

## Decisions

### 1. Month is data on the target, not a new operation

Add `month: int | None = None` to `SubtypeTarget` and keep
`TargetOperation.DATE_FIRST` / `DATE_LAST`. `_date_result` takes the target (or
its month) and computes:

- `DATE_FIRST`: `parsed.replace(month=month, day=1)`
- `DATE_LAST`: `parsed.replace(month=month, day=monthrange(year, month)[1])`
- `DATE_LEAP`: unchanged, always month 2 day 29

*Alternative considered:* twelve new operations (`DATE_FIRST_JANUARY`, ...).
Rejected: the behavior is identical across months, so the operation table and
`new_value_for` would grow for no semantic gain.

### 2. Introduce an explicit `SubmenuTarget` entry in the catalog sequence

`build_targets` returns a mixed sequence:

```
tuple[TargetOption | SubmenuTarget, ...]
```

`SubmenuTarget` carries `id`, `label`, `group` and `order` only — no operation,
no value, no checkable state. Month leaves carry a `parent_id` and a `parent`
label through their `SubtypeTarget`.

*Alternative considered:* attach `parent_id` / `parent_label` to every leaf and
let the controller synthesize headers. Rejected: top-level ordering then depends
on the first child encountered, and every leaf repeats parent metadata.

*Alternative considered:* a fully generic recursive menu tree. Rejected as
disproportionate for one family; the flat sequence plus a header node keeps all
existing callers and tests close to their current shape.

### 3. One exclusive `QActionGroup` spans root and submenus

`populate_menu` creates the group once (parented to the root menu) and adds every
checkable leaf from the root and from submenus. A date cannot be simultaneously
the first day of one month and the last day of another, so a single group is
correct. `Null` stays in the root and remains part of the same group.

Each submenu is created with `menu.addMenu(header.label)` when its header is
encountered. Leaves with a matching `parent_id` are added to that submenu. The
`✔` fallback and radio probe are computed from the menu style once per
`populate_menu` call; submenus share the application style.

*Risk fallback:* if Qt detaches actions from a group spanning submenus, fall
back to one group per menu. At most one month entry can still match, so the
visible result is unchanged.

### 4. `Leap day` is a plain action

Set `checkable=False` on the leap target. It remains available only when every
selected row parses and its year is a leap year, matching today's omission rule.
`_matches` no longer needs to be consulted for it, which removes the current
double-match on `2024-02-29` between `Last day` and `Leap day`.

### 5. February annotation is computed per selection

In `_option`, a `DATE_LAST` target whose month is February receives
`annotation="leap day"` only when every selected row's year is a leap year. The
existing `TargetOption.label` joins label and annotation with two spaces, so the
entry renders `February  leap day`. Mixed leap/non-leap selections get no
annotation; February still resolves to 29 or 28 per row.

### 6. Ordering and separators

| Entry | Group | Order |
|:---|:---|:---|
| `1st` header | `date` | 10 |
| January..December leaves | `date.first` | 11..22 |
| `Last day` header | `date` | 30 |
| January..December leaves | `date.last` | 31..42 |
| `Leap day` action | `date` | 50 |
| `Null` | `null` | 1000 |

The controller inserts a separator when the top-level group changes, exactly as
today. No separators are inserted between months inside a submenu.

### 7. Tests look up leaves by parent

`"June"` now appears under both `1st` and `Last day`. The test helper must select
by `(parent_label, label)` or by target id. Runtime behavior binds each
`QAction` to its target object, so duplicate labels are safe there.

### 8. Date classification owns the Type-column labels

The Type column reads `classify_subtype` then `type_label` through
`tree/model_roles.py`. `JsonType.DATE` currently falls through to `OTHER`, so
every date shows the family label `date`. Add three subtypes in
`tree/subtypes.py`:

| Subtype | Condition | Type label |
|:---|:---|:---|
| `DATE_LEAP_DAY` | month 2, day 29 | `leap day date` |
| `DATE_FIRST` | day 1 | `1st <Month> date` |
| `DATE_LAST` | day is the month's last date | `<Month> last date` |

The DATE branch checks leap day first, then day 1, then the last date, so
`2024-02-29` reads `leap day date` rather than `February last date`. A fixed
`MONTH_NAMES` tuple supplies English names to both `type_label` and the menu
catalog; `tree_actions/subtypes.py` already imports from `tree.subtypes`, so no
new dependency edge is introduced. Date subtypes are not added to
`MUTED_SUBTYPES`: a month boundary is not a quiet default.

*Alternative considered:* parse inside `type_label` only and leave
`classify_subtype` as `OTHER`. Rejected: the classification is the thing that
identifies the shape, and other consumers can use it without duplicating the
parse.

*Alternative considered:* `calendar.month_name`. Rejected because it follows the
process locale, which would make labels environment-dependent while the menu is
fixed English.

## Risks / Trade-offs

- **Qt group semantics across submenus** → verify with an offscreen test that
  exactly one of the twenty-four month leaves is checked; fall back to per-menu
  groups if needed.
- **Duplicate month labels** → parent-qualified test lookup; no runtime label
  lookup exists today.
- **Annotation misleading on mixed years** → only annotate when every selected
  year is leap, matching the availability rule.
- **Deeper menu nesting in the context menu** (context → Subtype → 1st → June)
  → acceptable; the right-click submenu already nests one level.
- **Invalid pinned dates** → month targets remain listed but `apply` returns
  false, matching today's behavior for `1st` / `Last day`; classification also
  returns `OTHER`, so the Type cell keeps `date`.
- **Locale drift** → `MONTH_NAMES` is a fixed English tuple shared by the menu
  and the Type label; a later localization effort changes one constant.
- **Per-paint parsing cost** → `date.fromisoformat` runs for DATE cells during
  painting; it is cheap and already comparable to the datetime parse path, so no
  cache is introduced.

## Migration Plan

No persisted data changes and no migration. Ship as one code commit; roll back
by reverting it. Existing documents load unchanged because the menu only
produces ordinary date strings.

## Open Questions

None.

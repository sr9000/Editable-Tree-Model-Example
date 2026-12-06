# Editable JSON / YAML Tree Editor

A desktop editor for structured data files. It opens JSON, JSON Lines,
YAML, and multi-document YAML as an editable tree with typed cells,
schema validation, undo/redo, search, themes, and file-safe saves.

It started from Qt's
[Editable Tree Model](https://doc.qt.io/qt-6/qtwidgets-itemviews-editabletreemodel-example.html)
example, but the current app is a practical editor for configuration
files, data fixtures, schema-backed documents, and structured text that
is awkward to maintain in a plain text editor.

---

## Quick start

### Install

```bash
git clone <this repo>
cd Editable-Tree-Model-Example
uv sync
```

Python **3.14** and uv **0.13.10** are required. Dependencies are declared in `pyproject.toml`
and locked in `uv.lock`; they include PySide6, PyYAML, simplejson, gmpy2, python-dateutil,
tzdata, pytest, and `jsonschema[format]`. `requirements.txt` is generated from the lock file
for packaging use (see below) and should not be edited by hand.

### Run the app

```bash
uv run python main.py
uv run python main.py data.json
uv run python main.py data.yaml
```

You can also drag one or more local `.json`, `.jsonl`, `.ndjson`,
`.yaml`, or `.yml` files onto the main window; each opens in its own
tab.

### First minute in the UI

1. Open a file with **File ▸ Open** or by passing a path to
   `python main.py`.
2. Edit the **Value** column. The editor matches the value type
   (spin box, datetime editor, line edit, multiline dialog, hex
   dialog, color picker, etc.).
3. Edit the **Type** column to intentionally reinterpret a value.
   The app preserves data when it can and uses explicit placeholders
   when a conversion would otherwise be ambiguous.
4. Press `Ctrl+S` to save. Plain Save keeps the detected file format;
   Save As lets you choose a different supported format.

---

## What it is useful for

- **Inspecting and editing nested configuration** without losing the
  shape of objects and arrays.
- **Working with JSON/YAML data that has richer semantics** than plain
  text: exact rationals, percents, dates, timezones, base64/URL-safe
  payloads, colors, currency/unit numbers, and secret-like fields.
- **Schema-guided editing**: attach or auto-discover JSON Schemas,
  see validation issues in a dock, and jump to offending rows.
- **Large or sensitive fields**: open multiline, binary, and secret
  values in dedicated editors with warning limits and masked display.
- **Bulk tree edits**: move, duplicate, paste, delete, and drag/drop
  multiple rows with undo support.
- **Fixture maintenance**: round-trip JSON/YAML fixtures while keeping
  exact numbers and typed display/editor behaviour.

---

## Main features

### File formats

- JSON (`.json`)
- JSON Lines / NDJSON (`.jsonl`, `.ndjson`)
- YAML (`.yaml`, `.yml`)
- YAML multi-document streams
- Atomic writes via `os.replace`
- Exact rational round-trip through `gmpy2.mpq` helpers

### Tree editing

- Three-column tree: **Name | Type | Value**.
- Editable objects, arrays, primitive values, and the synthetic root.
- Multi-selection copy/cut/paste/delete/duplicate.
- Native drag-and-drop: move by default, copy with `Ctrl`.
- Drop cycle guard: a row cannot be moved into its own descendant.
- Context menu adapts to the selection — disabled actions are hidden
  rather than greyed; **Expand / Collapse Recursively** scopes to
  the selected subtree (or the whole document when the root is
  selected). A **Subtype** submenu after the Paste group offers the
  same derived targets as `Alt+T`. **Copy Selector** copies the
  canonical zero-based selector (`$`, `.key`, `["odd key"]`, `[0]`),
  one per line for a multi-row selection.
- Undo/redo and a **History** dialog powered by Qt's `QUndoStack`.

### Tabs and files

- Multiple documents open in tabs; the title bar shows a `*` for
  unsaved changes and the tab tooltip shows the full file path.
- **Reload from Disk** (`Ctrl+R`) re-reads the current file; if the
  tab has unsaved edits you can Discard them, Overwrite the file with
  the in-memory copy, or Cancel.
- **Close Tab** (`Ctrl+W`) and **Reopen Closed Tab**
  (`Ctrl+Shift+T`) — last 10 closed tabs are remembered. Empty
  untitled tabs close without a prompt; untitled tabs that contain
  data prompt to save first.
- **New From Clipboard** (`Ctrl+Space`) opens a fresh tab from a
  JSON or YAML payload on the system clipboard.

### Clipboard

- **Copy as YAML text** — File-menu toggle that switches the copy
  text format between JSON (default) and YAML. The internal MIME
  payload still round-trips through other tabs without loss.
- Paste accepts JSON or YAML text from other apps; bare scalars are
  ignored.

### Typed values and editors

The app infers and displays a `JsonType` for each value. Common kinds:

- Numbers: integer, exact rational float, percent, currency, units.
- Text: ASCII/UTF-8 line, multiline text, empty/whitespace previews.
- Secrets: single-line and multiline values are masked in the tree.
- Dates: date, time, naive datetime, timezone datetime, UTC `Z`
  datetime.
- Binary: one `bytes` type stored as base64 text; its content
  (`bytes`, `zlib`, `gzip`) and encoding (`base64`, `urlsafe`) are
  derived facets shown in the reader.
- Colors: `rgb` / `rgba` hex values with swatch previews.
- Structure: object, array, null, boolean.

Specialized editors include arbitrary-precision spin boxes, segmented
datetime editing, multiline and hex dialogs, masked secret editors,
and a color dialog.

Changing a row's type among integer, float and percent converts the value
instead of resetting it. Integer → percent divides by 100 (`3` stores
`0.03` and reads `3%`); percent → integer multiplies by 100 and truncates
toward zero (`33.33%` stores `33`); float ↔ percent keeps the value (`1.2`
reads `120%`). Sign and values outside `0..100%` survive, so `150` becomes
`150%` and back to `150`. A string rational is rounded through Python float
precision when it changes to float or percent (`1/3` stores
`0.3333333333333333`), while a terminating rational stays exact (`1/8`
stores `0.125`). A numeric type change is one undo step.

Float and percent editors accept decimal or scientific text only and
reject `a/b` rational entry. They show the full stored value rather than the
preview's rounding: `0.123456789` opens as `12.3456789%` while the preview
reads `12.35%`, and a long float keeps every digit. A percent editor's range
expands to include the current value, so a converted `120%` opens as `120`
and commits unchanged even though ordinary entry still defaults to `0..100`.
Fractional text such as `1/3` is still accepted by YAML and other parser
paths; only the float and percent editors reject it.

### Value display

Quiet defaults are muted in the value cell: `null`, empty text, empty
arrays and objects, zero integers and floats, `false`, zero percents and
midnight times use the theme's null foreground and italic. Empty text
renders as `""`; empty containers render as `[]` and `{}`; non-empty
containers keep their child count and preview. Negative integers and
negative fractional floats keep the normal style, negative round floats
mute only their trailing `.0`, and noon (`12:00`) stays normal.

Round floats mute only their trailing `.0`. A zoned datetime with a
meaningful non-zero offset paints normally; only the redundant `+00:00`,
a midnight component (`T00:00:00`), or a UTC midnight (`T` to the end) is
muted, leaving the rest of the value in its type style.

The Type cell names the derived interpretation when one exists, such as
`round float`, `negative round`, `midnight time`, `noontime`, `zero
integer`, `false boolean`, `empty array`, `midnight date`, `dt+utc_midnight`,
`dt+timezone` or `zlib (url)`. A date on the first of its month reads
`1st June date`, a month's last date reads `June last date`, and 29 February
reads `leap day date`, which takes precedence over `February last date`.
Other dates keep the family label `date`. Percent fractions use unicode glyphs:
an exact terminating fraction reads `percent ½` and a close repeating
fraction reads `percent ~⅓`. Ordinary values keep their family label, and
the label is display-only — the type combo and saved output still use the
stored type.

Float previews keep every stored digit and may use exact exponent notation.
Percent previews show at most two decimals at or above `1%` (`33.33%`,
`123.46%`) and the full stored fraction below `1%` (`0.0123456789%`);
zero renders as `0%`.

Muting is display-only and yields to context. A selected row uses the
selection foreground, a validation error or warning uses the validation
foreground and badge, and whitespace-only strings, zero currency or units
numbers and raw numeric values are never muted. When a theme defines no
null foreground, muted text falls back to the palette's base foreground.

### Validation

- JSON Schema validation with `jsonschema[format]`.
- Schema discovery from inline local `$schema`, sibling schema files,
  and persisted per-file manual bindings.
- Manual schema attach from local JSON/YAML schema files or `http(s)`
  URLs.
- Local schema files hot-reload and revalidate all bound tabs.
- YAML multi-doc validation reports issues per document.
- Validation dock shows issues, navigates to rows, and can open the
  schema rule for an issue.

### Search, view state, and themes

- `Ctrl+F` recursive name/value filter; matching descendants keep
  their ancestors visible.
- Per-file view state: column widths, expanded rows, current row, and
  zoom level.
- Persistent window geometry, recent files, recent schemas, and dock
  layout.
- Built-in light/dark themes, type icons, follow-system mode, and
  optional user-theme hot reload.
- **View > Display Options** sets the array index display base and the
  maximum number of navbar items, and holds the base64 inference
  minimum. Array indices default to `1-based`: the tree Name column
  reads `#1` and the navbar reads `[1]` for the first array child.
  Choose `0-based` for `#0`/`[0]`. Stored paths, selectors and the
  go-to-child index input stay zero-based either way.
- **Max navigation items** defaults to `7` (minimum `3`). When a path
  is longer, the first two and the last `N - 2` items stay visible; the
  hidden middle is reachable through the `…` button, whose entries are
  nested action menus carrying the same Go To / Prev / Next / Sibling /
  Child actions as a visible item. The active parent stays visible even
  when it falls in the hidden middle.

### Safety and ergonomics

- Confirm-before-open thresholds for very large string, multiline,
  binary, and attach-file operations.
- Context-menu **Attach from…** / **Save as…** for base64-like binary
  cells.
- Secret field masking is for shoulder-surfing/screen sharing only;
  secrets are still saved as plain strings on disk.

---

## Common workflows

### Validate a document against a schema

1. Open the document.
2. Show **View ▸ Validation Panel**.
3. Use **Schema ▸ Attach schema…** in the dock or top-level
   **Schemas** menu.
4. Click an issue to jump to the row; use the issue context menu to
   open the matching schema rule.

### Edit a large multiline value

1. Edit the value cell.
2. If the field exceeds the configured limit, confirm that you want to
   open the modal editor.
3. Save in the dialog; the edit is committed through undo/redo.

### Work with binary/base64 data

Binary values are detected automatically when a payload is at least 100
decoded bytes and passes two checks: it contains a lowercase letter, an
uppercase letter, a digit and a base64 symbol, and decoding then
re-encoding reproduces the same characters (a canonical payload).
Whitespace-wrapped input (76-column, CRLF, space- or tab-separated, or
indented) is normalised first, and the standard and URL-safe alphabets
are both recognised. The minimum is configurable under **File ▸ Edit
Warning Limits ▸ Base64 inference minimum bytes…** and counts decoded
payload bytes. Inferred types are recomputed when a file is loaded; pin
a type explicitly to override detection.

1. Select a `bytes` value. Its content (`bytes`, `zlib`, `gzip`) and
   encoding (`base64`, `urlsafe`) are derived from the stored text, not
   separate types.
2. Right-click the row.
3. Use **Attach from…** to encode a file into the cell, or **Save
   as…** to decode the cell to disk.

### Configure secret detection

Secret fields are detected by word-prefixes in field names (for
example `password`, `api_key`, `authToken`, `private_key`). To edit the
prefix list, use **File ▸ Secret word prefixes…**.

### Find a row through the search filter

1. Press `Ctrl+F` and type part of a key or value.
2. Right-click a match and choose **Go To** — the filter clears and
   the editor jumps to that row.

### Navigate a large tree

- `Ctrl+↓` / `Ctrl+↑` walk to the next / previous sibling; forward
  bubbles to the parent's next sibling, backward backs up to the
  parent first.
- `Alt+↑` selects the parent and `Alt+↓` opens a child picker
  (filterable names for objects, a numeric index for arrays). `Alt+G`
  opens the same picker for the current parent, preselected to the
  current node, so you can jump sideways to a sibling.
- `Alt+←` / `Alt+→` walk the per-tab navigation history.
- `Ctrl+G` opens **Go to Selector** for the current tab. The input accepts a
  canonical zero-based selector such as `$.a[0].b` or `$["key with spaces"]`
  and is prefilled with the current node's selector. Invalid input shows an
  inline error and leaves the dialog open; a valid jump reveals the node and
  clears an active filter.
- `Ctrl+Shift+Home` / `Ctrl+Shift+End` select the first / last child of
  the current parent.
- `Ctrl+Shift+PgUp` / `Ctrl+Shift+PgDn` move ten visible rows at a
  time, including inside a filtered view.
- The navbar in the status bar is clickable. Its item menu offers Go To
  This Node, Go To Prev/Next, Go To Sibling, Go To Child and Copy
  Selector. Deep paths compact the middle; each hidden item is a nested
  menu with that same action set.
  Parent-node jumps remember the path below the item — object levels
  match by key name and array levels by index — so a branch can be compared
  under different parents. Go To This Node and any other selection clear
  that remembered path.
- `Ctrl+Alt+←` / `Ctrl+Alt+→` move the active parent one level toward the
  root or the current node. While that mode is active, plain `↑` / `↓`
  switch the active parent to its previous / next sibling; `Esc` exits.
- Structural jumps are disabled while the filter contains text; Up/Down,
  PgUp/PgDn and the ten-row jumps still work there.
- The application **Navigation** menu groups Back/Forward/Go to Selector,
  then Parent/Child, then the sibling jumps, then Up/Down 10 Rows. The tree
  context menu's **Navigation** submenu contains only the row-local jumps
  (Parent, Child, Sibling, Previous, Next, First, Last); history and ten-row
  moves stay in the application menu and on their shortcuts.

### Choose a type or subtype from the keyboard

With the tree focused and no cell editor open, `t` opens a short type
menu (integer, float, string, multiline, boolean, object, array, null).
`Shift+T` opens the full selector, including UTF-8 text, secret text,
date/time, binary and RGB/RGBA types.

`Alt+T` opens the flat **subtype target** menu for the current row
without moving the current cell. It stays available while the filter is
active and is hidden for the root row, read-only documents, open inline
editors, and rows with no applicable target. The same menu appears as
the **Subtype** context submenu after the Paste group on editable name
and value cells.

Targets are derived from the row's family, never stored:

| Family | Targets |
|:---|:---|
| Integer | `Zero`, `Negate`, `Null` |
| Float | `Zero`, `Round`, `Round negative`, `Negate`, `Null` |
| Percent | `Zero`, `Inverse`, the 18 catalog fractions, `Null` |
| Text | `Empty`, `Null` |
| Boolean | `False`, `Null` |
| Date | `1st` and `Last day` submenus of January through December; `February` is annotated `leap day` on leap years. `Leap day` (leap years only) and `Null` stay top-level |
| Time | `Midnight`, `Noon`, `Zero sub-second`, `Null` |
| Datetime | `Midnight`; zoned values also get `UTC timezone` and `Midnight UTC` |
| Bytes | `bytes`, `zlib`, `gzip`, `base64`, `urlsafe`, and `Raw re-encode` for undecodable values |
| Array / object | `Clear`, `Null` |

State targets form one exclusive set: at most one is current, drawn with a
radio indicator by styles that support it, and with a leading `✔` on the
bare label where they do not. `Negate`, `Inverse`, `Round negative`,
`Leap day`, `Clear` and `Raw re-encode` are actions: they stay plain, never
checked and never carry a state marker. A multi-selection offers only targets shared by
every selected row, and disagreement marks no state target. Leaves from
different families still share `Null`.
Containers offer `Clear` for any mix of arrays and objects but never
`Null` unless a single container is selected; `Clear` is disabled when
every selected container is empty. Clearing or nulling a container with
children asks once before dropping them, and every multi-row target is
one undo step. Fraction assignments with repeating decimals are stored
to two decimal places of percentage (`1/3` stores `0.3333`).

### Reload a file edited externally

If another tool changes the file on disk, press `Ctrl+R`. If you have
unsaved edits in the tab, choose Discard to take the disk version,
Overwrite to save your edits over disk, or Cancel.

---

## Essential shortcuts

| Shortcut                       | Action                                                       |
|--------------------------------|--------------------------------------------------------------|
| `Ctrl+N` / `Ctrl+O`            | New / Open                                                   |
| `Ctrl+Space`                   | New tab from clipboard (JSON or YAML)                        |
| `Ctrl+R`                       | Reload current tab from disk                                 |
| `Ctrl+S` / `Ctrl+Shift+S`      | Save / Save As                                               |
| `Ctrl+W` / `Ctrl+Shift+T`      | Close current tab / Reopen last closed tab                   |
| `Ctrl+F`                       | Focus filter                                                 |
| `F2` or `Enter`                | Edit current cell                                            |
| `Ctrl+I`                       | Insert (smart): sibling after a scalar, child at a container front |
| `Alt+I`                        | Insert (smart): sibling after a scalar, child at a container end   |
| `Ctrl+Shift+I` / `Alt+Shift+I` | Insert sibling before / after                                |
| `Del`                          | Remove selection                                             |
| `Ctrl+D`                       | Duplicate selection                                          |
| `Ctrl+C` / `Ctrl+X` / `Ctrl+V` | Copy / Cut / Paste                                           |
| `Ctrl+Shift+V`                 | Multi-paste: insert clipboard entries after selected targets |
| `Ctrl+Alt+V`                   | Multi-paste: replace selected target values                  |
| `Ctrl+↓` / `Ctrl+↑`            | Next / previous sibling                                      |
| `Alt+↑` / `Alt+↓`              | Go to parent / go to child                                   |
| `Alt+G`                        | Go to a sibling of the current node (tree focus)             |
| `Ctrl+G`                       | Go to a node by selector (e.g. `$.a[0].b`)                   |
| `Alt+←` / `Alt+→`              | Navigation history back / forward                            |
| `Ctrl+Shift+Home` / `Ctrl+Shift+End` | First / last sibling of the current parent              |
| `Ctrl+Shift+PgUp` / `Ctrl+Shift+PgDn` | Up / down ten visible rows                           |
| `Ctrl+Alt+←` / `Ctrl+Alt+→`    | Parent mode: active parent up / down a level                 |
| `↑` / `↓` in parent mode       | Previous / next sibling of the active parent                 |
| `t` / `Shift+T` / `Alt+T`      | Basic type menu / full type selector / subtype targets       |
| `Ctrl+Shift+↑` / `Ctrl+Shift+↓` | Move selection up / down                                    |
| `Ctrl+Alt+↑` / `Ctrl+Alt+↓`    | Promote selection out of its parent                          |
| `Ctrl+Alt+S`                   | Sort keys under selected object                              |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | Zoom in / out / reset                                        |

---

## Development

### Run tests

```bash
make test
```

`uv run pytest` works directly as an alternative. `AGENTS.md` §7 records the
expected test count; a different count means something is miscollected.

### Lint and format

```bash
make lint
```

The `lint` target runs autoflake, isort, and black with the repository
configuration; the black/isort configuration now lives in `pyproject.toml`.

---

## Project documentation

- `AGENTS.md` — canonical agent guide: the manager/worker operating model,
  setup, delivery loop, gate guardrails, architecture traps. `CLAUDE.md`
  just points here.
- `agents/opus-manager.json` / `agents/sonnet-worker.json` — per-role session
  contracts for coordinating and worker agents.
- `agents/repo-map.md` — dense module-by-module map for agents and
  contributors.
- `agents/pros-n-cons.md` — current strengths, caveats, and gaps.
- `agents/todo-n-fixme.md` — active open work only.
- `plans/` — feature plans and definitions of done for larger changes.
## Dev setup
Activate the repo-local git hooks (run once after cloning):
```bash
make dev-setup
```
This installs `.githooks/pre-commit`, which rejects new `getattr` /
`hasattr` calls outside a small allowlist (`jsontream/__init__.py`,
`validation/error_adapter.py`, `app/runtime_compat.py`). Tests may use
reflection but must justify each call with an inline `# allow: <reason>`
comment. CI runs the same check via `make check-no-reflection`.

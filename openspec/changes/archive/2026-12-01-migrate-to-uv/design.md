# Design

## Context

See `proposal.md` for motivation. The current state that shapes the approach:

- `pyproject.toml` is Poetry-specific: `[tool.poetry] package-mode = false`,
  `[tool.poetry.dependencies]`, and `test` / `dev` / optional `build` groups.
  `poetry.toml` forces an in-project `.venv`. `poetry.lock` is the source of
  truth; `requirements.txt` is a generated, committed export.
- Eighteen flat top-level packages plus `main.py`; there is no build system and
  the app must never be installed as a distribution. Imports resolve through
  pytest's `pythonpath = ["."]`.
- Python `>=3.14,<3.15` is mandatory. PyInstaller is pinned through Poetry to
  6.22.2; 6.10.0 excludes 3.14.
- `.github/workflows/no-reflection.yml` pins Poetry 2.4.3 plus
  `poetry-plugin-export`, regenerates `requirements.txt`, and fails on diff.
- `.github/workflows/release.yml` uses `actions/setup-python`, then
  `pip install -r requirements.txt` plus a separately pinned PyInstaller, on
  Linux, Windows, and macOS.
- `packaging/docker/Dockerfile` installs Poetry, bakes
  `POETRY_VIRTUALENVS_PATH=/opt/venvs`, and runs `poetry install --with build`
  against a `/src` that is bind-mounted **read-only** at run time.
- `build.sh` stages only `pyproject.toml` and `poetry.lock` for the image build
  context, then runs PyInstaller in the container.

A throwaway spike (uv 0.13.10, `migrate-to-uv` 0.12.0) proved the conversion:
`uv.lock` preserved every key version exactly (PySide6 6.11.2, pandas 3.0.5,
pytest 9.1.1, black 25.12.0, PyInstaller 6.22.2), `uv sync` + `uv run --frozen
pytest -q` passed **1813 tests**, and main-only `uv export` normalized to the
same 26 pins currently in `requirements.txt`.

## Goals / Non-Goals

**Goals:**

- One tool owns the lock, the environment, command execution, Python selection,
  and the requirements export.
- Preserve the exact dependency versions in `poetry.lock` at cutover.
- Keep the gate shape (`make gate` = lint -> reflection/isolation -> tests), the
  expected 1813-test count, the release artifact names, and the read-only
  container source mount.
- Keep `requirements.txt` generated so the existing cross-platform install path
  remains available.

**Non-Goals:**

- Adding a CI job that runs the test suite. That gap is pre-existing and stays
  tracked in `agents/todo-n-fixme.md`.
- Packaging the application or moving to a `src/` layout.
- Changing application code, tests, the PyInstaller spec, or theme assets.
- Re-litigating Python 3.14 or the PyInstaller floor.
- Rewriting the completed `plans/migrate-to-poetry.md`; it stays as a historical
  record and is marked superseded.

## Decisions

### 1. PEP 621 + PEP 735 metadata, not Poetry tables

Use `[project]` with `name = "editable-tree-model"`, `version = "0.0.0"`,
`requires-python = ">=3.14,<3.15"`, and `dependencies = [...]`; use
`[dependency-groups]` for `test`, `dev`, and `build`; use `[tool.uv]` for
`package = false` and `default-groups = ["test", "dev"]`.

- **Why `version = "0.0.0"`:** the app is never published. Release identity is
  the git tag, and a version field that tracks releases would just be another
  stale number. The field exists because PEP 621 and uv expect one.
- **Why `default-groups` excludes `build`:** Poetry treats `build` as optional;
  uv installs all listed default groups and no others. Listing `test` and `dev`
  reproduces `poetry install`; `uv sync --group build` adds PyInstaller;
  `uv sync --no-default-groups --group build` reproduces the container's
  build-only environment.
- **Alternatives:** keeping `[tool.poetry]` and expecting uv to read it (it does
  not); modelling `build` as an extra and using `--extra build` (works, but
  mixes published and development dependencies and makes `--all-extras`
  surprising).

### 2. Convert with `migrate-to-uv`, then review the diff

Run `uvx migrate-to-uv` on a branch, supply the project name/version when the
tool refuses to lock (it emits `name = ""` because the source has no name), and
review the resulting `pyproject.toml` by hand.

- **Why:** it converts caret ranges to PEP 440 and, crucially, re-locks with
  constraints derived from `poetry.lock`, so the cutover does not silently
  upgrade packages.
- **Alternatives:** hand-writing the file (easy to mistranslate five groups and
  the optional-build flag); `uv init` + `uv add` (resolves latest versions and
  changes the tested environment).

### 3. Freeze the gate, sync explicitly

`make test` and `make lint` use `uv run --locked`, and `make ui` uses
`uv run --locked pyside6-uic`. Dependency changes require an explicit
`uv sync`/`uv lock`.

- **Why:** `uv run` and `uv sync` auto-lock and auto-sync by default. A gate that
  quietly mutates the lock or environment is not the same gate that was
  verified. `--locked` fails loudly on a stale lock instead of updating it.
- **Alternative:** plain `uv run`, which is convenient for individuals but makes
  a "green gate" depend on implicit state.

### 4. Keep `requirements.txt` generated

`make requirements` becomes:

```bash
uv export --format requirements.txt --no-hashes --no-emit-project \
  --no-default-groups --output-file requirements.txt
```

- **Why:** the release workflow and downstream pip users keep a plain install
  path; the previous migration deliberately retained this file.
- **Cost:** uv's export format differs textually from Poetry's (an autogenerated
  header and `# via` annotations, ~73 lines instead of 26). Pin uv in CI and
  regenerate once; the normalized pin set is identical.
- **Alternative:** delete `requirements.txt` and make the release use
  `uv sync` only. Rejected because it removes the lockfile-agnostic fallback
  and is a larger behavioural change than this migration needs.

### 5. Pin one uv version everywhere

Pin uv `0.13.10` in CI (setup-uv `version:`) and in the Docker image, and state
it in the docs.

- **Why:** `uv export` output and lockfile details can change between releases,
  exactly as `poetry export` did; an unpinned exporter makes the freshness check
  flaky. This mirrors the existing Poetry 2.4.3 pin.
- **Alternative:** track `latest`, which trades reproducibility for convenience.

### 6. Release installs from the lock on every runner

Replace `pip install -r requirements.txt` + `pip install pyinstaller==...` with:

```bash
uv sync --frozen --no-default-groups --group build
uv run --frozen --no-sync pyinstaller --noconfirm --clean EditableTreeModel.spec
```

- **Why:** the lock is the single source of truth for PyInstaller and all
  runtime dependencies; `--frozen` avoids network resolution and `--no-sync`
  prevents a second sync immediately before the build.
- `actions/setup-python` stays for now, so the matrix keeps its known-good
  interpreter provisioning. uv uses that interpreter.
- Remove the duplicated `PYINSTALLER_VERSION` env var; `uv.lock` owns it. A
  startup check may print the installed version for build-log evidence.

### 7. Container: absolute uv environment, no uv at run time

- Install uv from the pinned `ghcr.io/astral-sh/uv:0.13.10` image.
- Set `UV_PROJECT_ENVIRONMENT=/opt/venvs/app` and keep `UV_LINK_MODE=copy` so the
  environment is self-contained and never lands in the read-only `/src`.
- Bake with `uv sync --frozen --no-default-groups --group build
  --no-install-project`.
- Set the entrypoint to `/opt/venvs/app/bin/pyinstaller` rather than
  `uv run ...`. `uv run` would still probe/sync the project at container start;
  the direct binary has no writable-project requirement.
- Update `build.sh` to stage `uv.lock` instead of `poetry.lock`.

**Alternative considered:** `uv run --frozen --no-sync` as the entrypoint. It
works, but makes the runtime depend on uv's environment resolution and the
read-only mount. The direct binary is the smaller failure surface.

### 8. Update the agent contracts in the same change

`agents/sonnet-worker.json` both lists Poetry commands as allowed and names
`poetry.lock` as protected. Leaving either stale would let a worker run a
command that no longer exists or edit the new lock without permission. Update
the allowed commands, the "run tools via" fact, and the protected-file list to
`uv.lock` in the same commit series.

## Risks / Trade-offs

- **Docker read-only mount vs uv's in-project default** -> use an absolute
  `UV_PROJECT_ENVIRONMENT` and a direct-binary entrypoint; acceptance is a real
  `packaging/docker/build.sh` run, not just a green test suite.
- **`uv sync` is exact and removes extraneous packages** -> document `uv sync`
  as the normal action and `uv sync --inexact` for local experiments. Do not
  rely on packages installed by hand surviving a sync.
- **`uv export` text changes between uv versions** -> pin 0.13.10 in CI and the
  image; the freshness job regenerates and diffs, so drift is visible.
- **Silent group drift** -> `default-groups` is explicit. Any new group must be
  added there on purpose; `uv sync --all-groups` is not used in CI.
- **Lock drift during conversion** -> verify the key pins against `poetry.lock`
  before deleting it: PySide6, pandas, numpy, gmpy2, pytest, pytest-cov,
  pytest-qt, black, isort, autoflake, mypy, vulture, PyInstaller, tzdata.
- **PyInstaller bundle regression on 3.14** -> a green suite does not prove the
  bundle. Run the Linux bundle and a tagless `release.yml` dispatch on the
  branch before deleting the Poetry files from the final tree.
- **Windows/macOS cannot be built locally** -> the tagless GHA dispatch is the
  acceptance check for those two platforms; do not claim them from a local test.
- **Docs/contract drift** -> finish with a repo-wide `grep` for Poetry names,
  excluding the historical plan, and update every hit or record why it stays.
- **Rollback** -> the whole migration lands on a feature branch. Reverting its
  commits restores `poetry.lock`, `poetry.toml`, and the Poetry workflows from
  git history; no data migration or irreversible state is involved.

## Migration Plan

1. **Baseline:** confirm `make gate` green under Poetry and record 1813 tests
   (already true on `master`).
2. **Metadata:** create a feature branch; add name/version; run the converter;
   review conversion; verify key locked versions; `uv sync`; run the gate.
3. **Local tooling:** switch the Makefile, regenerate `requirements.txt`, and
   verify `make gate` under uv.
4. **CI:** update the freshness job (`uv lock --check` + export), push the
   branch, and confirm the job is green.
5. **Release workflow:** switch install/build steps; run a tagless dispatch on
   the branch and verify all three platforms produce artifacts.
6. **Container:** update the Dockerfile/build.sh; run `packaging/docker/build.sh`
   and verify a fresh, runnable binary.
7. **Docs and contracts:** update all Poetry references and mark the old plan
   superseded.
8. **Cutover:** delete `poetry.lock`/`poetry.toml`, run the full gate and bundle
   checks one last time, then commit/merge. Never push directly to `master`.

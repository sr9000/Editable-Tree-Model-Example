# Proposal

## Why

The project's toolchain is Poetry end to end, and every provisioning step needs a working Poetry
install plus a Python interpreter with `pip`/`ensurepip` before anything can run. uv replaces both
with a single self-contained binary that can also install and select Python 3.14, so setup becomes
`uv sync` instead of a multi-step bootstrap. uv also resolves and installs substantially faster and
uses standard PEP 621/PEP 735 metadata instead of Poetry-specific tables.

## What Changes

- Replace `[tool.poetry]` metadata with PEP 621 `[project]` plus PEP 735 `[dependency-groups]`, and
  move the non-package/optional-group behaviour to `[tool.uv]` (`package = false`,
  `default-groups = ["test", "dev"]`, with `build` left opt-in).
- Add an explicit project name (`editable-tree-model`) and version. This is mandatory: the automated
  converter writes `name = ""` because the current `[tool.poetry]` table has no name, and uv rejects
  that as an invalid package name.
- Replace `poetry.lock` with `uv.lock`; delete `poetry.toml` (uv already defaults to an in-project
  `.venv`).
- **BREAKING** for contributor commands: `poetry install` → `uv sync`, `poetry run <cmd>` →
  `uv run <cmd>`, `poetry export` → `uv export`.
- Update the `Makefile` (`ui`, `lint`, `test`, `requirements`) to use uv, keeping the gate shape
  unchanged.
- Update CI (`no-reflection.yml`) to install a pinned uv, verify `uv.lock` with `uv lock --check`,
  and regenerate `requirements.txt` with `uv export` for the existing freshness check.
- Update the release workflow to install from `uv.lock` with the `build` group on Linux, Windows, and
  macOS instead of `pip install -r requirements.txt` plus a separately pinned PyInstaller.
- Update the containerised packaging path to a fixed absolute uv environment so it works with the
  read-only `/src` bind mount, and to an entrypoint that does not re-sync at run time.
- Keep `requirements.txt` as a generated artifact committed from `uv.lock`; it remains the
  cross-platform install input where a lockfile-native install is not wanted.
- Update the docs and agent contracts that name Poetry (`README.md`, `AGENTS.md`,
  `agents/sonnet-worker.json`, `.claude/skills/teamwork/SKILL.md`, `agents/repo-map.md`,
  `agents/pros-n-cons.md`, `agents/todo-n-fixme.md`, `packaging/README.md`).

Application behaviour is unchanged. The expected suite size stays at 1813 tests.

## Capabilities

### New Capabilities

None. This is a tooling and packaging migration; it changes no system behaviour, so it declares
`skip_specs: true` in `.openspec.yaml` instead of inventing a requirement.

### Modified Capabilities

None.

## Impact

- Dependency metadata: `pyproject.toml`, `uv.lock` (new), `poetry.lock` (removed), `poetry.toml`
  (removed), `requirements.txt` (regenerated).
- Build and test entry points: `Makefile`, `packaging/docker/Dockerfile`, `packaging/docker/build.sh`.
- CI and release: `.github/workflows/no-reflection.yml`, `.github/workflows/release.yml`.
- Documentation and agent contracts: `README.md`, `AGENTS.md`, `agents/sonnet-worker.json`,
  `agents/opus-manager.json` (if it repeats Poetry commands), `.claude/skills/teamwork/SKILL.md`,
  `agents/repo-map.md`, `agents/pros-n-cons.md`, `agents/todo-n-fixme.md`, `packaging/README.md`.
- No Python source changes and no test changes are expected. PyInstaller and the application code
  are unaffected; only how their environment is produced changes.

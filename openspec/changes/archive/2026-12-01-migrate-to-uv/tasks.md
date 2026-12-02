# Tasks

## 1. Baseline and tooling bootstrap

- [x] 1.1 Create the feature branch `migrate-to-uv` from current `master` and confirm `git status --short` is clean.
- [x] 1.2 Install pinned uv 0.13.10 on the workstation and confirm `uv --version` prints `uv 0.13.10`; install `migrate-to-uv` 0.12.0 for the conversion (`uvx migrate-to-uv==0.12.0 --version`).
- [x] 1.3 Record the baseline: run `timeout 1200 make gate` under Poetry and confirm the output ends `1813 passed`; save the key locked versions (`PySide6`, `pandas`, `numpy`, `gmpy2`, `pytest`, `pytest-cov`, `pytest-qt`, `black`, `isort`, `autoflake`, `mypy`, `vulture`, `PyInstaller`, `tzdata`) to a scratch file for comparison after conversion.

## 2. Dependency metadata conversion

- [x] 2.1 Add a temporary `name = "editable-tree-model"` and `version = "0.0.0"` to `[tool.poetry]`, run `uvx migrate-to-uv==0.12.0`, and confirm it reports `Successfully migrated project from Poetry to uv!` and creates `uv.lock`.
- [x] 2.2 Confirm `pyproject.toml` has `[project]` with the name/version, `requires-python = ">=3.14,<3.15"`, the same eight runtime dependencies, `[dependency-groups]` for `test`/`dev`/`build`, and `[tool.uv] package = false` with `default-groups = ["test", "dev"]`; confirm `build` is absent from `default-groups`.
- [x] 2.3 Compare `uv.lock` against the recorded Poetry versions and confirm every key pin matches; document any intentional difference in the change.
- [x] 2.4 Run `uv lock --check`, then `uv sync` and `QT_QPA_PLATFORM=offscreen uv run --locked pytest -q`; confirm `1813 passed`.
- [x] 2.5 Commit the metadata conversion (`pyproject.toml`, `uv.lock`; keep `poetry.lock`/`poetry.toml` in the tree until cutover) and confirm `git log -1 --oneline` names the step.

## 3. Local commands, Makefile, and developer docs

- [x] 3.1 Replace `poetry run` with `uv run --locked` in every Makefile recipe (`ui`, `lint`, `test`) and replace the `requirements` recipe with `uv export --format requirements.txt --no-hashes --no-emit-project --no-default-groups --output-file requirements.txt`; verify `make ui` and `make lint` complete without error.
- [x] 3.2 Run `make requirements`, confirm the normalized pin set still matches the committed file, and commit the regenerated `requirements.txt` with its new uv header/annotations.
- [x] 3.3 Update `README.md` install/run/test instructions to `uv sync` and `uv run`, including the Python 3.14 requirement and the generated-`requirements.txt` note; verify each documented command runs as written in a clean shell.
- [x] 3.4 Commit the local-tooling changes and confirm `git log -1 --oneline` names the step.

## 4. CI freshness job

- [x] 4.1 Update `.github/workflows/no-reflection.yml` to install pinned uv 0.13.10 via the setup-uv action, run `uv lock --check`, regenerate `requirements.txt` with the same export command as `make requirements`, and keep the `git diff --exit-code -- requirements.txt` failure.
- [x] 4.2 Push the branch and confirm the `lint` workflow's `requirements-current` job is green on the branch; record the run id and conclusion.
- [x] 4.3 Commit the CI change and confirm `git log -1 --oneline` names the step.

## 5. Release workflow

- [x] 5.1 Update `.github/workflows/release.yml` to replace `pip install -r requirements.txt` and the separate PyInstaller pin with `uv sync --frozen --no-default-groups --group build` and `uv run --frozen --no-sync pyinstaller`, keeping `actions/setup-python`; remove the now-duplicated `PYINSTALLER_VERSION` env var and its comment.
- [x] 5.2 Trigger a tagless `workflow_dispatch` on the branch and confirm all three build jobs are green and upload Linux, Windows, and macOS artifacts with non-zero sizes; record the run id.
- [x] 5.3 Commit the release-workflow change and confirm `git log -1 --oneline` names the step.

## 6. Containerised packaging

- [x] 6.1 Update `packaging/docker/Dockerfile` to install pinned uv from `ghcr.io/astral-sh/uv:0.13.10`, set `UV_PROJECT_ENVIRONMENT=/opt/venvs/app`, bake with `uv sync --frozen --no-default-groups --group build --no-install-project`, and set the entrypoint to `/opt/venvs/app/bin/pyinstaller`.
- [x] 6.2 Update `packaging/docker/build.sh` to stage `uv.lock` instead of `poetry.lock` and update its comments; verify the script still refuses a stale artifact and runs with the read-only `/src` mount.
- [x] 6.3 Run `packaging/docker/build.sh` and confirm it produces a fresh ELF binary larger than 20 MB; if no Docker daemon is available, report BLOCKED rather than claiming the container path works.
- [x] 6.4 Commit the container changes and confirm `git log -1 --oneline` names the step.

## 7. Documentation and agent contracts

- [x] 7.1 Update `AGENTS.md` §1 and the baseline snippet in `.claude/skills/teamwork/SKILL.md` to `uv sync` / `uv run` / `uv`-managed Python, and state the pinned uv version.
- [x] 7.2 Update `agents/sonnet-worker.json`: allowed commands, the "run tools via" fact, the targeted-test command, and the protected-file entry from `poetry.lock` to `uv.lock`; check `agents/opus-manager.json` for the same references.
- [x] 7.3 Update `agents/repo-map.md`, `agents/pros-n-cons.md`, `agents/todo-n-fixme.md`, `packaging/README.md`, and the README test section to name uv/`uv.lock`; update `plans/migrate-to-poetry.md` with a one-line "superseded by this change" note.
- [x] 7.4 Run a repo-wide `grep -rn "poetry"` excluding `.git`, `.venv`, `uv.lock`, and the historical plan; confirm every remaining hit is intentional (for example, the historical plan text) and record the list.
- [x] 7.5 Commit the documentation/contract updates and confirm `git log -1 --oneline` names the step.

## 8. Cutover and integration verification

- [x] 8.1 Delete `poetry.lock` and `poetry.toml`, then from a clean environment (`rm -rf .venv && uv sync --locked`) run `timeout 1200 make gate` and confirm `1813 passed` plus all lint/isolation checks.
- [x] 8.2 Confirm `uv lock --check` passes and `make requirements` leaves `requirements.txt` unchanged; confirm `uv export` normalized pins still match the recorded Poetry set.
- [x] 8.3 Build and smoke-test the Linux bundle (`uv sync --group build` + `uv run --frozen --no-sync pyinstaller --noconfirm --clean EditableTreeModel.spec`, then start the binary under `QT_QPA_PLATFORM=offscreen`), and confirm a final tagless GHA dispatch is green on the branch.
- [x] 8.4 Commit the cutover, open a PR into `master`, and confirm the PR is merged after review; never push directly to `master`.

## Workflow follow-up

- Archive this change with `openspec archive` after the PR is merged and the implementation has been verified.
- Keep the missing CI test-suite job as a separate tracked item in `agents/todo-n-fixme.md`; it is not part of this change.

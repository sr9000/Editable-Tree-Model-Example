# Tasks

## 1. Remove the redundant navigation surfaces

- [x] 1.1 Delete `documents/widgets/parent_level_bar.py` and remove `ParentLevelBar` from `documents/states/view_state.py`, `documents/composition/setup.py`, and `JsonTabNavigationController.on_current_changed`; verify `grep -rn "ParentLevelBar\\|parent_bar\\|parentBarHost" documents app ui tests` returns no live references.
- [x] 1.2 Remove `breadcrumbHost` and `parentBarHost` from `ui/json_tab.ui`, regenerate `ui/json_tab_ui.py` with `uv run pyside6-uic ui/json_tab.ui -o ui/json_tab_ui.py`, and verify the generated module imports and exposes neither host.
- [x] 1.3 Remove the permanent current-node message wiring from `documents/composition/setup.py` and delete `on_current_changed` from `documents/controllers/status.py`; verify no status path is written by `pytest tests/test_phase_5_3_status_bar_breadcrumb.py tests/test_json_tab_services.py` after those tests are updated.
- [x] 1.4 Remove the `show_permanent_message` callback from `JsonTab`, `documents/composition/{init,factory,dependencies}.py`, and the main-window tab host; verify the remaining status API is `show_status` only and the service tests pass.
- [x] 1.5 Add a frameless `QStackedWidget` to `MainWindow.statusBar` and make `TabLifecyclePresenter` add, switch, and remove each tab's breadcrumb page; verify a two-tab smoke test switches the current page and closing a tab removes it.

## 2. Build the comparison-path primitives

- [x] 2.1 Add `documents/controllers/navigation_paths.py` with typed key/index steps, a comparison-path record, relative-path extraction, and target-path application; verify unit tests cover object-key matching, array-index matching, mixed levels, and missing-step fallback.
- [x] 2.2 Add comparison-path state to `JsonTabNavigationController`: remember on parent-node jumps, reuse at the same anchor depth, re-base at a different depth, and clear on non-parent selection; verify controller tests cover same-depth reuse, level re-basing, and reset behavior.

## 3. Implement the segment menu and path-preserving jumps

- [x] 3.1 Add controller methods for immediate-sibling lookup, sibling availability, child availability, Go To This Node, Go To Prev/Next, Go To Sibling, and Go To Child; verify tests cover labels, boundary disabling, and filter clearing.
- [x] 3.2 Extend `ObjectChildPickerDialog` and `ArrayChildPickerDialog` with an optional initial selection and center the selected list item; verify picker tests assert the preselected name/index and scrolled selection.
- [x] 3.3 Rewrite `BreadcrumbBar._show_segment_menu` to expose Go To This Node, Go To Prev, Go To Next, Go To Sibling, and Go To Child in the specified groups, with no Copy Path; verify menu tests check order, labels, enabled states, and the absent Copy Path.
- [x] 3.4 Make direct breadcrumb clicks behave like Go To This Node, including comparison-path reset and history recording; verify a click test starts from a descendant and ends on the clicked ancestor.

## 4. Add the keyboard parent mode

- [x] 4.1 Add the active-parent depth, `Ctrl+Alt+Left`/`Ctrl+Alt+Right` handling, `Esc` exit, and the preserve flag around parent-node jumps; verify tests cover entering at the immediate parent, moving up/down, and escaping.
- [x] 4.2 Intercept plain `Up`/`Down` only while the parent mode is active and switch the active parent's previous/next sibling while preserving the remembered path; verify tests cover both ancestor-level and current-node sibling walks.
- [x] 4.3 Disable the parent mode while filtering with the existing "Clear filter to navigate" status; verify a filtered test confirms no mode starts and the filter guard message appears.
- [x] 4.4 Highlight the active parent segment and keep it visible when the line is capped; verify widget tests assert the active property and that a deep active segment remains rendered.

## 5. Move the status hint and finish the line rendering

- [x] 5.1 Move the type/size calculation from `documents/controllers/status.py` into the breadcrumb presentation layer and render it as a muted suffix after the current segment; verify text, object, binary, and URL-safe binary hint tests.
- [x] 5.2 Refactor breadcrumb capping from one hidden middle group to multiple overflow gaps so the active segment can be inserted between them; verify overflow tests cover a deep path with an active middle segment.
- [x] 5.3 Keep transient status messages working while the line is installed in `QStatusBar`; verify a test shows a message and then confirms the line returns after the message clears.

## 6. Update user and agent documentation

- [x] 6.1 Update the README navigation, status-area, and shortcut sections to describe the new line, parent mode, and path-preserving jumps; verify the documented keys match the event-filter tests.
- [x] 6.2 Update `agents/pros-n-cons.md` and `agents/repo-map.md` to remove the parent-level strip and describe the status-area line and comparison path; verify `grep -rn "parent-level strip\\|parent-level bar" README.md agents` returns no stale claims.

## 7. Integration verification

- [x] 7.1 Run targeted tests for every touched module group and confirm they pass together: `QT_QPA_PLATFORM=offscreen uv run --locked pytest -q tests/test_tree_navigation.py tests/test_tree_navigation_widgets.py tests/test_tree_navigation_smoke.py tests/test_phase_5_3_status_bar_breadcrumb.py tests/test_json_tab_services.py`.
- [x] 7.2 Run `timeout 1200 make gate` and confirm lint, reflection/isolation checks, and the full suite pass.
- [x] 7.3 Run `QT_QPA_PLATFORM=offscreen uv run --locked pytest --collect-only -q`, update the canonical test count in `AGENTS.md`, and re-run `timeout 1200 make gate`.
- [x] 7.4 Run `openspec validate parent-node-compare --type change --strict` and `openspec validate --specs`, and confirm both pass.

## Workflow follow-up

- Open a PR, wait for CI, squash-merge it, sync the tree-navigation spec, and archive the change.
- Publish a release only if the user asks for one.

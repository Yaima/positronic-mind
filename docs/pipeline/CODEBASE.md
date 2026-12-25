# Codebase map (generated 2026-10-29, rerun 2026-12-20, commit aa2eb89 on chore/pipeline-guard-fixes)

Phase 0. One layer has code: the workspace store (`src/positronic_mind/workspace/store.py`,
162 lines), merged to `main` by PR 1 (`4d61ee3`, 2026-12-20). The other six subpackages are
docstring-only. Everything else on disk is the SDLC pipeline (127 tracked `.md` files, 11 `.sh`),
its copies for four tools (`.claude/`, `.codex/`, `.gemini/`, `.github/agents/`), and the design
documents. `docs/proposal.md` is the design intent; this file records only what exists.

## Commands (from `docs/pipeline/pipeline.json:3-9`, verified against `pyproject.toml`)

Run from the repo root with the venv active (`source .venv/bin/activate`). Nothing else needs
to be running: no DB, no services.

| purpose | command | verified 2026-12-20 (Python 3.14.5) |
|---|---|---|
| test | `python -m pytest -q` | exit 0, 54 passed |
| one test file | `python -m pytest -q {file}` | exit 0, 53 passed on `tests/test_workspace_store.py` |
| lint | `python -m ruff check src tests` | exit 0 |
| typecheck | `python -m mypy` | exit 0, 9 source files |
| format | `python -m ruff format src tests` | not run (writes files) |
| security | `python -m pip_audit` | exit 0 |
| coverage | none (`coverage_cmd: ""`, `pipeline.json:9`) | n/a |
| tree hash | `bash docs/pipeline/enforcement/tree-hash.sh` | exit 0 (fixed in `aa2eb89`) |

Setup: `python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"`
(`pyproject.toml:16` dev extra = pytest>=8, ruff>=0.6, mypy>=1.10, pip-audit>=2.7).
CI (`.github/workflows/sdlc-check.yml:14-18`) runs Python 3.11 and upgrades pip and setuptools
before installing.

## Layout

```
src/positronic_mind/        7 subpackages; workspace/ has code, 6 are docstring-only
tests/                      2 files, flat
docs/
  proposal.md               design
  research-review.md        evidence base
  decisions.md              decision log (18 rows)
  pipeline/                 rules, roles, stages, templates, enforcement, CODEBASE.md
  features/workspace-store/       shipped (PR 1); state.json still says stage "pr"
  features/workspace-controller/  stage prd
  roadmaps/workspace.md     the store/controller split
  history/ethand-2024/      prior-art notes
  start/                    onboarding, per-tool setup
eval/suite/, eval/experiments/   .gitkeep only
values/values.example.md    fictional sample ledger
tasks/lessons.md            operator lessons file
scripts/                    .gitkeep only
.claude/ .agents/ .codex/ .gemini/ .github/agents/   pipeline skills, roles, hooks per tool
```

## Layers (dir → purpose → example file)

| dir | purpose | state | file |
|---|---|---|---|
| `workspace/` | global workspace store; controller to come | code | `src/positronic_mind/workspace/store.py:55` (`Store`) |
| `modules/` | faculty modules | docstring | `src/positronic_mind/modules/__init__.py:1` |
| `conscience/` | principle check (LLM, tighten-only) | docstring | `src/positronic_mind/conscience/__init__.py:1` |
| `veto/` | Cedar rules, AgentTrust ID bridge | docstring | `src/positronic_mind/veto/__init__.py:1` |
| `trace/` | decision event schema | docstring | `src/positronic_mind/trace/__init__.py:1` |
| `memory/` | episodes, graph, consolidation | docstring | `src/positronic_mind/memory/__init__.py:1` |
| `reader/` | web reading | docstring | `src/positronic_mind/reader/__init__.py:1` |

`workspace/__init__.py` re-exports the store's public names (`Store`, `Message`, `RecordEntry`,
`ModuleRegistration`, `RejectionError`, path and source constants) via `__all__`.

## Entry points

No executable entry point: no `[project.scripts]` in `pyproject.toml`, no `__main__.py`, no
`if __name__` under `src/`. Importable API: `positronic_mind.__version__`
(`src/positronic_mind/__init__.py:3`) and `positronic_mind.workspace` (`Store` and friends).

## Tests (framework, layout, run one file, examples)

- Framework: pytest (`pyproject.toml:16`), `testpaths = ["tests"]` (`pyproject.toml:31-32`).
- Layout: flat, `tests/test_<area>.py`; does not yet mirror `src/`.
- Naming: `def test_<R-ids>_<behavior>() -> None`, e.g.
  `test_R24_int_converted_to_float` (`tests/test_workspace_store.py:214`). R-ids in the name
  tie each test to the PRD.
- Fixtures: none, no `conftest.py`. Helpers are module-level functions
  (`_counter_clock`, `_perception_store`, `tests/test_workspace_store.py:29-38`).
- Table tests: `@pytest.mark.parametrize` with ids (`tests/test_workspace_store.py:194-199`).
- Run one file: `python -m pytest -q tests/test_workspace_store.py`.
- Examples: `tests/test_package.py:4`, `tests/test_workspace_store.py:41` (tracer test).
- Structural tests: the AST import check enforces stdlib-only, no I/O
  (`tests/test_workspace_store.py:124-125`).

## Conventions (pattern → example file:line)

| pattern | example |
|---|---|
| One exception type per layer for every rejection | `src/positronic_mind/workspace/store.py:20` (`RejectionError`) |
| Low-level errors converted at the boundary, `raise ... from` | `store.py:151-155` |
| Injected clock, default system time | `store.py:10`, `store.py:56` |
| Frozen, slotted dataclasses for values. Frozen is shallow: `Message.content` is `object` (any strict-JSON value, mutable), so a frozen `RecordEntry` does not protect its content | `store.py:24-30` |
| `Final` module constants | `store.py:12-17` |
| Content that is handed out is isolated by a JSON round trip: the store keeps `content_json` and decodes on every read. New code that hands out content it holds copies it the same way (`json.loads(json.dumps(...))`), never `copy.deepcopy` (RecursionError near 500 nesting levels on content the store accepts; H1) | `store.py:39-46,104-111`; `controller.py:38-40` |
| Validation in module-level private functions | `store.py:114-157` |
| Module docstring on every file | `store.py:1` |
| Explicit annotations (mypy strict) | `pyproject.toml:27` |
| Line length 100, target py311 | `pyproject.toml:22-23` |
| Instance data gitignored | `.gitignore:2-11` |
| Test files read-only for implementer | `.claude/hooks/guard-paths.sh:3` |
| Protected config and commands guarded | `.claude/hooks/guard-git.sh:2` |
| Agents end with `## Evidence` | `.claude/hooks/evidence-gate.sh:2-5` |
| Reviewer cannot read fix notes | `.claude/hooks/guard-reviewer-inputs.sh:2` |
| Human commits only from a terminal | `docs/pipeline/enforcement/pre-commit:14-19` |
| CI gate keys on `Feature: <slug>` | `.github/workflows/sdlc-check.yml:21-23` |

Logging, dependency injection beyond the clock, and auth: none exist yet. Module identity is
caller-asserted (accepted Phase 0 gap, `docs/decisions.md`).

## Data model (schema/migrations location)

No schema files, migrations, or ORM; `dependencies = []` (`pyproject.toml:13`). Nothing is
persisted. In memory:
- `Message(source, content, confidence, salience, timestamp)` (`store.py:24-30`).
- Record of `_StoredEntry` holding `content_json`, decoded fresh per read (`store.py:39-46`,
  `:159-160`).
- Reserved paths `workspace/error`, `workspace/quarantine` (`store.py:12-14`).
- Feature data model: `docs/features/workspace-store/data-model.md`.

Designed, unbuilt: semantic memory graph and value representation (`docs/proposal.md:97`,
`:108`); `.gitignore:5-11` reserves `memory/`, `trace/`, `*.db`, `*.sqlite`.

## External boundaries

None in code: no HTTP client, queue, or SDK under `src/`. The store imports only `json`,
`time`, `types`, `collections.abc`, `dataclasses`, `typing` (`store.py:3-8`).

Pipeline boundaries:
- GitHub `Yaima/positronic-mind`: `main` at `4d61ee3`; PR 2 open
  (`chore/pipeline-guard-fixes`, `aa2eb89`). PRs via `gh` (`pipeline.json:57`).
- CI: `sdlc-check` on `pull_request` (`sdlc-check.yml:5`); GitHub also runs Copilot code review
  (`gh run list`).
- PyPI: queried by `pip-audit`.

Planned (`docs/proposal.md:293`): local open-weight models, a robots.txt-honoring reader.

## Known gaps (things looked for and not found)

Rerun 2026-12-20. Dropped since 2026-12-19: filelock (closed; pip_audit exit 0 locally and in
CI on PR 1); "feature work uncommitted" (merged in PR 1); `tree-hash.sh` exit 1 on gitignored
excludes (fixed in `aa2eb89`, `tree-hash.sh` now uses `git rm --cached --ignore-unmatch`).

**Verified failures / open**

1. **No path for config-only PRs: open, now hit.** PR 2 (pipeline guard fixes, no feature)
   fails `sdlc-check`: "PR body needs a line: Feature: <slug>" (run 50662810990).
   `check-feature.sh` also exits 1 without `docs/features/<slug>/`. A config-only change
   cannot pass without a feature folder. `.github/**` is protected; a person decides the fix.
2. **Python version split: open.** Local tests run on 3.14.5; CI, ruff, and mypy pin 3.11
   (`pyproject.toml:23,26`, `sdlc-check.yml:14`). The decided `["3.11", "3.14"]` CI matrix is
   not applied. PR 1 passed on both, separately.
3. **`main` unprotected on GitHub: open.** `gh api .../rulesets` → `[]`;
   `branches/main/protection` → 404 "Branch not protected". `pre-commit` delegates
   people-control to server protection.
4. **Role logging: partly fixed.** `docs/pipeline/agent-runs.log` has 170 lines; since the
   `subagent-log.sh` change, role agents log by name (architect 4, code-reviewer 6,
   implementer 10, qa-engineer 4, requirements-analyst 16, test-writer 8, product-manager 2).
   120 entries are still `agent=unknown`; the recent ones are `stop` events for untyped
   subagents, which carry no role.
5. **`workspace-store/state.json` says stage `pr`** though PR 1 merged. The pipeline has no
   stage after `pr`; `/retro workspace-store` has not run.
6. **Store follow-ups open.** R1-3 to R1-8 are in `docs/features/workspace-store/tasks.md`.
   R3-1 (CI change outside the ticket, `review-log.md`) and QA-2 (`register_module` accepts
   non-str names, `qa-report.md:42`) are recorded only in those reports, not in `tasks.md`.

**Project instructions vs. disk**

No disagreements. The two stale Layout lines (tests "one file so far"; which subpackage has
code) were corrected in `AGENTS.md` on 2026-12-20. Every Repo-facts line checks out: stack and
src layout (`pyproject.toml:10,18-19`), tools (`:16,21,27`), no DB/queue/API (`:13`), `eval/`
`.gitkeep` only, `values.md` gitignored (`.gitignore:2`), no entry point, base branch main, PRs
via gh (`pipeline.json:48,57`).

**Not found / config**

- `pipeline.json` commands match `pyproject.toml`; nothing to propose. `test_globs`
  (`pipeline.json:10-15`) lists four layouts; only `**/test_*.py` and `**/tests/**` match.
- No `conftest.py`, fixtures, CHANGELOG, Makefile, Dockerfile.
- `/estimate` now has one shipped feature (`workspace-store`) to calibrate on.

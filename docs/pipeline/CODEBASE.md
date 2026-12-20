
# Codebase map (generated 2026-10-29, rerun 2026-12-19, commit 7e2c226 plus uncommitted work)

Phase 0 skeleton. Nine Python files totalling 13 lines of code: one version constant, seven
package docstrings, one test. Everything else on disk is the SDLC pipeline (93 tracked `.md`
files, 11 `.sh` hooks), the design documents, and two feature folders still at the `prd` stage
that are **untracked** (`git status` → `?? docs/features/workspace-controller/`,
`?? docs/features/workspace-store/`, `?? docs/roadmaps/`). `docs/proposal.md` is the design
intent; this file records only what exists.

## Commands (from `docs/pipeline/pipeline.json`, verified against `pyproject.toml`)

Run from the repo root with the venv active (`source .venv/bin/activate`). Nothing else needs
to be running: no DB, no services.

| purpose | command | verified 2026-12-19 |
|---|---|---|
| test | `python -m pytest -q` | exit 0, 1 passed |
| one test file | `python -m pytest -q {file}` | exit 0 on `tests/test_package.py` |
| lint | `python -m ruff check src tests` | exit 0, all checks passed |
| typecheck | `python -m mypy` | exit 0, 8 source files |
| format | `python -m ruff format src tests` | not run (writes files) |
| security | `python -m pip_audit` | exit 0 after the filelock fix (see Known gaps 1) |
| coverage | none (`coverage_cmd: ""`) | n/a |

Setup: `python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"`
(`pyproject.toml:16` dev extra = pytest>=8, ruff>=0.6, mypy>=1.10, pip-audit>=2.7).

## Layout

```
src/positronic_mind/   7 subpackages, docstring-only (13 LOC total)
tests/                 1 file, flat
docs/
  proposal.md          design (17 sections)
  research-review.md   evidence base
  decisions.md         decision log (10 rows, last 2026-10-29)
  pipeline/            SDLC machinery: rules, roles, stages, templates, enforcement
  features/            workspace-store/, workspace-controller/ (untracked, both stage prd)
  roadmaps/            workspace.md, the store/controller split (untracked)
  history/ethand-2024/ prior-art notes from an earlier project
  start/, experiments/ onboarding and experiment docs
eval/suite/            50-task baseline (empty: .gitkeep only)
eval/experiments/      experiment runs (empty: .gitkeep only)
values/values.example.md  fictional sample ledger
.claude/ .agents/      12 stage skills, 9 role agents, 8 hooks
```

## Layers (dir → purpose → example file)

One subpackage per architectural layer from `docs/proposal.md`. All seven are
docstring-only placeholders: no classes, functions, or types exist yet.

| dir | purpose | file |
|---|---|---|
| `workspace/` | global workspace, salience, controller (≤3 modules/tick) | `src/positronic_mind/workspace/__init__.py:1` |
| `modules/` | faculty modules | `src/positronic_mind/modules/__init__.py:1` |
| `conscience/` | principle check (LLM, tighten-only) | `src/positronic_mind/conscience/__init__.py:1` |
| `veto/` | Cedar rules, AgentTrust ID bridge | `src/positronic_mind/veto/__init__.py:1` |
| `trace/` | decision event schema | `src/positronic_mind/trace/__init__.py:1` |
| `memory/` | episodes, graph, consolidation | `src/positronic_mind/memory/__init__.py:1` |
| `reader/` | web reading | `src/positronic_mind/reader/__init__.py:1` |

Each body is exactly `"""<name> package. See docs/proposal.md."""`.

## Entry points

None. No `[project.scripts]` in `pyproject.toml`, no `__main__.py`, no `if __name__`
anywhere under `src/`. The only importable symbol is
`positronic_mind.__version__ = "0.0.1"` (`src/positronic_mind/__init__.py:3`).

## Tests (framework, layout, run one file, examples)

- Framework: pytest (`pyproject.toml:16`), `testpaths = ["tests"]` (`pyproject.toml:31-32`).
- Layout: flat. `tests/` holds one file and no subdirectories; it does not yet mirror `src/`.
- Naming: `test_*.py`, bare `def test_*() -> None` functions. Return annotations are required
  (mypy strict, `pyproject.toml:27`).
- Fixtures: none. No `conftest.py` exists anywhere in the repo.
- Run one file: `python -m pytest -q tests/test_package.py`.
- Examples: `tests/test_package.py:4` (the only test). No second test file exists to cite.
- `test_globs` in `pipeline.json:10-15` lists four layouts; only `**/test_*.py` and
  `**/tests/**` match anything on disk.

## Conventions (pattern → example file:line)

| pattern | example |
|---|---|
| Module docstring on every package | `src/positronic_mind/veto/__init__.py:1` |
| Explicit return annotations (mypy strict) | `tests/test_package.py:4` |
| Line length 100, target py311 | `pyproject.toml:22-23` |
| src-layout, setuptools find | `pyproject.toml:18-19` |
| Instance data gitignored, never committed | `.gitignore:2-11` (values.md, trace/, memory/) |
| Test files read-only for implementer | `.claude/hooks/guard-paths.sh:3` (`tests-readonly`) |
| Merge stays human; destructive cmds blocked | `.claude/hooks/guard-git.sh:2` |
| Agents must emit `## Evidence` + exit codes | `.claude/hooks/evidence-gate.sh:2-5` |
| Reviewer cannot read implementer fix notes | `.claude/hooks/guard-reviewer-inputs.sh:2` |
| CI gate keys on `Feature: <slug>` in PR body | `.github/workflows/sdlc-check.yml:21-23` |

Error handling, logging, DI, validation, and auth patterns: **none exist yet**; there is no
code to establish them. `workspace-store` will set the first ones (its PRD defines one shared
rejection exception type, R43, and an injected clock, R40).

## Data model (schema/migrations location)

No schema files, no migrations directory, no ORM. `dependencies = []`
(`pyproject.toml:13`). Nothing is persisted.

Designed but unbuilt:
- Workspace message: `source`, `content`, `confidence`, `salience`, `timestamp`
  (`docs/proposal.md:95`); refined in `docs/features/workspace-store/prd.md` (R4, R24, R40, R44:
  three caller-supplied payload fields plus store-set `source` and `timestamp`).
- Semantic memory: typed property graph with schema.org types plus custom Value, Policy,
  Preference, Commitment, Episode; derived-from edges; contradictions versioned
  (`docs/proposal.md:97`).
- Value representation: principle plus derived rules; the LLM check may only make a decision
  stricter (`docs/proposal.md:108`, `:127`).
- `.gitignore:5-11` reserves `memory/episodes/`, `memory/graph/`, `trace/`, `*.db`,
  `*.sqlite` for the stores when they land.

## External boundaries

None in code. Zero runtime dependencies; no HTTP client, queue, or SDK imported under `src/`.

Boundaries the pipeline itself crosses:
- GitHub: `origin → github.com/Yaima/positronic-mind`, `main` only, at `7e2c226`
  (`git ls-remote origin`); PRs via `gh` (`pipeline.json:57`); gate in
  `.github/workflows/sdlc-check.yml`.
- PyPI: `pip-audit` queries it (`pipeline.json:7`).

Planned (`docs/proposal.md:293`): local open-weight models via llama.cpp, and a
robots.txt-honoring web reader. Neither exists.

## Known gaps (things looked for and not found)

Rerun 2026-12-19. Dropped since the 2026-11-03 run: "no feature exists" (two now do).

**Verified failures**

1. **`security_cmd` failed: fixed 2026-12-19.** `python -m pip_audit` exited 1 on 30 CVEs in
   `filelock 4.2.4`, an orphan in the venv (`Required-by:` empty; not in `pyproject.toml:13,16`).
   Upgraded to 4.7.0; the audit now exits 0. It is a local venv fix only: a fresh venv may pull
   a vulnerable filelock again, and CI installs its own.
2. **Python version split: open.** Tests run on 3.14.5 (`.venv`); ruff, mypy, and CI pin 3.11
   (`pyproject.toml:23,26`, `.github/workflows/sdlc-check.yml:14`). Decided 2026-11-02: add a
   CI matrix over `["3.11", "3.14"]` with `fail-fast: false`. Not applied; the workflow still
   has one `python-version`. `.github/**` is protected config, so a person applies it.
3. **`main` is unprotected on the server: open.** `gh api .../rulesets` → `[]`;
   `branches/main/protection` → 404 "Branch not protected", on a public repo.
   `docs/pipeline/enforcement/pre-commit:20-21` delegates people-control to that protection.
   `sdlc-check` triggers only on `pull_request` (`sdlc-check.yml:5`); `gh run list` is empty.
4. **No path for config-only changes: open.** `check-feature.sh:10` exits 1 without
   `docs/features/<slug>/`, and `sdlc-check.yml:22-23` exits 1 without `Feature: <slug>` in the
   PR body. A CI-, hook-, or config-only PR cannot pass without a fabricated feature folder.
5. **Role logging mostly unresolved: open, fix pending.** `docs/pipeline/agent-runs.log`
   (gitignored, `.gitignore:40`) has 92 lines: 78 `agent=unknown`, 12 `requirements-analyst`,
   2 `product-manager`. The uncommitted diff to `.claude/hooks/subagent-log.sh` changes the
   transcript scan from `head -c 20000` to `head -n 40` and logs `raw_agent_type` whenever
   `agent_type` is empty; whether it lowers the unknown count is unverified until a subagent
   runs with it.
6. **Feature work is uncommitted.** Both feature folders and the roadmap (Nov 3–9 history in
   each `state.json`) exist only in this working tree. `origin/main` does not contain them.

**Project instructions vs. disk**

No disagreements. Every Repo-facts line in `AGENTS.md` checks out: stack and src-layout
(`pyproject.toml:10,18-19`); pytest / ruff / mypy strict (`pyproject.toml:16,21,27`); no DB,
queues, or API layer (`pyproject.toml:13`); seven subpackages present; `tests/` flat with one
file; `eval/suite/` and `eval/experiments/` `.gitkeep` only; `values.md` gitignored
(`.gitignore:2`); no entry point; base branch main, PRs via gh (`pipeline.json:48,57`).

**Not found / unmeasurable**

- `pipeline.json` commands match `pyproject.toml`: no config change to propose.
  `coverage_cmd` and `min_coverage_percent: 0` are deliberately unset.
- No feature has passed `prd`, so `/estimate` has no shipped history to calibrate on and
  `architect`, `test-writer`, `implementer`, `code-reviewer`, `qa-engineer` have never run here.
- No `conftest.py`, fixtures, CHANGELOG, Makefile, or Dockerfile.

# QA report: workspace-store (2026-12-19, commit 1d7c728 plus uncommitted docs/features changes)
QA: PASS
Tree: bf0a394d48b6d06e2c8b5468ba5f365f6bc8f2d8

Driven through the public surface (`positronic_mind.workspace`: `Store`, `register_schema`, `register_module`, `write`, `engine_write`, `record`, `candidates`, `modules`) by two scratch scripts in the scratchpad (outside the repo, deleted after the run). `git status --short` shows no new files from QA. Review precondition: `review-log.md` last verdict line is `VERDICT: APPROVE` (line 2189).

Suite and gates, run this session: `python -m pytest -q` 54 passed (exit 0); `python -m ruff check src tests` all checks passed; `python -m mypy` no issues in 9 source files.

| R-id | criterion | steps | expected | observed | result |
|---|---|---|---|---|---|
| R1 | register, read declarations back | register `perception` writes `perception/language`, subs `memory/working`; read `store.modules` | both sets readable | `ModuleRegistration(writes={'perception/language'}, subscribes={'memory/working'})` | pass |
| R2 | triple validated | payload missing `salience`; payload with `source`; with `timestamp`; action `amend` | each rejected | all `RejectionError` | pass |
| R3 | unknown path | write to `unknown/path` | rejected | rejected | pass |
| R4 | five fields | `Message.__dataclass_fields__` | source, content, confidence, salience, timestamp, no sixth | exactly those five | pass |
| R15 | single ordered record incl. reserved | module write, engine writes to error and quarantine | all in write order | present in order | pass |
| R16, R32 | memory only | run all scripts; `git status --short` | no new files | none | pass |
| R22, R41 | reserved record-only; derived view | read `candidates` twice | reserved absent, equal both reads | 0 reserved entries, reads equal, present in `record`; no mutator on the view | pass |
| R24 | range, int to float, bool | 1.4, -0.1, True, False, "a", NaN, inf, 10**400, None; 0.0/1.0; 1/0 | reject; accept; int becomes float | rejected; accepted; recorded `float` 1.0 and 0.0 | pass |
| R37 | undeclared path | module declared `perception/language` writes `cognition/plan` (schema exists) | rejected, record unchanged | rejected | pass |
| R38 | reserved schemas, module blocked | engine write to `workspace/error`; module declaring it writes there | engine ok; module rejected | as expected | pass |
| R39 | engine entry point | engine writes `perception/language`; engine writes `amend` to error | rejected | rejected | pass |
| R40, R30 | injected clock, determinism | replay same sequence into two stores with separate counters; inspect signatures | identical records; no `timestamp` parameter | records equal, timestamps 0.0..3.0; signatures have no timestamp | pass |
| R42 | re-register replaces | `perception` re-registered with `writes=[cognition/plan]` | old path rejected, new accepted | as expected (the store holds no other per-module state) | pass |
| R43 | single exception type | every cause above | `RejectionError` each time | `RejectionError` for every listed cause | pass |
| R44 | source set by store | read `source` after module and engine writes | `perception`; engine identifier | `perception`; `engine` | pass |
| R46 | registration | write before registration rejected; after registration accepted; register reserved path | per PRD | as expected | pass |
| R47 | actions | `post` accepted; `amend` rejected on module and engine paths | per PRD | as expected | pass |
| R48 | schema set once | register `perception/language` twice | second rejected | rejected, first still in force | pass |
| R49 | reserved engine name | register module `engine` | rejected | rejected | pass |
| R50 | strict JSON | object(), set, NaN, inf, `{1:"a"}`, nested int key, None key, bytes; tuple; caller mutates after write; nesting 5,000 (list and dict), also 10,000, 100,000, 1,000,000 | rejected; `[1,2]`; copy kept; recorded or `RejectionError` | all rejected; tuple became `[1, 2]`; record unchanged by later mutation; 5,000 to 100,000 recorded, 1,000,000 rejected, never another exception | pass |
| R51 | reads are copies | mutate `content` taken from `record` and from `candidates`, read again | original returned | original returned both times | pass |
| R27, R28 | mypy, ruff | commands above | exit 0 | exit 0 | pass |
| R29 | no runtime deps | `pyproject.toml:13`; imports in `store.py:3-8` | `dependencies = []`, stdlib only | confirmed | pass |
| R31 | sync, no threads | grep for thread, async, Lock | none | none found | pass |
| R34 | provable with fakes | `python -m pytest -q` | exit 0 | 54 passed | pass |

### Defects (severity per review-standards.md)

None blocking. Two minor observations, outside what the PRD states (all type-annotated inputs are `str`), recorded for the product owner rather than as failures:

- QA-1 (minor): non-hashable `path` (for example a list) passed to `write` or `register_schema` raises `TypeError`, not `RejectionError`. R43 says "every rejection"; the PRD does not list wrongly typed arguments as a cause. Input: `s.write("perception", ["x"], "post", payload)`; current output: `TypeError`; if R43 is meant to cover this, expected `RejectionError`. Candidate for `tasks.md` Follow-ups.
- QA-2 (minor): `register_module` accepts non-`str` names and write paths (`register_module(None, [], [])` and `register_module("m", [5], [])` succeed). The PRD does not require a check. Same follow-up note.

### Exploratory notes

Tried: unhashable path and action; payload that is a list; non-str module name and writes; a schema declaring `amend` (still rejected on write by the Phase 0 rule); module writes to a reserved path with the declaration present; NaN, inf, and 10**400 for salience; dict keys of int and None at depth; bytes as content; nesting up to 1,000,000 levels, checking that the later `record` read still works (it did); frozen `Message` assignment (`FrozenInstanceError`). Only QA-1 and QA-2 surfaced.

### Environment

Python venv `.venv` at the repo root, `python -m pytest -q`, no services needed. No browser or UI: the feature is an in-process library with no CLI, API, or UI (PRD "Rollout").

## Evidence

- Read: `docs/features/workspace-store/prd.md` (all rows), `review-log.md` (verdict grep, line 2189), `state.json`, `src/positronic_mind/workspace/store.py:1-162`, `__init__.py`, `docs/pipeline/rules/grounding.md`, `pyproject.toml:13` (via grep).
- Commands: `python -m pytest -q` exit 0 (54 passed); `python -m ruff check src tests` exit 0; `python -m mypy` exit 0; scratch scripts run (output quoted in the table), exit 0, then deleted; `git status --short` shows only the three docs/features files that were already modified.
- Denied: `bash docs/pipeline/enforcement/tree-hash.sh` was blocked by `.claude/hooks/guard-git.sh`; I did not work around it.
- Not found: any new `*_test.go` or other file from QA; any thread, async, lock, or random import in `store.py`.

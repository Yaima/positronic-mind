# QA report: workspace-store (2026-12-19, commit 9760a78 plus uncommitted working tree)
QA: PASS
Tree: e54449a38f98423e8c2524a4099cff7ab81ab991 (computed by the tree-hash.sh recipe with the `docs/features` exclude only; the script itself exits 1 because `git add` refuses its excluded path `docs/pipeline/agent-runs.log`, which is gitignored. See Defects QA-1.)

Driven through the public surface (`positronic_mind.workspace`: Store, register_schema, register_module, write, engine_write, record, candidates, modules) by a scratch script in the scratchpad, since deleted from the repo's concern (never in the repo). No new files in `git status --short`.

| R-id | criterion | steps | expected | observed | result |
|---|---|---|---|---|---|
| R1 | register, read declarations back | register `perception` writes `perception/language`, subs `memory/working`; read `store.modules` | both sets readable | ModuleRegistration(writes, subscribes) as declared | pass |
| R2 | schema/action/payload validation | payload missing fields; `source` key; `timestamp` key; action `amend` | each rejected | all RejectionError | pass |
| R3 | unknown path | write to `unknown/path` | rejected | rejected | pass |
| R4 | five fields only | read message fields | source, content, confidence, salience, timestamp | exactly those five | pass |
| R15 | single ordered record incl. reserved | module write + engine writes to error and quarantine | 3+ in write order | order 0.0,1.0,2.0,3.0 timestamps, both reserved present | pass |
| R16/R32 | memory only, no files | run; `git status --short` | no new files | none | pass |
| R22/R41 | reserved record-only; candidates derived | read candidates twice | error/quarantine absent, same both reads | only `perception/language` entries, identical | pass |
| R24 | range, int to float, bool | 1.4, -0.1, True, "a", NaN, 10**400, None; 0.0/1.0; 1/0 | reject / accept; int becomes float | rejected; accepted; recorded 1.0/0.0 as float | pass |
| R37 | undeclared path | write to `cognition/plan` | rejected | rejected | pass |
| R38/R39 | reserved paths | module declaring `workspace/error` writes it; engine writes error/quarantine; engine writes non-reserved; engine `amend` | module rejected; engine ok; others rejected | as expected | pass |
| R40/R30 | clock, determinism | two stores, own counter clocks, same writes | equal records | equal | pass |
| R42 | re-registration replaces | register `x` a/b then c/d | a/b rejected, c/d accepted | as expected | pass |
| R43 | single exception type | every cause above | RejectionError | RejectionError each time (exception: non-str path, see exploratory) | pass |
| R44/R49 | source set by store; engine name reserved | engine write; register `engine` | source `engine`; registration rejected | as expected | pass |
| R46/R48 | schema registration | register `workspace/error`; re-register `a/b`; write before registration | rejected; rejected; rejected | as expected | pass |
| R47 | action set | `post` ok, `amend` rejected, on `cognition/plan` declaring amend and on reserved paths | Phase 0 only post | `amend` rejected | pass |
| R50 | strict JSON content | object(), set, NaN, inf, `{1:"a"}`, nested int key; tuple; caller mutation; depth 5000 and 100000 | reject / `[1, 2]` / unchanged / recorded or RejectionError | as expected; depth 5000 list and dict accepted, 100000 dict rejected, 100000 list accepted; reads still work | pass |
| R51 | immutable reads | mutate content from record and candidates, re-read | original | original | pass |
| R27/R28/R29/R31/R34 | mypy, ruff, no deps, sync, suite | `pytest -q`, `ruff check src tests`, `mypy`, grep `dependencies` | exit 0, `dependencies = []` | 54 passed; ruff and mypy clean; `pyproject.toml:13` empty | pass |

### Defects (severity per review-standards.md)
- QA-1 (minor, pipeline tooling, not the feature): `docs/pipeline/enforcement/tree-hash.sh` exits 1 silently in this repo because its `:(exclude)docs/pipeline/agent-runs.log` pathspec names a gitignored file, which makes `git add` fail. CI that relies on the script cannot produce a hash here. For human attention.
- QA-2 (minor, out of PRD contract): passing a non-str `path` (e.g. a list) to `write` raises a raw `TypeError` instead of `RejectionError` (unhashable in `store.py` `path not in registration.writes`). R43 says every rejection raises one type; the path is a type violation, not a stated cause. Suggested follow-up for test-writer: `Store.write("perception", ["a"], "post", payload)` expects `RejectionError`, or document it as out of scope.

### Exploratory notes
Tried: NaN, huge int, None as salience; non-mapping payload; unregistered module; `None` action; non-hashable path (QA-2); frozen Message assignment (FrozenInstanceError); writing to the read-only `modules` mapping (TypeError); content nested 100000 deep as list and dict; mutating content returned by record and candidates.

### Environment
Python venv `.venv`, `python -m pytest -q` from the repo root; nothing else running.

## Evidence
- Read: `docs/features/workspace-store/prd.md` (R rows), `review-log.md` (`VERDICT: APPROVE` at :2138), `src/positronic_mind/workspace/store.py`, `__init__.py`.
- Commands: scratch script run in the scratchpad (exit 0); `python -m pytest -q` 54 passed; `ruff check src tests` pass; `mypy` pass; `tree-hash.sh` exit 1 (cause diagnosed above); temp-index `git add` plus `git write-tree` gives e54449a.
- Not found: any new file from QA in `git status --short`; no browser UI involved.

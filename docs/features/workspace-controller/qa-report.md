# QA report: workspace-controller (2026-12-23, commit f932b30 plus uncommitted round-4 working tree)
QA: PASS
Tree: 1c4bdc69928ed4ae880f7b408a4e96ff9b9c66c2

Surface: this is a Phase 0 in-process library with no CLI, API or UI (AGENTS.md "No entry point yet"), so the public surface is `positronic_mind.workspace` (`Controller`, `Store`). Every row was driven through that import surface by a scratch script outside the repo. No browser applies. The review-log round 4 Tree matches the tree checked here.

| R-id | criterion | steps | expected | observed | result |
|---|---|---|---|---|---|
| R5 | highest raw salience wins | post 0.2, 0.9, 0.4; tick | 0.9 delivered | all three modules receive the 0.9 message | pass |
| R6 | delivery to every module, quarantined included | quarantine_after=1, module raises, then new winner | quarantined inbox holds winner | holds 1 message | pass |
| R7 | at most cap execute | 8 modules, cap 3 | exactly 3 | 3 ran, in registration order | pass |
| R8 | rank by aged salience; unsubscribed input not unread | modules subscribed only to an unrelated path | not selected | only the subscriber ran | pass |
| R9 | aged key only for selection | covered by R13 simulation (key not observable from public API) | aged module eventually runs | runs at tick 10 for age_weight 0.1 | pass |
| R10, R11, R20, R36, R56 | constructor validation and defaults | cap 0, age_weight -0.1/inf/nan, quarantine_after -1, max_inbox -1 | `RejectionError`; defaults 3, 0.1, 3, 64 | all rejected; defaults match | pass |
| R12 | age_weight 0.0 is unaged | one 0.1 module vs fresh 1.0 competitors, 100 ticks | never runs | never ran | pass |
| R13 | starvation bound | (0.1, cap 1, n 3), (0.25, cap 1, n 4), (0.1, cap 3, n 6) | within ceil(1/aw)+ceil((n-1)/cap)+1 | ran after 10, 6 and 0 ticks; bounds 13, 8, 13 | pass |
| R14 | exec drains and resets; waiter gains one | two modules, cap 1 | A: 0 and empty; B: 1 and 1 message | matches | pass |
| R17 | failure recorded, tick continues | middle of 3 raises `ValueError("bad")` | `workspace/error` content, conf 1.0, sal 0.0; 3rd runs | exact content; third ran | pass |
| R17 | malformed return | module returns `5` | error recorded, count 1 | recorded, count 1 | pass |
| R18 | consecutive only | fail, fail, ok, fail, fail, fail (threshold 3) | quarantined only after the last | quarantined only then, 1 quarantine message | pass |
| R19 | quarantine record | threshold 1 | content `{module, consecutive_failures}`, conf 1.0, sal 0.0 | exact | pass |
| R20 | quarantine_after=0 disables | module raises 30 times | never quarantined, 30 errors, 0 quarantine messages | matches | pass |
| R21 | re-registration | 20 ticks quarantined, then re-register | not selected, then selectable with failures 0; re-register to unmatched subscription keeps inbox, ticks_unread 0 | matches | pass |
| R22 (store, delivery) | reserved paths never delivered | inspect inboxes after failures | none | none | pass |
| R23 | tie-breaks | equal salience, earlier timestamp; equal keys, cap 1 | earlier message / earlier-registered module | matches | pass |
| R25 | wins once | repeated ticks | not a candidate again; record keeps it | matches | pass |
| R26 | tick with no candidate | unread input, no new write | module still executes; aging proceeds | executed | pass |
| R30 | determinism | replay identical 20-write sequence twice | identical records | identical | pass |
| R35 | bounded inbox | max_inbox 2, never-executing module, both cases | unsubscribed dropped first; else oldest subscribed; record keeps all | ids [2,4] and [3,4]; record has all | pass |
| R36 | 0 is unbounded | 200 winners | 200 held | 200 | pass |
| R52 | registration, callable args | `Store.modules`; module with two inbox messages | listed; tuple of `RecordEntry`, oldest first | matches | pass |
| R53 | apply semantics | two valid; valid, undeclared, valid; raise; generator that raises; 2-tuple | source is module; stops at first rejection (1 applied, error, count 1); none applied otherwise | matches | pass |
| R54 | writes compete next tick | module writes 1.0 during tick 1 | old wins tick 1, new wins tick 2 | matches | pass |
| R55 | copies | first module mutates content | second sees original | original | pass |
| R57 | unprintable exception | `__str__` raises | message `"<unprintable>"`, tick returns | matches | pass |
| R27, R28 | mypy strict, ruff | `python -m mypy`, `python -m ruff check src tests` | exit 0 | "Success: no issues found in 10 source files"; "All checks passed!" | pass |
| R29, R31, R32 | stdlib only, no threads, no files | read `controller.py` imports (json, math, collections.abc, dataclasses); `git status --short` | none | only json/math/stdlib; no new files | pass |
| R33 | ablation values | age_weight 0.0, quarantine_after 0, max_inbox 0 exercised above | guards disabled | each behaved as disabled | pass |
| R34 | suite passes | `python -m pytest -q` | exit 0 | 111 passed | pass |

R15/R16/R24 and the other Store-owned requirements are out of scope here (store PRD).

### Defects
None.

### Exploratory notes
- A module writing `workspace/error` is rejected and recorded as that module's failure (RejectionError).
- Module returning non-JSON content (`object()`) or NaN salience: store rejects, recorded as module failure, tick completes.
- `KeyboardInterrupt` in a module propagates out of `tick()` (only `Exception` is caught). Reasonable and not covered by the PRD.
- A module that calls `controller.tick()` re-entrantly does not crash. R31 does not define re-entrancy. Observation only.
- `register("engine", ...)` is rejected. `state("unknown")` raises `KeyError`. An empty tick with no modules is a no-op.
- The R13 simulation does not cover the quarantine-then-re-register and max_inbox=1 alternating scenarios. The unit suite owns those. Nothing for Follow-ups.

### Environment
macOS, venv at `.venv` (Python 3.14, per review-log; no 3.11 interpreter was available for this run). `pip install -e ".[dev]"` already in place. Nothing else needed to run. Scratch scripts `qa.py` and `ex.py` are in the session scratchpad, not the repo. `git status --short` shows no new files from QA.

## Evidence
- Read: `docs/features/workspace-controller/prd.md` (requirements and NFR tables), `review-log.md` (round 4 VERDICT: APPROVE, Tree 1c4bdc69...), `src/positronic_mind/workspace/controller.py:1-178`, `src/positronic_mind/workspace/__init__.py`, `src/positronic_mind/workspace/store.py` (symbol list).
- Commands (exit 0): `python -m pytest -q` (111 passed); `python -m ruff check src tests`; `python -m mypy`; `python scratchpad/qa.py` (all PASS, `FAILS: []`; four rows needed script fixes, my scratch bugs, not product defects); `python scratchpad/ex.py`; `bash docs/pipeline/enforcement/tree-hash.sh` gives 1c4bdc69928ed4ae880f7b408a4e96ff9b9c66c2.
- Looked for and not found: new `*_test.go` or other QA files in the repo; third-party imports in `controller.py`.

# QA report: workspace-controller (2026-12-23, commit abfe02e plus uncommitted working tree)
QA: PASS
Tree: 454843f1c9f556cc067629bdd3bd9684a62cd86b

Rerun on the branch approved in review round 3 (`review-log.md`, `VERDICT: APPROVE`, same Tree). Driven through the public surface (`Store` plus `Controller.register/tick/state`) by scratch scripts in the session scratchpad (outside the repo, deleted from consideration; nothing added to the repo). No UI or API exists, so browser checks do not apply.

| R-id | criterion | steps | expected | observed | result |
|---|---|---|---|---|---|
| R5, R25 | highest raw wins, wins once | post 0.4, 0.9, 0.2; tick twice | tick 1 delivers 0.9; tick 2 delivers 0.4; record keeps all 3 | inbox batches [[0.9],[0.4]]; 3 in record | pass |
| R6 | quarantined module still receives | quarantine_after=1, failing module a, b, c | a quarantined, still gets delivery | a quarantined with 1 inbox message; c (other path) held 2 | pass |
| R7 | cap | 8 modules, default cap | 3 execute | 3 | pass |
| R8 | rank, unsubscribed not selected | cap 2, A/B/C hold 0.5/0.8/0.3 on p, U subscribes elsewhere | 2 execute; U never | A,B ran; U not (weak: A,B,C tie on inbox contents, so ranking by distinct aged values is covered by the unit suite only) | pass |
| R10, R11, R20, R36, R56 | constructor validation and defaults | cap 0; age -0.1, inf, nan; quarantine -1; inbox -1; omit all | rejected; defaults 3, 0.1, 3, 64 | all RejectionError; defaults match | pass |
| R13 | starvation bound | low 0.1 message held, fresh 1.0 on p every tick; (cap,aw,n) = (1,.1,3), (1,.25,3), (3,.1,6), (3,.1,8), (2,.5,5) | runs by ceil(1/aw)+ceil((n-1)/cap) (+1) | ticks 11, 6, 10, 11, 4 vs bounds 13, 7, 13, 14, 5 | pass |
| R14, R26 | aging, no-candidate tick | cap 1, 3 modules, tick with candidate then without | unselected gain 1 each tick; nothing delivered on empty tick | ticks_unread [0,1,1] then [0,0,2]; inboxes unchanged by empty tick | pass |
| R17, R19, R57 | failure record, quarantine record, unprintable | ValueError("bad") x3; exception whose `__str__` raises | exact error content, conf 1.0, sal 0.0; quarantine content `consecutive_failures` 3; `"<unprintable>"` | exact matches; 1 quarantine event; message `<unprintable>` | pass |
| R18 | consecutive only | fail,fail,ok,fail,fail then fail | not quarantined after 2; quarantined on 3rd consecutive | as expected | pass |
| R20 | quarantine_after=0 | always-failing module, 20 ticks | never quarantined, no event | 0 events, selectable | pass |
| R21 | re-registration | quarantine, 5 idle ticks, re-register | stays out; then selectable, failures 0 | as expected, ran next tick | pass |
| R23 | selection tie | equal clock, cap 1, a then b | earlier-registered runs | a | pass |
| R30 | determinism | identical 15-tick run twice with failing module | identical `repr(record)` | equal | pass |
| R35, R36 | inbox bound; unbounded | max_inbox 2, non-executing module, 3 winners (p, o, o); max_inbox 0 with 200 | oldest dropped; record keeps all; 200 held | inbox [0.8,0.7], 3 in record; 200 held | pass |
| R52, R53 | return handling | two valid writes then rejected path then valid; None, "ab", `[("p",POST)]` returns | stop at rejection, earlier writes stay; malformed return recorded, none applied | 2 writes kept, 3rd not applied, RejectionError recorded; TypeError, ValueError, ValueError recorded | pass |
| R54 | candidate timing | module writes 1.0 in tick 1 | not a tick-1 candidate | record order old, new; only index 0 won in tick 1 | pass |
| R55 | copies | first module mutates delivered content | second sees original | {'k': 1} | pass |
| R27, R28, R29, R34 | gates | pytest, ruff, mypy, pyproject, imports | green; no deps | 109 passed; ruff and mypy clean; `dependencies = []`; only stdlib and store imports | pass |
| R31, R32 | single thread, no instance data | grep controller.py; git status | no thread/async/files | none; status shows only source, tests, docs | pass |
| R12, R33 | disabling values | age_weight 0 in R8 run; quarantine_after 0, max_inbox 0 runs | guards off | behaved as raw ranking; no quarantine; unbounded | pass |

### Defects
None.

### Exploratory notes
- Returns of None, a string, or a 2-tuple each recorded as a failure (TypeError or ValueError) and the tick completed.
- A tick with no modules registered and none with candidates ran without error.
- A module whose only subscribed message was consumed ends at `ticks_unread` 0.
- My first scripted R5, R8 and R13 scenarios were wrong (a second tick legitimately delivers the next winner; the low message was never delivered under competition). They were fixed and rerun; results above are from the reruns.
- Not tried: Python 3.11 specifically (review round 3 flagged this for CI); local interpreter used.

### Environment
Local Python venv, `PYTHONPATH=src python3 -I`, injected counter clock. Nothing else running. Tree hash after the run is unchanged and `git status --short` shows no scratch files from QA.

## Evidence
- Read: `prd.md` requirement table, `src/positronic_mind/workspace/controller.py:1-173`, `store.py:1-162`, `workspace/__init__.py`, `review-log.md` (round 3 verdict and Tree), previous `qa-report.md`.
- Ran: scratch drivers (`qa.py` and `r13.py` in the scratchpad), exit 0 each, output quoted above; `python -m pytest -q` 109 passed; `python -m ruff check src tests` exit 0; `python -m mypy` exit 0; `bash docs/pipeline/enforcement/tree-hash.sh` gives 454843f1c9f556cc067629bdd3bd9684a62cd86b before and after.
- Looked for and not found: threads, async, randomness, file writes in controller.py; new test files from QA in `git status --short`.

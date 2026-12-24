## workspace-controller

Feature: workspace-controller

PRD: `docs/features/workspace-controller/prd.md`
Spec: `docs/features/workspace-controller/spec.md`
Review: `docs/features/workspace-controller/review-log.md` (final: VERDICT: APPROVE, round 4)
QA: `docs/features/workspace-controller/qa-report.md` (QA: PASS)

The tick half of the Phase 0 global workspace (`src/positronic_mind/workspace/controller.py`), on top of the shipped store. Each tick: the highest raw-salience candidate wins and is delivered (as its own copy) to every registered module's inbox; at most `max_modules_per_tick` modules execute, ranked by aged salience; module failures are recorded on `workspace/error` and the tick completes; consecutive failures quarantine a module until it re-registers; every inbox is bounded. Each guard has a disabling value (`age_weight = 0.0`, `quarantine_after = 0`, `max_inbox = 0`), so the Phase 6 ablation needs no code change. With this, `docs/proposal.md:239`'s module test ("the highest-salience message wins each cycle and reaches every module") holds.

### Requirements
- [x] R5 highest raw salience wins the tick
- [x] R6 winner delivered to every registered module, quarantined included
- [x] R7 at most `max_modules_per_tick` modules execute
- [x] R8 modules ranked by aged salience over subscribed unread input only
- [x] R9 aged key `best raw + age_weight × ticks_unread`, selection only, compared exactly
- [x] R10 `max_modules_per_tick` constructor parameter, default 3, `>= 1`
- [x] R11 `age_weight` constructor parameter, default 0.1, `>= 0.0`
- [x] R12 `age_weight = 0.0` is unaged ranking
- [x] R13 starvation bound `ceil(1/age_weight) + ceil((n−1)/cap)`, six simulated scenarios
- [x] R14 per-module `ticks_unread`; execution drains the whole inbox
- [x] R17 module failure recorded on `workspace/error`; tick completes
- [x] R18 quarantine after consecutive failures; success resets
- [x] R19 quarantine recorded on `workspace/quarantine`
- [x] R20 `quarantine_after` default 3, `>= 0`; 0 disables
- [x] R21 re-registration: replaces callable and paths, clears quarantine, keeps inbox and position
- [x] R23 tie-breaks: competition by timestamp then record order; selection by best message's timestamp then registration order
- [x] R25 a message wins at most once
- [x] R26 a tick with no candidate still selects and ages
- [x] R35 inbox bound drops oldest unsubscribed message first
- [x] R36 `max_inbox` default 64, `>= 0`; 0 unbounded
- [x] R52 modules registered only through the controller; callable gets its drained inbox
- [x] R53 writes applied in order; any failure before or during application counts; stop at first rejection
- [x] R54 writes made during tick N compete from tick N+1
- [x] R55 each inbox gets its own copy of the winner (JSON round trip of the content; works on deeply nested content); `state()` snapshots get their own copy too
- [x] R56 `age_weight` must be finite
- [x] R57 `"<unprintable>"` fallback when the exception text cannot be built
- [x] R27 mypy strict passes
- [x] R28 ruff passes
- [x] R29 no runtime dependency added
- [x] R30 identical writes under an identical injected clock give identical records
- [x] R31 single-threaded, sequential ticks
- [x] R32 no instance data created
- [x] R33 every guard has a disabling value
- [x] R34 provable with fake modules only

### Notes for the human reviewer
- Follow-ups deferred in `tasks.md`: R4-1 (minor), add a nested-content case to the H2 test (the shipped code copies the full content; a top-level-only copy would pass today's test). R1-4, the two `# noqa: BLE001` comments. Reviewers call them inert; ruff with the repo's settings flags BLE001 on a copy without them. R1-2 and R1-3 were closed in T11.
- The store is unchanged. `tests/test_workspace_store.py` gains one line: `controller.py` joins the stdlib-only import check.
- Test lines ran over the 2:1 budget on T3, T5, T7, T9, T11 and T13; each was accepted at its gate (`decisions.md`).
- Review: round 1 CHANGES_REQUESTED (R1-1, a missing test for R21's reset; fixed with a test only), round 2 APPROVE (tree `39f5481f`).
- Post-QA defect H1 (major, R55/R6), found by the operator: `copy.deepcopy(winner)` raised `RecursionError` out of `tick()` for nested content the store accepts (about 500 levels on 3.14.5), and the winner was never delivered. Fixed with a per-inbox JSON round trip (`json.dumps` once per tick, `json.loads` per inbox); spec.md updated and re-pinned. T11 added the 700-level regression test and the R1-2/R1-3 cases; T12 the fix.
- Round 3 APPROVE (0 blocker, 0 major, 0 minor; nits R3-1, fixed in spec.md, and R1-4); QA PASS on tree `454843f1`.
- Post-PR defect H2 (major, R55 and the spec's snapshot contract), found in PR review and reproduced: `Controller.state()` returned `tuple(slot.inbox)`, so a snapshot shared content with the live inbox. Changing a snapshot changed what the module received next, and a module changing its input rewrote earlier snapshots. The store's record was not affected. Fixed in `state()` with the same per-entry JSON round trip as delivery (shared helper `_with_content`; delivery still makes one `json.dumps` per tick). spec.md:103 corrected and re-pinned. T13 added tests for both directions; T14 the fix.
- Round 4 (authorized by the operator for this feature only; `pipeline.json` unchanged) APPROVE: 0 blocker, 0 major, 1 minor (R4-1, deferred), 1 nit (R1-4). The reviewer also checked for other shared mutable content between store, inboxes, snapshots and modules and found none. QA rerun: PASS. Tree `1c4bdc69928ed4ae880f7b408a4e96ff9b9c66c2` in both review-log and qa-report.
- Python 3.11 was not run locally (the local venv is 3.14.5). CI passed on Python 3.11 for commit f932b30; the new commit with the H2 fix needs its own CI run.
- Migrations: no

## workspace-store

Feature: workspace-store

PRD: `docs/features/workspace-store/prd.md`
Spec: `docs/features/workspace-store/spec.md`
Review: `docs/features/workspace-store/review-log.md` (final: VERDICT: APPROVE, round 3)
QA: `docs/features/workspace-store/qa-report.md` (QA: PASS)

The global workspace store (`src/positronic_mind/workspace/store.py`): a typed, path-partitioned, in-memory store. Writes are validated `(path, action, payload)` triples; messages carry exactly five fields; the record is append-only and ordered; content is strict JSON, stored encoded and decoded fresh on every read. The controller (salience, competition, broadcast) is the separate `workspace-controller` feature.

### Requirements
- [x] R1 module registration retains write and subscription paths
- [x] R2 write is a validated `(path, action, payload)` triple
- [x] R3 write to a path with no schema is rejected
- [x] R4 message has exactly `source`, `content`, `confidence`, `salience`, `timestamp`
- [x] R15 every accepted message is recorded in one ordered sequence, reserved paths included
- [x] R16 record is in memory and queryable; nothing written to disk
- [x] R22 `workspace/error` and `workspace/quarantine` are record-only
- [x] R24 `salience`, `confidence` in [0.0, 1.0]; int converted to float; bool rejected
- [x] R37 write to an undeclared path is rejected
- [x] R38 reserved-path schemas registered at construction
- [x] R39 engine-only write entry point, reserved paths only
- [x] R40 store sets `timestamp` from an injected clock
- [x] R41 candidates are a derived read-only view
- [x] R42 re-registering a module replaces its declarations
- [x] R43 every rejection raises `RejectionError`
- [x] R44 store sets `source` from the writer's identity
- [x] R46 schema registration for non-reserved paths
- [x] R47 action sets; Phase 0 accepts only `"post"`
- [x] R48 a path's schema is set once
- [x] R49 engine identifier `"engine"` is reserved
- [x] R50 content is strict JSON with a round-tripped copy
- [x] R51 recorded content is immutable to readers
- [x] R27 mypy strict passes
- [x] R28 ruff passes
- [x] R29 no runtime dependency added
- [x] R30 no randomness; same writes and clock give the same record
- [x] R31 synchronous and single-threaded
- [x] R32 no instance data created
- [x] R34 all acceptance provable with fake modules
- R45 removed at a handoff gate (row kept in the PRD)

### Notes for the human reviewer
- Follow-ups deferred: see `tasks.md` (R1-3 to R1-8 from review). QA-1 (a non-str `path` raises `TypeError`, not `RejectionError`) is the same item as R1-6; QA-2 (`register_module` accepts non-str names and paths) belongs with it.
- R3-1 (minor, not waived): commit 1d7c728 upgrades setuptools in `.github/workflows/sdlc-check.yml`, a CI change outside the ticket. Review round 3 ran because that change moved the tree from 5a291da4 to bf0a394d.
- Waived: R1-2 (the `.claude/hooks/subagent-log.sh` change), shipped in commit d101e0e.
- `docs/pipeline/enforcement/tree-hash.sh` exits 1 in this repo because it excludes the gitignored `docs/pipeline/agent-runs.log`; the review computed tree bf0a394d48b6d06e2c8b5468ba5f365f6bc8f2d8 by its two git steps on a temporary index, matching CI.
- Known gap (accepted for Phase 0): module identity is caller-asserted (see `decisions.md`, handoff task-list gate).
- Tests ran locally on Python 3.14.5 and in CI on 3.11 (54 passed in both); there is no CI matrix yet.
- Migrations: no

🤖 Generated with [Claude Code](https://claude.com/claude-code)

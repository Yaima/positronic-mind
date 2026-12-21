# Roadmap: workspace (draft)

Drafted 2026-11-06. **Status: approved and executed 2026-11-06T15:57:08Z.**

Splits the Phase 0 global workspace (`docs/proposal.md:215`) into two features at the
store/controller seam. Approved at the prd gate; the operator's verbatim words are recorded in
`docs/features/workspace-store/decisions.md` under `## Gate: prd`.

Executed. Verified mechanically at the time of the split: 29 functional R-ids across the two
PRDs, zero overlap, zero dropped, zero invented; R33 present only in `workspace-controller`;
R27–R32 and R34 restated in both so each PRD stands alone for its reviewer. The store has since
grown through the handoff gates recorded under the `## Gate:` headings in its
`decisions.md`, with one requirement dropped — see the Features table below, which is the
authority.

## Why split

- At the time of the split, 29 functional requirements in one feature meant one review covering
  the whole surface, against `max_review_rounds: 3` (`pipeline.json:49`). The store alone has
  since grown well beyond its share at the split, though not past the split's total (see the
  Features table), which vindicates the split.
- This pipeline has never executed a stage past `prd`. `architect`, `implementer`,
  `test-writer`, `code-reviewer`, and `qa-engineer` have never run on this repo, and
  `sdlc-check` has never fired (`gh run list` → empty). A smaller first feature is a smaller bet
  on untested machinery.
- The seam is already implicit in the grill decisions: the store owns validation and the record
  (decisions 2, 5, 10); the controller owns the tick and the guards (decisions 3, 4, 6, 7, 8, 9).
- The dependency is one-way and acyclic: the controller reads and writes the store; the store
  has no knowledge of ticks, modules executing, or guards.

## Features

| order | slug | depends on | functional R-ids | count |
|---|---|---|---|---|
| 1 | `workspace-store` | — | R1–R4, R15, R16, R22, R24, R37–R44, R46–R51 (R45 removed) | 22 |
| 2 | `workspace-controller` | `workspace-store` | R5–R14, R17–R21, R23, R25, R26, R35, R36, R52–R57 | 26 |

Current counts are in the Features table above; no requirement is in both features. **One was
dropped:** R45, removed at the store's handoff gate on 2026-11-09 with its row retained and
marked. Since the split, the store has gained requirements across the handoff gates recorded
under the `## Gate:` headings in its `decisions.md`, each turning prose, an undefined term, or an
invented behavior into a stated requirement. The controller gained R52–R57 (module registration
and interface, applying a module's writes, tick candidates, per-inbox copies, finite
`age_weight`, unprintable-exception fallback) at its handoff gate on 2026-12-20 and 2026-12-21.

These numbers go stale whenever a gate adds a requirement, which has happened at every gate so
far. The authority is each PRD's own Functional requirements table; this row is a summary and
should be recounted from the tables rather than trusted.

### 1. `workspace-store`

The typed, path-partitioned store: registration registry, write validation, the message type,
and the record.

- **R1** module registration declaring written and subscribed paths — the registry the
  controller later reads.
- **R2** `(path, action, payload)` validated against the path's schema.
- **R3** write to a schema-less path rejected.
- **R4** messages carry exactly the five fields; `ticks_unread` is not one of them.
- **R15** every message recorded, no sampling, reserved paths included.
- **R16** record in memory and queryable; nothing on disk.
- **R22** `workspace/error` and `workspace/quarantine` are record-only — never candidates.
  (The "never delivered" half of R22 is enforced by feature 2, which owns delivery.)
- **R24** the payload's `salience` and `confidence` are floats in `[0.0, 1.0]`; out of range
  rejected.
- **R37** write to a path the module never declared is rejected.

Added after the split, across the handoff gates — each turned prose, an undefined term, or an
invented behavior into a stated requirement:

- **R38, R39** reserved-path schemas pre-registered at construction, and an engine-only write
  entry point for them. Replaced prose that told the architect to invent the write path.
- **R40** the store sets `timestamp` from a clock injected at construction.
- **R41** candidates are a derived read-only view; the store tracks no won-ness.
- **R42** re-registering a module replaces its declarations and clears its store-held state.
- **R43** a rejected write raises one shared exception type.
- **R44** the store sets `source` from the writer's identity; a caller never supplies it.
- ~~**R45**~~ removed at the handoff gate 2026-11-09: the store enforces no reserved-path field
  rules; an engine write supplies its payload like any writer.
- **R47** a schema registration declares its path's legal actions; Phase 0 registers only `post`.
  Closed the `(path, action, payload)` triple's middle element, undefined since the ticket.
- **R48** a path's schema is set once; re-registration rejected, deliberately asymmetric with
  R42, because the record already holds messages validated against the existing schema.
- **R49** the engine's `source` is a reserved identifier no module may register under.
- **R46** schema registration for non-reserved paths, callable by the store's holder.
- **R50** one payload schema on every path; `content` is strict JSON (no `NaN`/`Infinity`,
  string dict keys), else the write is rejected; the record holds its own round-tripped copy.
  Per-path content schemas deferred to a later phase (handoff gate 2026-12-19).
- **R51** recorded `content` is immutable to readers: kept as its JSON string, decoded fresh on
  every read of the record or candidate view (handoff gate 2026-12-19).

**Acceptance:** writes validate and reject on every gate (schema, range, declaration, reserved
path); the record is complete and ordered; a message exposes exactly R4's five fields, composed
from a three-field payload plus `source` and `timestamp` set by the store.

**Does not satisfy `docs/proposal.md:239`.** The prescribed module test — "the highest-salience
message wins each cycle and reaches every module" — is about ticks, so it lands in feature 2.
Phase 0's module test is not green until both ship. This is the real cost of splitting and
should be accepted deliberately.

### 2. `workspace-controller`

The tick: competition, delivery, capped execution, and the three guards.

- **R5–R6** raw-salience competition; winner delivered to every registered module.
- **R7–R8** cap on executions; ranking by aged salience.
- **R9, R11–R14** the aging guard, its parameter, its disabling value, and the starvation bound.
- **R10** `max_modules_per_tick` parameter.
- **R17–R21** failure capture and quarantine, with its parameter and no-auto-re-entry rule.
- **R23** tie-breaks in both rankings.
- **R25** a message wins at most once.
- **R26** a tick with no candidate has no winner, but selection and aging still run.
- **R35–R36** inbox bound and its parameter.
- **R52** module registration through the controller and the module interface.
- **R53** applying a module's writes; what counts as a module failure.
- **R54** writes made during a tick compete from the next tick.
- **R55–R57** per-inbox copies, finite `age_weight`, fallback for unprintable exceptions.

**Acceptance:** six of the seven conditions in `decisions.md` — raw salience wins, winner reaches
every inbox, cap respected, failure recorded with the tick completing, starvation bound holds,
quarantine after consecutive failures. (The seventh, a complete record, is feature 1's.)

## Non-functional requirements

R27–R32 are repo-wide and apply unchanged to both features: mypy strict exits 0, ruff exits 0,
no runtime dependency added, no randomness, single-threaded, no instance data written. Each PRD
restates them rather than cross-referencing, so each stands alone for its reviewer.

Two are not shared:

- **R33** (pre-guard behavior reachable by parameter, so the Phase 6 ablation stays possible)
  belongs to `workspace-controller` — all four guards live there.
- **R34** (every acceptance condition provable with fake modules, no model, no hardware) splits:
  each feature asserts it for its own acceptance list.

## What executing this split required — all done

1. ~~Confirm the allocation~~ — approved at the prd gate 2026-11-06, including that
   `docs/proposal.md:239` leaves feature 1 and Phase 0's module test is not green until feature
   2 ships.
2. ~~Trim `docs/features/workspace-store/prd.md`~~ — trimmed to 9 functional R-ids plus R27–R32
   and its own R34; since grown, as the Features table records. Acceptance criteria that referenced ticks were rewritten, since the controller does
   not exist in that feature: R1 now asserts the declarations are readable back rather than used
   for delivery; R15 uses accepted writes rather than a tick producing a winner; R22 covers only
   the candidate-set half; R24 dropped its forward reference to R9.
3. ~~Create `docs/features/workspace-controller/`~~ — `ticket.md` quotes `docs/proposal.md:91`,
   `:93`, `:215`, `:234`, `:239` verbatim; `decisions.md` copies the terminology table whole and
   carries decisions 3, 4, 6, 7, 8, 9 plus decision 11 (the bounded inbox from the prd gate);
   `prd.md` holds the 20 functional R-ids and R27–R34.
4. ~~`state.json` for both~~ — both at `stage: "prd"`, branches `feat/workspace-store` and
   `feat/workspace-controller`, and each `related[]` naming this roadmap and the other feature so
   the requirements-analyst and architect read across the seam (`rules/grounding.md`, Related
   sources).
5. ~~Keep the grill record intact~~ — the original interview and its decisions 1–10 are intact
   and were never cut down. The controller's `decisions.md` states plainly that the interview
   happened once, at the store's grill, and points back to it.

   **Correction, 2026-11-09:** this item previously claimed the store's `decisions.md` was
   "unchanged apart from appended `## Gate: prd` entries". That was true when written and is
   false now. Since the split it has also gained two terminology rows (**candidate** and
   **engine**, added at the handoff gate because requirements in both PRDs used terms no binding
   document defined) and further gate sections, one per handoff gate — see the
   `## Gate:` headings in that file rather than a count here, which has gone stale twice. No decision was altered or removed; the additions are the record of
   the handoff gates under those headings.

## One edit made during execution, beyond the allocation

**R33 now names three disabling values, not two.** As written it covered `age_weight = 0.0` and
`quarantine_after = 0`, because it predated the bounded inbox agreed at the prd gate. Leaving it
would have meant a `must` promising the Phase 6 ablation is reachable while one of the four
parameters was unmentioned. It now reads `age_weight = 0.0`, `quarantine_after = 0`, and
`max_inbox = 0`, and notes that `max_modules_per_tick` is a cap rather than a guard and stays
validated `>= 1`.

## Decision this roadmap does not make

Whether `workspace-controller` runs as `lite`, `standard`, or `full`. `stages/feature.md` sizes
each feature from the requirements-analyst's blast radius at `/handoff`; 20 requirements will
likely come back `standard` or `full`, and that is the analyst's call, not this document's.

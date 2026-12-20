# Decisions: workspace-store

Grill recorded 2026-11-03T05:28:31Z, continued 2026-11-03T06:02:00Z. Scope authority is
`ticket.md`; every decision below is traceable to it or was stated by the operator at this gate.

## Terminology (word → meaning in this feature)

| word | meaning here |
|---|---|
| **tick** | One full pass: collect pending writes → salience competition → deliver the winner to every module inbox → execute ≤N selected modules → record. The unit the module cap applies to. |
| **cycle** | Synonym for tick in `docs/proposal.md:91` and `:239`. This feature uses **tick** only; "cycle" is retired to avoid two words for one thing. |
| **partition** | A path namespace in the store. Partitions are addressed by `path`, not by module or faculty group. |
| **path** | The partition address on a write, e.g. `perception/language`. First element of the BIGMAS `(path, action, payload)` triple cited at `docs/proposal.md:93`. |
| **module** | A registered participant declaring the paths it writes and the paths it subscribes to. This feature defines the module *interface*; it implements no modules. |
| **inbox** | Per-module queue of messages delivered but not yet consumed. Delivery fills it; execution drains it. |
| **delivery** | Placing the winning message into every registered module's inbox. Happens for all N modules every tick. |
| **execution** | Running a module so it consumes its inbox and may post. Capped per tick. **Delivery is not execution** — this is what reconciles `docs/proposal.md:239` with `:93`. |
| **raw salience** | The `salience` field as posted, unmodified. **The competition key**: decides which message wins the tick and is broadcast. |
| **aged salience** | `raw salience + age_weight × ticks_unread`. **The selection key**: decides which modules the controller executes. Never used for the competition. |
| **confidence** | The posting module's own certainty about its content. Carried on every message; used by nothing in this feature. |
| **quarantined** | A module the controller will no longer select, after `quarantine_after` consecutive failures. Still registered and still receives delivery; simply never executes. |
| **record** | The store's full ordered sequence of every message, in memory, readable. The why-trace substrate; not the durable decision event, which is Phase 1. |
| **candidate** | An accepted message eligible to win a competition: any recorded message whose path is not reserved. Added at the handoff gate 2026-11-08, because R22 and R30 both referred to a "candidate set" that no binding document defined. The store exposes candidates as a derived read-only view and tracks no won-ness (R41); which candidates have already won is controller state. |
| **engine** | Whoever holds the store — the controller, in `workspace-controller`. The engine writes the reserved paths through a separate entry point (R39) and is not a module, so the declaration check in R37 does not apply to it. Named at the handoff gate 2026-11-08 to settle the engine/controller wording the analyst flagged as contradictory across the two PRDs. |

## Decisions (one line each, with the reason)

1. **Scope is the store and the controller only** — no OLMo substrate, no LLM core / working
   memory / execution modules, no 50-task baseline suite. Reason: the Phase 0 row bundles four
   deliverables; the others need hardware or are measurement artifacts, and this one is pure
   Python against `dependencies = []` (`pyproject.toml:13`), so it is testable today.
2. **Partitions are path-addressed; a write is `(path, action, payload)` validated against a
   schema registered for that path; an unknown path is rejected** — reason: the exact shape the
   ticket cites ("the BIGMAS path, action, payload schema", `docs/proposal.md:93`). Modules
   declare the paths they write and read, which is also what gives the controller something to
   rank.
3. **A tick delivers the winning message to every module's inbox, then executes at most N
   modules** — reason: resolves the contradiction between "reaches every module"
   (`docs/proposal.md:239`, the prescribed pass/fail test) and "at most three modules per tick"
   (`:93`). Delivery is cheap and satisfies the test literally; execution is the cost the
   mitigation targets, and is what the research review credits with the measured gain.
4. **The controller ranks modules by the highest *aged* salience among unread messages on their
   subscribed paths and executes the top N** — reason: keeps salience the only arbitration
   currency and introduces no second priority field. Aging (decision 8) replaces raw salience
   here, and only here.
5. **The record is in-memory and queryable; nothing is written to disk** — reason: satisfies
   "every workspace message is recorded" (`docs/proposal.md:91`) literally while adding no file
   format, output-path config key, or disk-failure behavior. The durable trace belongs to Phase
   1, and `AGENTS.md` states "No DB, queues, or API layer yet (Phase 0)". Accepted consequence:
   the record does not survive process exit.
6. **A module that raises during execution is caught at the controller boundary; the failure is
   recorded on a reserved `workspace/error` path and the tick completes** — reason: the
   why-trace should explain a failed tick rather than lose it, and one bad module must not halt
   the workspace.
7. **The module cap is a constructor parameter, `max_modules_per_tick: int = 3`, validated
   `>= 1`** — source: operator decision 2026-11-03, "Yes — make it configurable". Reason:
   `docs/proposal.md:93` states three as a mitigation, so 3 stays the default; a parameter lets
   the Phase 6 ablation sweep cap values without editing source. No env var and no config file:
   the constructor is the whole surface.
8. **Starvation guard: the controller's selection key is `raw_salience + age_weight ×
   ticks_unread`, with `age_weight: float = 0.1`, validated `>= 0.0`** — source: operator
   decision 2026-11-03, "let's address both, with best approach, do not defer things". Reason
   this shape over a reserved-slot or forced-rotation rule: it modifies the existing currency
   instead of adding a second rule, so "why did these N run?" still has one answer; it is fully
   deterministic (no randomness, per open question 6); `age_weight = 0.0` reduces exactly to
   decision 4's unaged behavior, so the guard is a provable superset and Phase 6 can ablate it
   by passing 0.
   **Guarantee it buys:** a module with unread input executes within
   `ceil((max_raw_salience − its_raw_salience) / age_weight)` ticks. An executing module drains
   its inbox so its age resets, while a waiting module's age only grows — so the wait is
   bounded, not merely likely. With the defaults and a 0.1-salience message against 1.0
   competitors, that bound is 9 ticks.
   **Aging never touches the competition.** The winner that gets broadcast is chosen on raw
   salience. If aging decided the broadcast, an old quiet message would eventually win it and
   `docs/proposal.md:239` ("the highest-salience message wins each cycle") would be false. Two
   rankings, two keys, one currency.
9. **Quarantine: after `quarantine_after: int = 3` *consecutive* failures a module is no longer
   selected; the quarantine event is recorded on a reserved `workspace/quarantine` path;
   `quarantine_after = 0` disables quarantine** — source: same operator decision as 8. Reasons
   for each part:
   - **Consecutive, not cumulative** — a module that works 99% of the time would eventually be
     quarantined by a cumulative counter in any long-running process. A consecutive counter
     resets on success, which is what "is it broken right now" actually means.
   - **Threshold 3** — 1 quarantines on a transient; a large value wastes execution slots. The
     slot cost is the reason quarantine exists: with `max_modules_per_tick = 3`, a permanently
     raising module otherwise holds a third of the tick budget forever and the working modules
     ranked behind it never get promoted.
   - **No auto re-entry, no cooldown, no backoff** — re-entry on a timer reintroduces the
     slot-stealing on a cycle, and `rules/scope.md` names retry/backoff policy as behavior.
     A quarantined module returns only by the caller re-registering it.
   - **Still receives delivery** — quarantine stops execution, not delivery, so
     `docs/proposal.md:239` keeps holding for every registered module including quarantined
     ones.
10. **`workspace/error` and `workspace/quarantine` are record-only: written to the record, never
    entered as competition candidates and never delivered** — reason: forced by decision 8.
    Open question 3 sets a failure's salience to 0.0, but under aging a 0.0 message would
    accumulate age and eventually win the broadcast, so the engine would broadcast its own error
    to every module. Excluding the reserved paths from candidacy is what keeps decision 6 from
    poisoning decision 3.

## Constraints (things that must not change)

- The message fields are fixed at `source`, `content`, `confidence`, `salience`, `timestamp`
  (`docs/proposal.md:95`). This feature adds no field to the message. `ticks_unread` is
  controller state, not a message field.
- Three remains the *default* cap, stated as a mitigation (`docs/proposal.md:93`). Decision 7
  makes it overridable but does not change the default.
- The competition is decided on raw salience, so `docs/proposal.md:239` holds literally.
- `dependencies = []` holds. Validation is stdlib only — no pydantic, no attrs
  (`pyproject.toml:13`).
- Every message is recorded, with no sampling and no path exempted (`docs/proposal.md:91`).
  Decision 10 excludes reserved paths from *candidacy and delivery*, never from the record.
- Determinism: no randomness in store or controller. A given sequence of writes always produces
  the same tick sequence, including the same aging and quarantine outcomes.
- The design must stay comparable against "a single ReAct-style loop on the same task suite" in
  the Phase 6 ablation (`docs/proposal.md:93`). Both behaviors added at this gate have a
  disabling value (`age_weight=0.0`, `quarantine_after=0`), so decision 4's original behavior
  stays reachable without a code change.
- mypy strict must pass (`pyproject.toml:27`); every public symbol carries annotations.
- Instance data stays out of the repo (`AGENTS.md`); decision 5 writes no files, so this feature
  creates no instance data at all.

## Out of scope

- The OLMo-3-7B GGUF substrate and llama.cpp integration (Phase 0, separate feature).
- LLM core, working memory, and execution modules — this feature defines the interface they
  will implement and implements none of them.
- The 50-task owner-written baseline suite and token-cost-per-task recording.
- The veto check, conscience LLM, and AgentTrust ID rules (Phase 1).
- Durable trace / decision-event schema and any file or database persistence (Phase 1).
- Approval cards and any user-facing surface.
- Concurrency: ticks are sequential and single-threaded. No async, no locking, no parallel
  module execution.
- Auto re-entry from quarantine, cooldowns, and retry/backoff policy (decision 9).

## Acceptance signal

Operator decision 2026-11-03: the prescribed module test plus the cap assertion, and nothing
beyond what the proposal commits to. The feature passes when:

1. The highest *raw*-salience message wins the tick (`docs/proposal.md:239`).
2. The winner is delivered to **every** registered module's inbox, quarantined ones included.
3. At most `max_modules_per_tick` modules execute per tick.
4. Every message appears in the record, reserved paths included.
5. A module that raises is recorded and the tick completes.
6. A module with unread input executes within the decision-8 bound, proving no starvation.
7. A module raising `quarantine_after` consecutive times stops being selected; a success before
   the threshold resets the counter.

All seven are provable with fake modules: no model, no hardware, no dependencies.

## Open questions (with default)

Answerable at the PRD gate; each default is what the PRD will state if nothing is said.

1. **Tie-break on equal keys** — default: earliest `timestamp` wins; if timestamps also tie,
   insertion order wins. Applies to both the competition and controller selection, so tick
   sequences are reproducible.
2. **Valid range for `salience` and `confidence`** — default: `float` in `[0.0, 1.0]` inclusive;
   out-of-range writes rejected like an unknown path. Note aged salience may exceed 1.0 by
   design; the range constrains the posted field, not the derived key.
3. ~~Salience assigned to a recorded failure~~ — **resolved by decision 10**: failures are
   recorded with salience `0.0` and excluded from candidacy, so the value no longer affects
   anything.
4. **Does a message that has won stay in contention?** — default: no. A message wins at most
   once; after winning it is delivered and removed from the candidate set. The record keeps it.
5. **A tick with no pending writes** — default: no winner, no module executes, nothing is
   recorded; the tick is a no-op and returns normally. Open sub-question: does a no-op tick
   still increment `ticks_unread` for waiting modules? Default **yes** — otherwise a quiet
   system never ages, and the decision-8 bound would not hold in wall-clock terms.
6. **Determinism** — default: no randomness anywhere, so a given write sequence always produces
   the same tick sequence.

## Evidence (files read)

- `docs/pipeline/rules/grounding.md:1-40` — read-the-code rules, Evidence requirement.
- `docs/pipeline/rules/scope.md:1-40` — ticket authority, `[ADDS SCOPE]` handling, reuse rule.
- `docs/pipeline/PROCESS.md:1-90` — stage contract, gates, feature-folder layout.
- `docs/pipeline/templates/ticket.md`, `docs/pipeline/templates/state.json` — templates used.
- `docs/proposal.md:72-95` — Architecture, mermaid diagram, the two mitigations, message fields.
- `docs/proposal.md:215` — Build plan Phase 0 row (Build and Decision experiment columns).
- `docs/proposal.md:232-239` — Evaluation module table, including the salience-competition
  pass/fail line and "Each module has one pass/fail test, written before the module is built".
- `docs/proposal.md:47-60` — Faculty map; 18 faculties, phase column. Used to reason about which
  modules would starve (memory consolidation vs perception/planning).
- `docs/proposal.md:219` — Phase 2 row; nightly dedup-only consolidation, the concrete
  starvation victim that motivated decision 8.
- `docs/decisions.md:1-16` — decision log; the 2026-10-28 global-workspace entry.
- `pyproject.toml:1-32` — zero runtime dependencies, mypy strict, ruff line-length 100.
- `src/positronic_mind/workspace/__init__.py:1` — the entire existing package: one docstring.
- `docs/pipeline/CODEBASE.md` — layout and conventions; header refreshed to commit `7e2c226`
  during this run per `grounding.md` rule 2, since it predated the initial commit.

Commands run:

- `grep -rn -i 'workspace|salience|controller|module' src tests` → exit 0; matches only package
  docstrings and `.egg-info` metadata. **No existing implementation to reuse** — recorded to
  satisfy the reuse rule in `scope.md`.
- `git log -1 --format=%cI -- src` → `2026-11-02T21:14:32-08:00`.
- `git ls-files | grep trace` → `src/positronic_mind/trace/__init__.py` present.

Looked for and not found:

- Any definition of "partitioned" in `docs/proposal.md` beyond the word itself — not found,
  which is why decision 2 was a gate question.
- Any existing message, store, controller, or tick type anywhere under `src/` — not found.
- Any treatment of starvation, fairness, module failure, or quarantine anywhere in
  `docs/proposal.md` or `docs/research-review.md` — not found. Decisions 8, 9, and 10 are
  operator additions at this gate, not proposal text.
- Any `conftest.py` or test fixture to follow — not found; `tests/test_package.py` is the only
  test and sets no pattern beyond `def test_*() -> None`.

## Gate: prd (2026-11-03T14:14:52Z, by Yaima Valdivia)

Question: [ADDS SCOPE] Decision 9 keeps delivering to a quarantined module that never executes,
so its inbox grows for the life of the process. Bound it?

Answer (verbatim): "Bound every inbox"

Interpretation: a single inbox bound applies to every module, not only quarantined ones; past
the bound the oldest message is dropped. Became R35. No drop event is recorded, because R15
already retains every message in the record, so a reader can reconstruct what a module missed.

---

Question: What is the inbox bound, and should it follow the pattern of the other two guards (a
constructor parameter with a disabling value)?

Answer (verbatim): "max_inbox: int = 64, 0 = unbounded"

Interpretation: `max_inbox` joins `max_modules_per_tick`, `age_weight`, and `quarantine_after`
as a constructor parameter with a disabling value, validated `>= 0`. Became R36. All four
guards are now ablatable by parameter, which keeps the Phase 6 comparison at
`docs/proposal.md:93` possible without editing source.

---

Question: [ADDS SCOPE] Modules declare the paths they write (R1) and writes are schema-checked
(R2), but nothing says what happens if a module writes to a path it never declared. Enforce the
declaration?

Answer (verbatim): "Reject an undeclared write"

Interpretation: registration declarations are load-bearing. A write to an undeclared path is
rejected exactly as a write to a schema-less path is (R3). Became R37. The store now has two
write gates — the path schema and the module's declaration — rather than one.

---

Question: R28 (ruff must pass) was sourced to a repo convention rather than to `ticket` or
`decision <ts>`, which `rules/scope.md` does not recognise and a reviewer could block on.
Confirming it at the gate gives it a valid source.

Answer (verbatim): not separately answered; raised at the gate alongside the three questions
above and not disputed.

Interpretation: R28's source now reads `decision 2026-11-03 (prd gate)` with the repo
convention cited as supporting evidence. If the operator disputes that R28 belongs in scope at
all, it is removed, which `rules/roles.md` treats as a scope change needing a verbatim yes.

---

Question: R13's starvation guarantee is a `must` that depends on R24 (salience range) and R26
(no-op ticks still age), both marked `should`. Promote them, or demote R13? And should the
feature be split at the store/controller seam?

Answer (verbatim): "yes, apply the promotion and draft the split"

Interpretation: R24 and R26 promoted from `should` to `must` in `prd.md`, so R13 now rests only
on `must` requirements. The PRD is 36 `must` / 1 `should` (R25 alone, which R13 does not depend
on). The split is drafted at `docs/roadmaps/workspace.md` as a proposal and is **not executed**:
no requirement has been moved or removed, and `docs/features/workspace-store/prd.md` still holds
all 37. Executing it removes `must` requirements from this feature's PRD, which
`rules/roles.md` treats as a scope change needing its own verbatim yes on the named allocation.

---

Question: Execute the drafted split at `docs/roadmaps/workspace.md`? This removes `must`
requirements from this feature's PRD, which `rules/roles.md` treats as a scope change needing a
verbatim yes on the named allocation (9 R-ids stay here, 20 move to `workspace-controller`), and
means `docs/proposal.md:239`'s prescribed module test leaves this feature.

Answer (verbatim): "go with your recommendation"

Interpretation: taken as approval of the recommendation as stated — execute the split on the
allocation named in the roadmap. Done 2026-11-06T15:57:08Z. This PRD now holds R1-R4, R15, R16,
R22, R24, R37 plus R27-R32 and R34. `docs/features/workspace-controller/` holds R5-R14, R17-R21,
R23, R25, R26, R35, R36 plus R27-R34. Verified mechanically: 29 functional R-ids across both
PRDs, zero overlap, zero dropped, zero invented. No requirement was deleted; every one of the 37
survives in exactly one of the two features.

Accepted consequence, stated at the gate and recorded here: Phase 0's prescribed module test
(`docs/proposal.md:239`) is not satisfiable until `workspace-controller` ships, because it is a
test about ticks.

One edit beyond the allocation: R33 now names `max_inbox = 0` alongside `age_weight = 0.0` and
`quarantine_after = 0`. It predated the bounded inbox agreed earlier at this gate, so as written
it promised Phase 6 ablation reachability while omitting one of the four parameters.

## Gate: handoff (2026-11-08T18:28:03Z, by Yaima Valdivia)

Round 1 of requirements analysis returned NOT CLEAR with four conflicts and five questions
(`review-log.md`, `## Requirements review`). Blast radius: **low**, so no second review pass
(`pipeline.json:51-53`). Answers below, each `[ADDS SCOPE]` item answered on its own per
`rules/scope.md:15`.

---

Question: [ADDS SCOPE] Conflict 1 — who may write `workspace/error` and `workspace/quarantine`,
and where do their schemas come from, given R3 and R37 reject both today?

Answer (verbatim): "Store pre-registers them; separate engine-only write"

Interpretation: the store registers schemas for both reserved paths at construction, and exposes
a second narrow write entry point used only by its holder. Module writes to a reserved path are
rejected outright. Became R38 and R39. This converts the prose exemption at the old `prd.md:61-64`
into stated requirements and settles the engine/controller wording the analyst flagged: the
writer is whoever holds the store, named **engine** in both features.

---

Question: [ADDS SCOPE] Conflict 2 — does `timestamp` come from the caller or the store's clock?

Answer (verbatim): "Injected clock, defaults to real time"

Interpretation: the store takes a clock callable defaulting to the system clock; the store sets
`timestamp`, never the caller. R30's "no time-derived input" is read as no *ambient* clock, so
replay through the same clock is identical. Became R40. Keeps the sibling's R23 tie-break key out
of caller control.

---

Question: [ADDS SCOPE] Conflict 3 — does the store own a mutable candidate set the controller
removes from, or does the controller keep its own won-message bookkeeping?

Answer (verbatim): "Read-only view; won-tracking is controller state"

Interpretation: the store exposes candidates as a derived read-only view of accepted,
non-reserved messages and holds no mutable selection state. Won-tracking belongs to the
controller, where the sibling's R25 already lives. Became R41. The store stays append-only, which
is what makes R30's determinism cheap to guarantee. **"candidate" is added to the terminology
table below**, since both PRDs declare that table binding and neither may redefine a word.

---

Question: [ADDS SCOPE] What happens when an already-registered module registers again?

Answer (verbatim): "Replace declarations, reset per-module state"

Interpretation: re-registration overwrites the declared paths and clears per-module state.
Became R42. This makes the sibling's R21 true as already written ("selectable again with its
consecutive-failure count cleared") rather than adding a new rule.

---

Question: Conflict 4 — R16's clause "the record does not survive process exit" is untestable
inside a `must`, and `decisions.md:47` calls it an "Accepted consequence". Removing text from a
`must` needs a verbatim yes per `rules/roles.md`.

Answer (verbatim): "Demote it to a note"

Interpretation: R16 keeps its two testable clauses; the process-exit sentence moves to a note
beneath the table with its `decisions.md` citation. No behavior is removed — it was never
behavior, only a consequence of decision 5. R16 remains a `must`.

---

Question: Analyst question 3 — how does a caller learn a write was rejected (R2, R3, R24, R37)?

Answer (verbatim): "Raise an exception"

Interpretation: a rejected write raises one exception type, shared by all four rejecting
requirements. Became R43. Chosen over a returned result so a dropped write cannot be ignored
silently, which matters for a store whose value is a trustworthy record. This pins the mechanism
in the PRD rather than leaving it to `spec.md`.

## Gate: handoff, round 2 blockers (2026-11-08T23:24:22Z, by Yaima Valdivia)

Analyst round 2 of 2 returned BLOCKED on three items (`review-log.md`, round 2). Round 1's
conflicts 1, 3, and 4 were verified resolved; conflict 2 was not, and two of the three blockers
were introduced by the edits made from the round-1 gate answers.

---

Question: Blocker A — R30 demands replay-identical records with nothing time-derived; R40
defaults the store to the system clock. How should R30 read?

Answer (verbatim): "Narrow R30 to 'same clock injected'"

Interpretation: R30's requirement and acceptance now say an identical write sequence **through an
identical clock** produces an identical record and candidate view, and forbid an *ambient* clock
rather than all clocks. This makes binding what previously existed only in a gate interpretation
line, which `rules/roles.md:46` states "may be wrong" — it was. R30 remains a `must`; the
narrowing is recorded here per `rules/roles.md:48-50`.

---

Question: Blocker B — what do the schemas for `workspace/error` and `workspace/quarantine`
require? R38 makes the store own them and nothing defined them.

Answer (verbatim): "The same five-field message shape"

Interpretation: both reserved paths register the ordinary five-field message schema of R4 and
nothing more; no reserved-path-specific payload field is introduced. R38 now states this and R39's
"well-formed" resolves to it. Chosen so feature 2's R17 and R19 are constrained by nothing a human
did not ask for (`rules/scope.md:15`), while R2's validation stays meaningful on the two paths R15
says must always be recorded. `source` names the failing module, `content` carries the detail, and
failures are recorded at salience `0.0` per decision 10's open-question default.

> **Superseded, 2026-11-09.** This interpretation line is left as written because gate records are
> history. Two of its readings turned out wrong and were corrected by later gates: the reserved
> schemas are the **three-field payload** schema, not the five-field message schema (R38, after the
> payload/message split), and `source` is the **engine**, not the failing module (R44) — the
> failing module is named by whatever the controller writes into `content`, which the store no
> longer constrains since R45 was removed. `rules/roles.md:46` says an interpretation "may be
> wrong"; these were.

---

Question: Blocker C — R40's acceptance said a caller-supplied `timestamp` is "ignored or
rejected". Which?

Answer (verbatim): "Neither — no timestamp parameter exists"

Interpretation: neither write entry point takes a `timestamp` argument, so the clause is vacuous
by construction: there is nothing to ignore and no sixth rejection cause for R43. R40's acceptance
now asserts the signature instead of a behavior disjunction, which removes the two-behaviors-for-
one-`must` problem `rules/scope.md:15` reserves for the human.

---

**Round cap.** `max_analyst_rounds` is 2 and both rounds are spent, so these three resolutions
have **not** been verified by the requirements-analyst. The two prior edit passes each introduced
defects the analyst then caught (R40-vs-R30 and the acceptance disjunction in the first,
R38's undefined schema content surfaced in the second), so the absence of a verification pass is a
recorded risk, not a clean bill of health. The architect has not run; `spec.md` does not exist and
no manifest is pinned; `state.json.stage` remains `prd`.

## Gate: handoff, invocation 2 round 1 (2026-11-09, by Yaima Valdivia)

The operator re-ran `/handoff` so the three round-2 resolutions could be checked. Round 1 of the
new invocation returned NOT CLEAR: two of those three resolutions had landed a new defect, and
the analyst found a stale related source and an `[ADDS SCOPE]` gap. Three findings shared one
root cause — `payload` and `Message` had never been separated — so they were answered as one
structural decision rather than three patches.

---

Question: Root cause — payload and Message were never separated, which produced findings 1, 2
and 3. Fix it structurally?

Answer (verbatim): "Payload = 3 fields; store adds source + timestamp"

Interpretation: the payload carries `content`, `confidence`, `salience` and nothing else; the
store composes a message by adding `source` from the writer's identity and `timestamp` from the
clock. R4's five-field message stays frozen, and payload and message are now distinct shapes.
Became **R44** (store sets `source`) and **R45** (an engine write records `confidence = 1.0`,
`salience = 0.0`, and names the subject module in `content`, which is how the sibling's R19 finds
the module it concerns). Amended R2, R4, R24, R38, R39, and R40's acceptance to match. This
resolves all three findings at once: the payload is three fields so it cannot contain the
`timestamp` R40 forbids; a quarantine event is expressible without a sixth field; and the replay
setup is unambiguous.

---

Question: [ADDS SCOPE] Finding 5 — who registers the schema for an ordinary path such as
`perception/language`, and when?

Answer (verbatim): "Caller registers at construction or after, via the store"

Interpretation: the store exposes a schema-registration operation its holder calls, for
non-reserved paths, at construction or later. A path has no schema until one is registered, which
is exactly the state R3 rejects. The two reserved paths are pre-registered by R38 and are not
re-registrable. Became **R46**. Chosen over schemas arriving with module registration so two
modules writing one path cannot disagree about its shape.

---

Question: Finding 4 — `docs/roadmaps/workspace.md` is stale: it still says the store has 9
functional R-ids and "29 functional requirements", and claims this `decisions.md` is unchanged,
which is false.

Answer (verbatim): "Refresh the counts and the claim"

Interpretation: the roadmap's Features table now reads 18 store / 20 controller and 38 functional
total, with the store's section listing R38–R46 and why each was added. The false claim carries a
dated correction naming what actually changed (two terminology rows, two further gate sections)
and stating that no decision was altered or removed. Three remaining mentions of the old counts
were reworded as explicitly historical rather than deleted, since they describe the state at the
time of the split.

---

**Also fixed this round, needing no operator words:** three citation drifts in `prd.md`
(`decisions.md:131`, `decisions.md:123-134`, `.gitignore:9-14`), each verified against its
target; R38's and R40's source cells now cite the round-2 answers that produced their current
text, not only the round-1 answers.

**Also logged, not resolved:** two further cross-seam items now recorded in
`docs/features/workspace-controller/decisions.md` beside the R12/R13 contradiction — this
feature's R30 narrowing was never mirrored in the sibling's own R30, and nothing tells the
controller that a module re-registered, so the sibling's R21 is not satisfiable as written. The
store gate's earlier claim that R42 made R21 "true as already written" is corrected there. Both
belong to `workspace-controller`'s own handoff gate.

## Gate: handoff, invocation 2 round 2 (2026-11-09, by Yaima Valdivia)

Round 2 of 2 returned BLOCKED. Four blockers, of which the first two were one unanswered question
the orchestrator had answered for itself instead of asking.

---

Question: What does an engine-written reserved-path message contain, field by field? R44 fixes
`source` to the engine and R40 sets `timestamp`; `salience = 0.0` is decided. `confidence` and
what goes in `content` are not.

Answer (verbatim): "Delete R45 — the engine is just a writer"

Interpretation: the store enforces no reserved-path field rules. An engine write supplies
`content`, `confidence`, and `salience` in its payload exactly like any other writer, validated by
R2 and R24; `source` is the engine (R44) and `timestamp` comes from the clock (R40). R45's row is
retained and marked removed with this gate reference, per the handoff skill's rule for a removed
R-id. What a failure or quarantine message actually says — subject module, failure detail, the
`salience = 0.0` convention — belongs to the sibling's R17 and R19 at its own gate, which is where
the writing happens.

This closes blockers 1 and 2 together. Blocker 1 was a scope violation by the orchestrator: round
1 had raised the `confidence` value as `[ADDS SCOPE]` with no default, and instead of asking it
cleanly the orchestrator folded it into the root-cause question — whose answer named only `source`
and `timestamp` — and then invented `1.0`. Blocker 2 was its consequence: with four of five fields
fixed, `content` was the only free field and R45 commandeered it for the subject module, leaving
the failure detail that decision 6 exists to preserve with nowhere to go.

---

**Applied this round with no operator decision, all factual:**

- Blocker 3: the "one constructor parameter" sentence now reads the clock of R40 **and** the schema
  registration of R46. That sentence has now been wrong twice; it is stated as a surface, not a
  count, so a new parameter cannot falsify it again.
- Blocker 4: both sibling enumerations updated from `R37–R43` to `R37–R46`, noting R45's removal.
- Residual 1: the roadmap correction said "two further gate sections" where three exist; now three.
- Residual 3: `prd.md` cites `decisions.md:125-134` for the quoted out-of-scope text, not `:123`,
  which is the heading.
- Residual 4: the `.gitignore:9-14` list omitted `reader/notes/`; now six of six.
- Residual 5: "Who may do what" now states R46's registration permission and that the store, never
  a caller, sets `source` (R44) and `timestamp` (R40).
- Residual 2: the round-2 gate interpretation is **annotated, not rewritten** — gate records are
  history. A superseded note names the two readings that turned out wrong.

**One extension applied as the orchestrator's reading, not an operator answer, and flagged in
R43's own source cell for verification:** R46 introduces a rejectable schema registration, and
R43 covered only a rejected *write*. R43 now reads "a rejected write **or schema registration**",
reusing the single exception type already decided at the 2026-11-08 gate rather than inventing a
second mechanism. If that reading is wrong, it is a one-line fix.

**Round cap.** `max_analyst_rounds` is spent for this invocation. These edits are unverified; the
orchestrator's four prior passes each introduced a defect the analyst then caught. The architect
has not run, `spec.md` does not exist, no manifest is pinned, and `state.json.stage` remains `prd`.

## Gate: handoff, invocation 3 round 1 (2026-11-09, by Yaima Valdivia)

Round 1 of the third invocation confirmed the R45 removal landed clean and judged the
orchestrator's R43 extension sound without needing an operator decision. It returned NOT CLEAR on
two bookkeeping conflicts and three `[ADDS SCOPE]` questions, the first of which had been latent
since the ticket.

---

Question: [ADDS SCOPE] What is `action` in the `(path, action, payload)` triple? R2 requires the
triple be validated and no document has ever said what the middle element is.

Answer (verbatim): "Schema declares its path's legal actions; Phase 0 has only `post`"

Interpretation: a schema registration declares the set of actions legal for its path, and the
store rejects a write whose `action` is not in that set. Phase 0 registers only `post`, including
for the two reserved paths. Became **R47**; R2 and R46 amended to match. This closes the triple:
R2 now validates all three elements rather than two while claiming three. The gap was inherited
from the ticket's BIGMAS quote (`ticket.md:38-41`) and survived four analyst rounds because every
round found larger problems first.

---

Question: [ADDS SCOPE] Registering a schema for a non-reserved path that already has one —
replace, reject, or merge?

Answer (verbatim): "Reject — a path's schema is set once"

Interpretation: a path's schema is immutable for the store's lifetime; a second registration is
rejected, reserved or not. Became **R48**. Deliberately asymmetric with R42, where a module
re-registration replaces: the record already holds messages validated against the existing
schema, so replacing it would leave their validity undefined — and the record is the why-trace
this feature exists to produce. R48's own text states the asymmetry so a reader does not read it
as an inconsistency.

---

Question: [ADDS SCOPE] What value is the engine's `source`, and may a module register under that
name?

Answer (verbatim): "A reserved name modules cannot register"

Interpretation: the engine's `source` is a single reserved identifier, and a module registration
using that name is rejected. Became **R49**. Without the reservation a module could post messages
the record attributes to the engine, which matters precisely because this store's value is a
trustworthy record; it also gives R39's and R44's acceptance something concrete to assert, which
they previously lacked. Parallels R38: modules cannot write reserved paths either.

---

**R43 generalised rather than extended again.** Its enumeration of rejection causes had gone
stale twice and would have gone stale a third time with R47, R48 and R49. It now states the
general rule — every rejection in this feature raises one exception type, whatever the cause —
and lists the known causes as illustrative and explicitly not closed. A later cause cannot
falsify it.

**Bookkeeping applied, no operator decision:** the roadmap's Features table now reads 20 store /
20 controller / 40 active functional and states plainly that R45 was dropped; the store section
lists R47–R49; and the PRD's own Evidence section, which still claimed "29 functional in, 29
allocated, 0 dropped" from the time of the split and had never been recounted across four rounds
of citation audits, is corrected and now points at the Functional requirements table as the
authority. Two stale citations in that Evidence section were replaced with unnumbered references.

**A lesson applied rather than a fix.** Three separate corrections this run were counts that went
stale the moment something was added — the gate-section count went stale twice, including once in
the same pass that fixed it, and the roadmap's requirement totals went stale at every gate. Hard
counts in prose have been replaced with pointers to the authoritative table or heading wherever
the number was not itself the point.

**Cross-seam, logged and not resolved:** the analyst corrected the orchestrator's claim that four
items were recorded at the sibling's gate — only three were. The fourth (schema registration is
the controller's setup obligation, and its R5 acceptance presupposes writes R3 rejects until R46
is called) and a fifth (R45's removal handed the reserved-path field question to R17 and R19,
while R19's acceptance still expects the subject module in a field store R44 and R49 now fill with
the engine's identifier) are now recorded in `docs/features/workspace-controller/decisions.md`
alongside the first three, all five marked not resolved. The sibling's inherited-obligations block
has been completed to name store R44, R46, R47, R48 and R49.

## Gate: handoff, invocation 3 round 2 (2026-11-09, by Yaima Valdivia — pending decision)

Round 2 of 2 returned BLOCKED, but its verdict on the substance was explicit: **"The requirement
text is clean."** R47, R48 and R49 each match their verbatim gate answer and add nothing beyond
it; R2 validates all three elements of the triple; R48 states its asymmetry with R42; R49 makes
R39's and R44's `source` assertions concrete and conflicts with neither R1 nor R42; R43's general
rule is testable and its illustrative causes match every requirement that rejects; all 28 rows
carry a valid source; nothing is orphaned, unreachable or untestable; R45's row is correctly
retained with nothing depending on it; all five cross-seam items are recorded at the sibling's
gate and marked not resolved.

All three blockers were stale counts in prose. Every one has now been replaced with a pointer to
the authoritative table or heading, rather than corrected to a new number:

- `prd.md` Evidence said "four handoff gates"; five existed, the fifth being the gate that wrote
  the sentence. Now points at the `## Gate:` headings.
- `docs/roadmaps/workspace.md` said 18 store / 38 total in three prose lines, contradicting its
  own Features table, which the analyst independently recounted as correct (20 / 20 / 40, R45
  dropped). The prose now points at the table and says it is the authority.
- The sibling's two out-of-scope enumerations had been corrected from prose to `R37–R43` to
  `R37–R46` and were stale a third time. They now name "every functional R-id in the store's
  Functional requirements table" — a pointer, not a fourth range.

**Why this failure mode kept recurring, recorded so a later reader does not repeat it.** Three
separate rounds were blocked by a count that the fixing pass itself falsified: the pass appends a
gate section or a requirement, and the number it just wrote becomes wrong in the same commit. The
defect was never arithmetic; it was writing a derived number into prose that changes at every
gate. No hard count or R-id range now survives in these four documents where the number was not
itself the point.

**Pending the operator's decision.** `max_analyst_rounds` is spent for this invocation. The five
pointer edits above are unverified by the analyst. Two of the three blockers lay in files the
handoff manifest does not cover — the manifest pins `ticket.md`, `prd.md`, `spec.md`,
`data-model.md` and `pipeline.json`, not the roadmap and not the sibling's folder — and the one
that did lie in `prd.md` was a prose line in its Evidence section, now fixed. The architect has
not run, `spec.md` does not exist, no manifest is pinned, and `state.json.stage` remains `prd`.

## Gate: handoff, invocation 4 round 1 (2026-12-19T18:28:30Z, by Yaima Valdivia)

The invocation-3 pending decision was settled on 2026-12-19 by the operator choosing to resume this
feature at handoff (`docs/decisions.md`). Round 1 of invocation 4 verified the five pointer edits
from the last gate (four landed; the roadmap's `:19-20` had been missed) and returned NOT CLEAR on
one documentation conflict and one `[ADDS SCOPE]` question.

---

Question: [ADDS SCOPE] Does a path's registered payload schema (R46) constrain `content`'s type or
shape for that path, and if so how is that expressed — or is every path's payload schema the same
fixed three-field shape, so registrations differ only in their action set? Options offered: (a)
one fixed shape everywhere; (b) per-path content schema; (c) other.

Answer (verbatim): "Q1: (a). Every path uses the same three-field payload; a registration differs only in its action set (R47). Content is any JSON-serializable value on every path, and the store rejects writes whose content isn't. Per-path content schemas are deferred to a later phase."

Interpretation: became **R50** (one payload schema on every path; `content` must be
JSON-serializable, else rejected; per-path content schemas deferred). R2, R38 and R46 restated to
match: R46's registration no longer carries a payload schema, only an action set. R43's cause list
gains R50. "Per-path content schemas" added to Out of scope. The JSON-serializable rule is new
behavior stated by the operator, not inferred. It binds the sibling's R17/R19 engine writes;
logged as cross-seam item six in `docs/features/workspace-controller/decisions.md`, not resolved.

---

Question: Apply the roadmap fix (Conflict 1: `docs/roadmaps/workspace.md:19-20` still says 18;
`:12` "since since"; `:152-153` "three handoff gates") and the analyst's five suggested PRD edits
(R38 "payload" wording, R43 cause list adds R47, R43 source cell drops "flagged for verification",
R42 acceptance names schemas for `a/b` and `c/d`, `prd.md:171` gate-section wording)?

Answer (verbatim): "Yes, apply the roadmap fix and all five PRD edits."

Interpretation: all applied. The roadmap's "18" is replaced with a pointer to the Features table,
the doubled word and the gate count are fixed, and because R50 is new the Features table row, its
summary line, and the store section now include R50 (21 store / 20 controller / 41 active).
The PRD changed in substance (R50), so analyst round 2 of 2 runs next.

## Gate: handoff, invocation 4 round 2 (2026-12-19T18:31:28Z, by Yaima Valdivia)

Round 2 of 2 returned REQUIREMENTS: CLEAR and the architect was started. The analyst's notes
reported that R50 read literally (`json.dumps` defaults) accepts tuples, `NaN` and non-string dict
keys, and that the record held a reference to the caller's `content`. The operator answered while
the architect was running.

---

Question: (raised by the analyst's round-2 notes, not asked as a gate question) What does
"JSON-serializable" mean in R50, and does the record hold its own copy of `content`?

Answer (verbatim): "R50 [ADDS SCOPE]: content is strict JSON: json.dumps(content, allow_nan=False) must succeed and every dict key must be a str. The store records json.loads(json.dumps(content, allow_nan=False)), so the record holds its own copy and tuples become lists. Also fix: workspace.md:19-20 (store 21 < split 29), replace the counts at :37-42 with a pointer to the Features table, R43 source cites invocation 3 rounds 1-2, R38 says each reserved path declares {post} (R47) and uses the shared payload schema (R50)."

Interpretation: R50 tightened to strict JSON (`allow_nan=False`, `str` keys at every depth) and the
store records a round-tripped copy, which also closes the earlier "message immutability unstated"
gap for `content`. Acceptance gains NaN/inf, non-`str` key, tuple-to-list, and caller-mutation
cases. R43's cause reads "`content` not strict JSON". R38 restated as given. R43's source cites
invocation 3 rounds 1-2. Roadmap `:19-20` corrected (the previous gate's "grown past the split's
total" was false: 21 < 29), the counts at `:37-42` replaced with a pointer, and the R50 summary
updated. The architect was messaged mid-run to re-read R38, R43 and R50.

The PRD changed in substance after the analyst's final round, and `max_analyst_rounds` (2) is spent
for this invocation, so these edits have no analyst verification. They are the operator's own
words applied as given; code review checks the code against them.

## Gate: handoff, task list (2026-12-19T18:39:40Z, by Yaima Valdivia)

Question: Confirm the T1–T7 task order? Accept that whole-number `salience` and `confidence`
values like `1` or `True` are rejected (R24)? Is `"engine"` fine as the engine's reserved name?
(Shown with the architect's risks: no analyst pass on the R38/R43/R50 edits; R24 strictness; the
invented engine identifier; module name spoofing; clock errors propagate unwrapped; reads copy
the whole list.)

Answer (verbatim): "Confirmed: T1-T7 in that order. R24 stays strict: salience and confidence must be float, and int or bool values like 1 or True are rejected. ENGINE_SOURCE = \"engine\" is fine. Risks 4 and 5 are accepted for Phase 0; record name spoofing as a known gap for a later authorization feature."

Interpretation: tasks.md runs as written, T1 through T7. R24 rejects `int` and `bool` for both
fields, as `spec.md` already states. The engine's reserved identifier is the literal `"engine"`
(R49). Name spoofing (a module passing another module's name to `write`) and the remaining minor
risks (clock errors unwrapped, whole-list copy on read) are accepted for Phase 0. Name spoofing is
recorded as a known gap for a later authorization feature, here and in `docs/decisions.md`; no
PRD or spec edit, so the pinned manifest stands.

**Known gap: module identity is caller-asserted.** `Store.write` takes the module name from its
caller, so any code holding the store can write as any registered module. R49 and R38 still stop
writes as the engine and to reserved paths. To be closed by a later authorization feature.

## Gate: handoff, task list — superseding answer (2026-12-19T18:40:43Z, by Yaima Valdivia)

The section above was written from the operator's first reply. A second reply, sent while it was
being recorded, opens "Before I confirm" and changes R24, so it supersedes the first wherever they
differ. The first is kept as written; this section is the answer the pipeline runs on.

Question: same as the section above.

Answer (verbatim): "Before I confirm: (1) the str-key walk must be iterative with an explicit stack, and add a test where content nested 5,000 levels deep is either recorded or rejected with RejectionError. (2) [ADDS SCOPE] Recorded content is immutable to readers: the store keeps the encoded JSON string and each read of the record or candidate view decodes a fresh copy. Add a test that changing content read from the record leaves the record unchanged. (3) R24: accept int and convert it to float; still reject bool. (4) R47: in Phase 0 the store rejects any action other than \"post\" with RejectionError. Keep ENGINE_SOURCE = \"engine\". The clock-not-advanced asserts are fine. Then T1-T7 confirmed."

Interpretation:
- (1) R50 acceptance gains the 5,000-deep case: recorded, or rejected with the R43 exception,
  never any other exception (a `RecursionError` from `json` must be converted). The iterative
  explicit-stack walk is a spec directive, not requirement text.
- (2) New **R51**. R50's storage sentence now defers to R51. Data model changes: the record
  holds the encoded string, and record and candidate reads decode fresh copies.
- (3) R24 now accepts `int`, converted to `float` before recording; `bool` is still rejected.
  **Supersedes** "R24 stays strict" in the section above.
- (4) R47: any write whose action is not `"post"` is rejected, on both entry points. Read as
  applying to writes. Whether `register_schema` should also reject a declared action set other
  than `{"post"}` is not stated; left to the operator, and the spec keeps registration as R46/R47
  already describe.
- `ENGINE_SOURCE = "engine"` and the name-spoofing known gap stand as recorded above.
- "Then T1-T7 confirmed": confirmation is conditional on the architect revising spec,
  data model and tasks for (1)–(4), keeping the T1–T7 shape.

The PRD changed after the analyst's final round of this invocation; no analyst pass covers R24's
change, R47's addition, R50's depth clause or R51.

## Gate: review, round 1 waiver (2026-12-19T19:28:55Z, by Yaima Valdivia)
Question: How to handle R1-2 (major): the diff includes an unrelated change to protected config `.claude/hooks/subagent-log.sh` that the ticket does not ask for — separate commit, stash, or waive for this feature?
Answer (verbatim): "R1-2: waived. The subagent-log.sh change can go in the same commit as this feature."
Interpretation: R1-2 is waived and recorded in `state.json.waived_findings`. The hook change (role-name detection in the subagent log, already in the working tree before this feature's implement stage) stays in this feature's diff and may ship in the same commit. Round 2 runs with it present.

## Gate: review, reopen after pr (2026-12-19T22:58:57Z, by Yaima Valdivia)
Question: Set the stage back from pr to review and run review round 3 (the last of max_review_rounds 3)?
Answer (verbatim): "Yes, set the stage back to review. PR 1 is already open and CI fails on the tree hash."
Interpretation: Stage set to review; code-reviewer round 3 runs against the current tree (bf0a394d, which differs from the approved 5a291da4 only by the setuptools change in .github/workflows/sdlc-check.yml), then /qa reruns so both Tree lines match CI.

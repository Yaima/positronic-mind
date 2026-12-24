# Decisions: workspace-controller

Split from `workspace-store` on 2026-11-06 per `docs/roadmaps/workspace.md`. The interview that
produced these decisions happened once, at `workspace-store`'s grill on 2026-11-03; that file
remains the original record and is not cut down. This file carries the decisions governing the
tick, copied unaltered, plus the gate answers that produced this feature's R35 and R36.

Scope authority is `ticket.md`.

## Terminology (word → meaning in this feature)

Copied whole from `docs/features/workspace-store/decisions.md:6-22`. Both features share one
vocabulary; neither may redefine a word.

| word | meaning here |
|---|---|
| **tick** | One full pass: collect pending writes → salience competition → deliver the winner to every module inbox → execute ≤N selected modules → record. The unit the module cap applies to. |
| **cycle** | Synonym for tick in `docs/proposal.md:91` and `:239`. This feature uses **tick** only; "cycle" is retired to avoid two words for one thing. |
| **partition** | A path namespace in the store. Partitions are addressed by `path`, not by module or faculty group. |
| **path** | The partition address on a write, e.g. `perception/language`. First element of the BIGMAS `(path, action, payload)` triple cited at `docs/proposal.md:93`. |
| **module** | A registered participant declaring the paths it writes and the paths it subscribes to. This feature defines the module *interface* and executes modules through it; it implements none. |
| **inbox** | Per-module queue of messages delivered but not yet consumed. Delivery fills it; execution drains it. |
| **delivery** | Placing the winning message into every registered module's inbox. Happens for all N modules every tick. |
| **execution** | Running a module so it consumes its inbox and may post. Capped per tick. **Delivery is not execution** — this is what reconciles `docs/proposal.md:239` with `:93`. |
| **raw salience** | The `salience` field as posted, unmodified. **The competition key**: decides which message wins the tick and is broadcast. |
| **aged salience** | `raw salience + age_weight × ticks_unread`. **The selection key**: decides which modules the controller executes. Never used for the competition. |
| **confidence** | The posting module's own certainty about its content. Carried on every message; used by nothing in either feature. |
| **quarantined** | A module the controller will no longer select, after `quarantine_after` consecutive failures. Still registered and still receives delivery; simply never executes. |
| **record** | The store's full ordered sequence of every message, in memory, readable. Owned by `workspace-store`; this feature writes to it and never bypasses it. |
| **candidate** | An accepted message eligible to win a competition: any recorded message whose path is not reserved. The store exposes candidates as a derived read-only view and tracks no won-ness (store R41); **which candidates have already won is this feature's state**, which is how R25 is satisfied. Added at the store's handoff gate 2026-11-08. |
| **engine** | Whoever holds the store — this controller. The engine writes the reserved paths through the store's separate entry point (store R39) and is not a module, so the declaration check in store R37 does not apply to it. Named at the store's handoff gate 2026-11-08 to settle wording that previously read "engine" in one PRD and "controller" in the other. |

## Decisions (one line each, with the reason)

Numbering follows `workspace-store`'s original decision list so the two files can be read
together. Decisions 1, 2, 5, and 10 govern the store and stay there; 2, 5, and 10 are repeated
here as inherited constraints because this feature must not violate them.

3. **A tick delivers the winning message to every module's inbox, then executes at most N
   modules** — reason: resolves the contradiction between "reaches every module"
   (`docs/proposal.md:239`, the prescribed pass/fail test) and "at most three modules per tick"
   (`:93`). Delivery is cheap and satisfies the test literally; execution is the cost the
   mitigation targets, and is what the research review credits with the measured gain.
4. **The controller ranks modules by the highest *aged* salience among unread messages on their
   subscribed paths and executes the top N** — reason: keeps salience the only arbitration
   currency and introduces no second priority field.
6. **A module that raises during execution is caught at the controller boundary; the failure is
   recorded on a reserved `workspace/error` path and the tick completes** — reason: the
   why-trace should explain a failed tick rather than lose it, and one bad module must not halt
   the workspace.
7. **The module cap is a constructor parameter, `max_modules_per_tick: int = 3`, validated
   `>= 1`** — source: operator decision 2026-11-03, "Yes — make it configurable". Reason:
   `docs/proposal.md:93` states three as a mitigation, so 3 stays the default; a parameter lets
   the Phase 6 ablation sweep cap values without editing source. No env var and no config file.
8. **Starvation guard: the controller's selection key is `raw_salience + age_weight ×
   ticks_unread`, with `age_weight: float = 0.1`, validated `>= 0.0`** — source: operator
   decision 2026-11-03, "let's address both, with best approach, do not defer things". Reason
   this shape over a reserved-slot or forced-rotation rule: it modifies the existing currency
   instead of adding a second rule, so "why did these N run?" still has one answer; it is fully
   deterministic; `age_weight = 0.0` reduces exactly to decision 4's unaged behavior.
   **Superseded:** the guarantee below is replaced by R13 as restated at the handoff gate
   2026-12-21T03:16:02Z (B1); kept as the original record.
   **Guarantee it buys:** a module with unread input executes within
   `ceil((max_raw_salience − its_raw_salience) / age_weight)` ticks. An executing module drains
   its inbox so its age resets, while a waiting module's age only grows — so the wait is
   bounded, not merely likely. With the defaults and a 0.1-salience message against 1.0
   competitors, that bound is 9 ticks.
   **Aging never touches the competition.** The winner that gets broadcast is chosen on raw
   salience. If aging decided the broadcast, an old quiet message would eventually win it and
   `docs/proposal.md:239` would be false. Two rankings, two keys, one currency.
9. **Quarantine: after `quarantine_after: int = 3` *consecutive* failures a module is no longer
   selected; the quarantine event is recorded on a reserved `workspace/quarantine` path;
   `quarantine_after = 0` disables quarantine** — source: same operator decision as 8.
   - **Consecutive, not cumulative** — a cumulative counter would eventually quarantine a module
     that works 99% of the time. A consecutive counter resets on success, which is what "is it
     broken right now" actually means.
   - **Threshold 3** — 1 quarantines on a transient; a large value wastes execution slots. The
     slot cost is the reason quarantine exists: with `max_modules_per_tick = 3`, a permanently
     raising module otherwise holds a third of the tick budget forever.
   - **No auto re-entry, no cooldown, no backoff** — re-entry on a timer reintroduces the
     slot-stealing on a cycle, and `rules/scope.md` names retry/backoff policy as behavior.
   - **Still receives delivery** — quarantine stops execution, not delivery, so
     `docs/proposal.md:239` keeps holding for every registered module.
11. **Every module's inbox is bounded at `max_inbox: int = 64`, validated `>= 0`, where `0`
    means unbounded; past the bound the oldest message is dropped** — source: operator decision
    at the prd gate 2026-11-03, "Bound every inbox" and "max_inbox: int = 64, 0 = unbounded".
    Reason: decision 9 keeps delivering to a quarantined module that never executes, so without
    a bound its inbox grows for the life of the process. The bound applies to all modules, not
    only quarantined ones, so a merely slow module is covered by the same rule. No drop event is
    recorded, because the store's record already retains every message, so a reader can
    reconstruct what a module missed. Became R35 and R36.

## Open conflict for this feature's own handoff gate

**Resolved at the handoff gate 2026-12-20T21:53:47Z** (verbatim answers under `## Gate: handoff`
at the end of this file): the first (R12/R13) by C1, the second (R30) by C5, the third (R21) by
C4, the fourth (schema registration) by Q2, the fifth and sixth (engine-write content) by Q3. The
sections below are kept as the record of what was open.

**R12 and R13 contradict each other.** R13 is a `must` guaranteeing a module executes within
`ceil((max_raw_salience − its_raw_salience) / age_weight)` ticks. R12 is a `must` making
`age_weight = 0.0` a supported configuration — which makes R13's divisor zero and its bound
undefined. Both come from decision 8, which asserted the disabling value and the bound in the
same breath without noticing they exclude one another.

Found by the requirements-analyst on 2026-11-06 while checking `workspace-store`, and recorded
here so it is not lost at the seam; the store's R24 neither causes it nor can fix it. **Not
resolved** — it belongs to this feature's handoff gate, and the obvious shapes are: state that
R13's guarantee holds only for `age_weight > 0`, or make R12's disabling value reachable some
other way. Either is a change to a `must`, so it needs the operator's own words.

### Second: this feature's R30 is still the un-narrowed text

`prd.md:101` (R30) still reads "no `time`-derived" input and "byte-identical records". The store's
R30 was narrowed at its handoff gate 2026-11-08 to speak of an identical write sequence *through
an identical clock*, forbidding an *ambient* clock rather than all clocks, because store R40 sets
`timestamp` from an injected clock defaulting to system time. This feature's R30 therefore
contradicts store R40 and also its own inherited-obligation line at `prd.md:82`, which already
says "R30's replay determinism holds when the same clock is injected".

Found by the requirements-analyst 2026-11-09 while verifying the store. **Not resolved** — editing
a `must` needs the operator's own words at this feature's own handoff gate. The obvious fix is to
mirror the store's narrowing word for word, since both features share one vocabulary.

### Third: nothing tells this controller that a module re-registered

Store R42 clears per-module state **the store** holds. This feature's R21
(`prd.md:58`) says a quarantined module becomes "selectable again with its consecutive-failure
count cleared" on re-registration — but the consecutive-failure count is *controller* state (the
terminology table defines **quarantined** as "A module *the controller* will no longer select"),
and registration is a store operation (store R1). No requirement in either PRD gives the
controller a signal that a module re-registered, so R21 is not satisfiable as written.

The store's handoff gate interpretation claimed R42 made R21 "true as already written". That claim
does not hold, and is corrected here. Found by the requirements-analyst 2026-11-06 and confirmed
2026-11-09. **Not resolved** — this feature's gate owns it.

### Fourth: nothing here records that schema registration is this feature's setup obligation

Store R46 makes schema registration the holder's operation, and the holder is this controller. A
path has no schema until it is registered, and store R3 rejects a write to a schema-less path — so
this feature's R5 acceptance ("pending candidates with raw salience 0.9, 0.4, 0.2") presupposes
writes that would be rejected until registration has happened. The inherited-obligations block in
`prd.md` has now been updated to name store R44, R46, R47, R48 and R49, but **no requirement in
this PRD states that registering the roster's schemas is part of this feature's work.**

Found by the requirements-analyst 2026-11-09. **Not resolved** — this feature's gate owns whether
that becomes an R-id here.

### Fifth: R45's removal handed the reserved-path field question to R17 and R19, and neither records it

The store's R45 (an engine write records `confidence = 1.0`, `salience = 0.0`, and names the
subject module in `content`) was removed at the store's handoff gate on 2026-11-09, on the
explicit basis that what a failure or quarantine message *says* belongs to this feature. The store
now constrains no reserved-path field at all.

So this feature owns: what `content` holds for a failure (R17) and for a quarantine event (R19),
what `confidence` an engine write carries, and whether the `salience = 0.0` convention from
decision 10 is honoured here. **R19's acceptance still reads "a quarantine message for that
module"** while store R44 and R49 put the engine's reserved identifier in `source` — so the subject
module must be named somewhere in `content`, and nothing here says so.

Found by the requirements-analyst 2026-11-09. **Not resolved** — this feature's gate owns it.

### Sixth: store R50 constrains the `content` of R17's and R19's engine writes

At the store's handoff gate on 2026-12-19 the operator answered: "Every path uses the same
three-field payload; a registration differs only in its action set (R47). Content is any
JSON-serializable value on every path, and the store rejects writes whose content isn't." That is
store R50. It applies to engine writes on `workspace/error` and `workspace/quarantine` as well, so
whatever this feature puts in `content` for a failure (R17) or a quarantine event (R19), including
any captured exception detail, must be JSON-serializable or the store rejects the write. Same item
as the fifth, narrowed: the shape is still this feature's call, but a raw exception object is not
a legal `content`. Tightened at the same gate: `content` must be strict JSON
(`json.dumps(content, allow_nan=False)` succeeds, every dict key a `str`), and the store records
a round-tripped copy, so tuples come back as lists.

Logged 2026-12-19 at the store's gate. **Not resolved** — this feature's gate owns it.

## Inherited constraints from `workspace-store`

This feature must not violate these; they are not restated as R-ids here.

- **Decision 2** — writes are `(path, action, payload)` validated against the path's schema;
  unknown paths rejected. The controller writes `workspace/error` and `workspace/quarantine`
  through the store, not around it.
- **Decision 5** — the record is in-memory and queryable; nothing on disk. The controller adds
  no persistence.
- **Decision 10 / store R22** — reserved-path messages are record-only. The store enforces that
  they are never competition candidates; **this feature enforces that they are never
  delivered to any inbox**, since delivery lives here. That obligation is the one piece of R22
  this feature owns, and it is tested here rather than given a duplicate R-id.
- **Store R37, R38, R39, R43** — a module may only write to paths it declared, and a module
  writing a reserved path is rejected outright (store R38). This controller is the **engine**: it
  writes the reserved paths through the store's engine-only entry point (store R39), which
  applies the schema check but not R37's declaration check. Rejections raise one shared exception
  type (store R43). This was prose telling the architect to invent the write path; the store's
  handoff gate on 2026-11-08 made it stated requirements.
- **Store R4** — the message field set is frozen at five fields. `ticks_unread` is controller
  state and must not become a message field.

## Constraints (things that must not change)

- Three remains the *default* cap (`docs/proposal.md:93`). Decision 7 makes it overridable but
  does not change the default.
- The competition is decided on raw salience, so `docs/proposal.md:239` holds literally.
- `dependencies = []` holds; stdlib only (`pyproject.toml:13`).
- Determinism: no randomness. A given sequence of writes always produces the same tick sequence,
  including the same aging and quarantine outcomes.
- Every guard has a disabling value — `max_modules_per_tick` is the one exception, being a cap
  rather than a guard, and is validated `>= 1`. `age_weight = 0.0`, `quarantine_after = 0`, and
  `max_inbox = 0` each restore pre-guard behavior, so the Phase 6 ablation at
  `docs/proposal.md:93` stays runnable without a code change.
- mypy strict must pass (`pyproject.toml:27`); every public symbol carries annotations.
- Ticks are sequential and single-threaded.

## Out of scope

- The store: message type, schema registry, write validation, write-path declarations, the
  record. **Every functional R-id in `docs/features/workspace-store/prd.md`'s Functional
  requirements table** — a pointer rather than a range, corrected three times as that table grew.
- The OLMo-3-7B GGUF substrate and llama.cpp integration.
- LLM core, working memory, and execution modules — the interface is defined and exercised with
  fakes; no real module is implemented.
- The 50-task baseline suite and token-cost-per-task recording.
- The veto check, conscience LLM, and AgentTrust ID rules (Phase 1).
- Durable trace / decision-event schema and any file or database persistence (Phase 1).
- Approval cards and any user-facing surface.
- Auto re-entry from quarantine, cooldowns, and retry/backoff policy (decision 9).

## Acceptance signal

Operator decision 2026-11-03: the prescribed module test plus the cap assertion, and nothing
beyond what the proposal commits to. Six of the seven conditions agreed at that gate belong to
this feature; the seventh (a complete record) is `workspace-store`'s.

1. The highest *raw*-salience message wins the tick (`docs/proposal.md:239`).
2. The winner is delivered to **every** registered module's inbox, quarantined ones included.
3. At most `max_modules_per_tick` modules execute per tick.
4. A module that raises is recorded on `workspace/error` and the tick completes.
5. A module with unread input executes within R13's bound, proving no starvation (changed from "the decision-8 bound" at the handoff gate 2026-12-20T22:22:26Z, B1).
6. A module raising `quarantine_after` consecutive times stops being selected; a success before
   the threshold resets the counter.

All six are provable with fake modules: no model, no hardware, no dependencies.

## Open questions (with default)

1. **Tie-break on equal keys** — default: earliest `timestamp` wins; if timestamps also tie,
   insertion order wins. Applies to both the competition and controller selection, so tick
   sequences are reproducible. Stated as R23.
4. **Does a message that has won stay in contention?** — default: no. A message wins at most
   once; after winning it is delivered and removed from the candidate set. The record keeps it.
   Stated as R25.
5. **Superseded by R26** as restated at the handoff gate 2026-12-20T21:53:47Z (C2); kept as the
   original record. **A tick with no pending writes** — default: no winner, no module executes, nothing recorded;
   the tick is a no-op and returns normally. Sub-question: does a no-op tick still increment
   `ticks_unread`? Default **yes** — otherwise a quiet system never ages and decision 8's bound
   would not hold in wall-clock terms. Stated as R26, promoted to `must` at the prd gate because
   R13 depends on it.
6. **Determinism** — default: no randomness anywhere. Stated as R30.

Questions 2 and 3 concern write validation and belong to `workspace-store`. Question 2's default
(`[0.0, 1.0]`) was promoted to `must` there specifically because R13's bound in this feature
depends on salience being bounded.

## Evidence (files read)

- `docs/features/workspace-controller/ticket.md:1-80` — scope authority for this feature.
- `docs/features/workspace-store/decisions.md` — the original grill record; terminology copied
  from `:6-22`, decisions 3, 4, 6, 7, 8, 9 copied unaltered, `## Gate: prd` entries read for the
  verbatim answers that produced decision 11.
- `docs/roadmaps/workspace.md` — the approved split and the R-id allocation.
- `docs/proposal.md:91-95, 215, 234, 239` — architecture, the two mitigations, the Phase 0 row,
  the one-test-per-module rule, the prescribed salience-competition test.
- `docs/decisions.md` — the 2026-10-28 global-workspace entry.
- `pyproject.toml:1-32` — zero runtime dependencies, mypy strict, ruff line-length 100.
- `src/positronic_mind/workspace/__init__.py:1` — the entire existing package: one docstring.

Looked for and not found: any existing tick, controller, inbox, or quarantine symbol under
`src/` (not found); any treatment of starvation, fairness, module failure, or quarantine in
`docs/proposal.md` or `docs/research-review.md` (not found — decisions 8, 9, and 11 are operator
additions at the grill and prd gates, not proposal text).

## Gate: handoff (2026-12-20T21:53:47Z, by Yaima Valdivia)
Question: Requirements review round 1 (`review-log.md`, 2026-12-20): conflicts C1 (R13 bound: zero divisor at `age_weight = 0.0`, and the cap is ignored), C2 (R26 contradicts R13 and depends on the `should` R25), C3 (R23, R25, R26, R28 sourced from defaults, not the operator's words), C4 (R21 has no re-registration signal; the store holds no module callable), C5 (R30 contradicts store R30/R40); `[ADDS SCOPE]` Q1 (module interface), Q2 (schema registration for the roster's paths), Q3 (content of R17/R19 engine writes); Q4 (`ticks_unread` per module or per message), Q5 (unsubscribed inbox messages), Q6 (do writes made in tick N compete in tick N or N+1); editorial rewrite of "Users and current behavior".
Answer (verbatim):
```
C1. Restate R13: with age_weight > 0, a module with unread input executes within
ceil((1 − its_raw_salience) / age_weight) + ceil((n − 1) / max_modules_per_tick) ticks,
where n is the number of registered modules (adjust by +1 if the tick-counting convention
requires it; the test must verify the bound by simulation, including the cap-1 / two
alternating competitors case). With age_weight = 0.0 there is no starvation bound; R12 governs.

C2. Competition and selection are independent. A tick with no candidate has no winner and
delivers nothing, but selection still runs over modules with unread inbox input, and those
modules may execute. Promote R25 to must. R26 is restated accordingly: no winner, nothing
recorded for the competition, selection and aging proceed as on any tick.

C3. Confirmed in my words:
- R23: competition ties break by earliest timestamp, then record order. Selection ties break
  by the timestamp of each module's best unread message, then module registration order.
- R25: confirmed, now must (see C2).
- R26: as restated in C2.
- R28: confirmed, ruff passes at line-length 100, target py311.

C4. Yes. The controller has its own registration (name, callable, writes, subscribes), which
calls Store.register_module. Re-registering a module with the controller clears its
quarantine and consecutive-failure count. Modules are registered only through the controller.

C5. Yes. Narrow R30 to: an identical write sequence under an identical injected clock
produces byte-identical records.

Q1. A module is a callable that receives its drained inbox (tuple of RecordEntry, oldest
first) and returns a sequence of (path, payload) writes. The controller applies them via
Store.write under the module's registered name after the module returns. If the module
raises, none of its writes are applied. If any returned write is rejected by the store, that
counts as a failure for R17/R18 and none of that execution's writes are applied.

Q2. The caller registers schemas with Store.register_schema before the first tick. The
controller does not register path schemas. Update the inherited-obligations note to say so.

Q3. Engine writes carry confidence 1.0 and salience 0.0. Error content:
{"module": <name>, "error": <exception type name>, "message": <str(exception)>}.
Quarantine content: {"module": <name>, "consecutive_failures": <count>}. No traceback.

Q4. Per module: ticks_unread is the number of ticks the module has held unread input without
executing; it resets to 0 when the module executes. Aged salience = highest raw salience
among its unread subscribed messages + age_weight × ticks_unread.

Q5. Winners are delivered to every module (R6), but only messages on subscribed paths count
as unread input for R7, R8 and R13. When a module executes, its whole inbox is drained,
subscribed or not. max_inbox bounds the rest.

Q6. Yes. Tick N's candidates are messages recorded before tick N starts and not yet won.
Writes made during tick N compete from tick N+1.

Editorial: yes, rewrite "Users and current behavior" to describe the shipped store API.
```
Interpretation: R13 restated with the cap term and limited to `age_weight > 0` (resolves the R12/R13 conflict and the first open conflict above); R25 promoted to `must`; R26 restated so selection and aging run on a tick with no candidate; R23, R25, R26, R28 re-sourced to this gate; R21 restated against a controller-owned registration; R30 narrowed as store R30 was (resolves the second and third open conflicts above). New R52 (module interface and registration), R53 (applying a module's writes; a raised exception or a rejected write is a failure and applies none), R54 (candidates of tick N are recorded before tick N starts). R8, R9, R14 restated per module and per subscribed path (Q4, Q5); R17 and R19 state their content, confidence and salience (resolves the fifth and sixth open conflicts above). Schema registration stays with the caller, so the controller has no setup obligation for it (resolves the fourth open conflict above). Q1 returns `(path, payload)` with no action, and `Store.write` needs one (`store.py:74`); not decided here, asked below.

## Gate: handoff, follow-up (2026-12-20T21:57:40Z, by Yaima Valdivia)
Question: (1) "Your Q1 answer has a module return (path, payload), but Store.write needs an action too (store.py:74), and decision 2 says writes are (path, action, payload). Which action does a module write use?" Options: "Triples (Recommended)", "Always post". (2) "R53 says that if any write a module returns is rejected, none of that execution's writes are applied. The store validates and appends one write at a time and can't check a write without recording it (store.py:74-95), and the PRD puts the store out of scope. How should all-or-nothing work?" Options: "Add store batch (Recommended)", "Controller pre-checks", "Stop at first rejection".
Answer (verbatim): (1) "Triples (Recommended)" (2) "Stop at first rejection"
Interpretation: R52: a module returns a sequence of `(path, action, payload)` writes, matching decision 2 and `Store.write`. R53 narrowed: the controller applies the writes in order and stops at the first rejection; writes applied before it stay in the record, and the execution counts as a failure for R17 and R18. A module that raises still has none of its writes applied. No store change.

## Gate: handoff, round 2 blockers (2026-12-20T22:22:26Z, by Yaima Valdivia)
Question: Requirements review round 2 (`review-log.md`) returned REQUIREMENTS: BLOCKED at `max_analyst_rounds` 2: B1 (R34 / acceptance condition 5 still cites the superseded decision-8 bound), B2 (R35 can drop a module's only subscribed message; is `ticks_unread` reset or kept, and does R13 cover such a module), B3 (re-registration: inbox, `ticks_unread`, registration-order position, whether a non-quarantined module may re-register), `[ADDS SCOPE]` B4 (validation for `quarantine_after`), `[ADDS SCOPE]` B5 (a malformed module return is neither failure kind under R17); notes on float key comparison and the stale `docs/roadmaps/workspace.md:35,41`.
Answer (verbatim):
```
B1. Yes. Change acceptance condition 5 to "within R13's bound".

B2. Change R35's drop rule: when an inbox is full, drop the oldest message on a path the
module does not subscribe to; only if every message in the inbox is on a subscribed path,
drop the oldest subscribed message. ticks_unread keeps counting while the module holds any
unread subscribed message, and resets to 0 if it holds none. R13 applies while the module
holds unread subscribed input, using the raw salience of its best remaining unread
subscribed message.

B3. Any registered module may re-register at any time, quarantined or not. Re-registering
replaces its callable, writes and subscribes; clears quarantine and the consecutive-failure
count; keeps its inbox and ticks_unread (unread input is recomputed against the new
subscriptions); and keeps its original position in registration order for R23 tie-breaks.

B4. Yes. quarantine_after is validated >= 0 and construction with a negative value is
rejected, like R10, R11 and R36.

B5. Yes. Anything that goes wrong between calling the module and applying its writes is a
module failure: recorded on workspace/error and counted toward quarantine, and the tick
completes normally. That includes a return that is not a sequence of (path, action, payload)
triples and an iterable that raises while being read. The controller reads the whole return
value before applying any write, so a return that fails while being read applies none.

Notes:
- Floats: no tolerance in the controller. Keys are compared exactly; plain float arithmetic
  is deterministic, which is what R30 needs. Acceptance tests use exactly representable
  values or pytest.approx.
- Roadmap: update docs/roadmaps/workspace.md to the current controller R-ids in this
  feature's changes.
```
Interpretation: Acceptance condition 5 now reads "within R13's bound" (B1, resolves R34). R35's drop rule prefers the oldest unsubscribed message; R14 resets `ticks_unread` to 0 when a module holds no unread subscribed message; R13 applies while the module holds unread subscribed input, keyed on its best remaining one (B2). R21 and R52 state re-registration (B3). R20 validates `quarantine_after >= 0` (B4). R17's failure definition and R53 cover any error between calling the module and applying its writes; the whole return is read before any write is applied (B5). R9 states exact key comparison and its acceptance uses exactly representable values. `docs/roadmaps/workspace.md` lists R52–R54. Next: one analyst pass limited to the edited R-ids (R9, R13, R14, R17, R20, R21, R34, R35, R52, R53) per the handoff skill, then the architect.

## Gate: handoff, round 3 blockers (2026-12-21T03:16:02Z, by Yaima Valdivia)
Question: Limited analyst pass (round 3, `review-log.md`) returned REQUIREMENTS: BLOCKED: B1 (R13's bound, keyed on the best remaining unread subscribed message, can drop below the ticks already waited; where the wait is counted from is unstated), B2 (R14 says no unread subscribed message means `ticks_unread` 0; R21 says re-registering keeps `ticks_unread`); spec notes on `Store.write` raising `TypeError`, R17's fields for a malformed return, `max_inbox = 1`, and stale R34 source, decision 8, and open question 5. Also asked: after the answers, run the architect directly or authorize one more limited analyst pass.
Answer (verbatim):
```
B1. Restate R13 without the per-message term: with age_weight > 0, a non-quarantined module
executes within ceil(1 / age_weight) + ceil((n − 1) / max_modules_per_tick) ticks of the
first tick it holds unread subscribed input since it last executed (plus one if the spec's
tick-counting convention requires it). Salience is never below 0 (store R24), so this bound
holds whatever messages the module receives or loses while it waits. With age_weight = 0.0
there is no starvation bound; R12 governs.

B2. R14's rule holds at all times. Re-registering keeps ticks_unread only if the module
still holds unread subscribed input under its new subscriptions; otherwise it is 0.

Spec items:
- Any exception raised by Store.write is handled like a rejection under R53: the controller
  stops there and it counts as a module failure.
- For a malformed return, R17's "error" is the type name of the exception raised while
  reading the return, and "message" is its text.
- max_inbox = 1 behaves as R35 states; no special case.
- Update R34's source to cite the 22:22:26Z gate, and mark decision 8 and open question 5 as
  superseded by R13 and R26.

I authorize one more limited analyst pass on R13, R14 and R21 before the architect runs.
```
Interpretation: R13 restated with the salience-free bound `ceil(1 / age_weight) + ceil((n − 1) / max_modules_per_tick)`, counted from the first tick the module holds unread subscribed input since it last executed. R14 states its rule holds at all times. R21 keeps `ticks_unread` on re-registration only if unread subscribed input remains under the new subscriptions. R53 treats any exception from `Store.write` as a rejection. R17 names the fields for a malformed return. R35 unchanged. R34's source cites this feature's 22:22:26Z gate; decision 8 and open question 5 marked superseded. One more analyst pass, limited to R13, R14, R21, runs before the architect, as the operator authorized.

## Gate: handoff, round 4 blocker (2026-12-21T17:47:03Z, by Yaima Valdivia)
Question: Limited analyst pass (round 4, `review-log.md`) returned REQUIREMENTS: BLOCKED on R13 alone: B1, counting from "the first tick it holds unread subscribed input since it last executed" fails when the module loses all input (R35 with `max_inbox = 1`), re-registers with subscriptions matching nothing, or leaves quarantine with a count already running. Also asked: run the architect next, or another analyst pass.
Answer (verbatim):
```
B1. R13 in my words: with age_weight > 0, a non-quarantined module executes within
ceil(1 / age_weight) + ceil((n − 1) / max_modules_per_tick) ticks (plus one if the spec's
tick-counting convention requires it), counted from the later of: the tick its ticks_unread
last left 0, and the tick it last became non-quarantined. The guarantee holds only while the
module keeps unread subscribed input; if that input is dropped (R35) and ticks_unread returns
to 0, the count starts again when input next arrives. With age_weight = 0.0 there is no
starvation bound; R12 governs.

No more analyst passes. Apply this and run the architect. The R13 simulation test required
by its acceptance must include the max_inbox = 1, re-registration, and quarantine-then-
re-registration scenarios from round 4.
```
Interpretation: R13 restated in the operator's words. Its acceptance names the round-4 scenarios: `max_inbox = 1`, re-registration with non-matching subscriptions, and quarantine then re-registration. No further analyst pass; the operator's answer closes the requirements review and the architect runs next.

## Gate: handoff, task list (2026-12-21T18:27:42Z, by Yaima Valdivia)
Question: Confirm or reorder the task list (T1–T10: tracer, then constructor validation and competition, selection and aging, inbox bound and re-registration, failure capture and quarantine). `[ADDS SCOPE]` 1: every inbox gets the same `RecordEntry` object, so a module that mutates its content changes what later modules see in the same tick; should each inbox get its own copy? 2: `age_weight = inf` passes `>= 0.0` and `inf × 0` is NaN; should non-finite values be rejected? 3: `str(exc)` can itself raise and escape `tick()`; is a fallback wanted (for example `"<unprintable>"`)?
Answer (verbatim): "Order confirmed; yes to copies, reject non-finite, add fallback"
Interpretation: Task order T1–T10 stands. New R55: each module's inbox receives its own copy of the winner. New R56: `age_weight` must be finite; `inf` and NaN are rejected at construction. New R57: if `str(exc)` raises while R17 builds the error record, `message` is `"<unprintable>"` (the example offered in the question; the answer named no text) and the tick completes. R55 and R56 go in T3/T4, R57 in T9/T10. spec.md changes, so the spec and manifest are re-pinned.

## Gate: implement, T3 test budget (2026-12-21T18:41:43Z, by Yaima Valdivia)
Question: T3 adds about 131 test lines against T4's estimated 40 source lines (about 3.3:1, over the 2:1 budget in docs/pipeline/roles/test-writer.md:22). Accept T3's test lines as written, or send T3 back to drop the three extra assertions?
Answer (verbatim): "Accept T3 as written, continue with T4"
Interpretation: T3's tests stand as written; T4 runs next.

## Gate: implement, T5 test budget (2026-12-21T18:52:23Z, by Yaima Valdivia)
Question: T5 adds about 188 test lines against T6's estimated 50 source lines (about 3.8:1, over the 2:1 budget in docs/pipeline/roles/test-writer.md:22), including one unlisted case (aged_key_exact_reversed) and counting the feeder in R13's n. Accept T5's test lines as written?
Answer (verbatim): "Accept T5 as written, continue with T6"
Interpretation: T5's tests stand as written; T6 runs next.

## Gate: implement, T7 and T9 test budget (2026-12-21T19:01:07Z, by Yaima Valdivia)
Question: T7 adds 123 test lines against T8's estimated 35 source lines (about 3.5:1, over the 2:1 budget in docs/pipeline/roles/test-writer.md:22). Accept T7's test lines as written, and accept T9's in advance?
Answer (verbatim): "Accept T7 as written and T9 in advance, continue with T8"
Interpretation: T7's tests stand as written; T8 runs next. T9 does not stop on the test-line budget unless its overrun is far larger than T3, T5 and T7 (roughly 3.3-3.8:1); any other T9 problem still stops.

## Gate: pr, post-QA defect H1 (2026-12-23T04:40:00Z, by Yaima Valdivia)
Question: none; operator-reported defect while the PR was waiting.
Answer (verbatim):
```
Hold the PR. Defect in R55/R6: controller.py:90 uses copy.deepcopy(winner), which raises
RecursionError out of tick() for content the store accepts (500 nested lists; 400 is fine,
Python 3.14.5). The winner is already in _won, so the message is never delivered.

1. test-writer: add a failing case where a winner with content nested 5,000 levels is
   delivered to every inbox and tick() returns. Also add the deferred R1-2 and R1-3 cases.
2. implementer: replace deepcopy with a per-inbox JSON round trip of the content
   (json.dumps once, json.loads per inbox). Update spec.md where it names copy.deepcopy
   (lines 121, 373-374, 465) and re-pin.
3. Run review round 3, then rerun QA.
```
Interpretation: finding H1 (major, R55/R6). Stage goes back from `pr` to `implement` for T11 (tests: H1, R1-2, R1-3) and T12 (implementation: JSON round trip), then `/review` round 3 and `/qa`. The spec edit is re-pinned in the manifest.

## Gate: pr, H1 test depth (2026-12-23T04:47:42Z, by Yaima Valdivia)
Question: CI (.github/workflows/sdlc-check.yml:17) runs Python 3.11, where the C JSON encoder likely shares the 1000 recursion limit, so the store would reject 5,000-level content. Depth for the H1 test: about 900 (runs everywhere), 5,000 skipped below 3.12, or 5,000 with CI moved to 3.14?
Answer (verbatim):
```
Option 1, but use 700 levels, not 900: on 3.11 the JSON depth probably shares the 1000
recursion limit with pytest's own stack, so 900 is too close. deepcopy needs about 2 frames
per level, so 700 still fails clearly before the fix.

- Build the nested content with a loop, not recursion.
- Before the tick, assert the store accepted the message, so a failure on 3.11 points to the
  setup and not to the controller.
- Add a one-line comment saying why it is 700: deepcopy fails, and the store accepts it on
  3.11.
- Don't change the CI Python version or the recursion limit.
- Note in fix-notes.md and pr-body.md that 3.11 was not run locally; CI is the first check.

Continue with the test-writer.
```
Interpretation: the H1 test uses 700 levels built iteratively, asserts the store accepted the message before `tick()`, and carries a one-line comment on the depth. No CI or recursion-limit change. 3.11 is unverified locally; CI on the PR is the first 3.11 run.

## Gate: review, T11 test budget (2026-12-23T07:10:00Z, by Yaima Valdivia)
Question: T11 adds about 40 test lines against about 5 source lines in T12 (about 8:1, over the 2:1 budget in docs/pipeline/roles/test-writer.md:22). Accept T11's tests as written?
Answer (verbatim):
```
Round 3 is APPROVE, so don't cancel or rerun the review.

Accept T11 as written, over the 2:1 test-line budget. Record it in decisions.md and don't
trim the tests: that would change the reviewed tree and need a round 4.

Now rerun QA on tree 454843f1. Then update pr-body.md with the round 3 result, the new hash,
and the note that Python 3.11 was not run locally and CI is the first check. Make no more
changes outside docs/features/. Run check-feature.sh workspace-controller --run last, after
all doc edits, and report its exit code. Leave the commit to me.
```
Interpretation: T11's tests stand untrimmed; the reviewed tree 454843f1 is final. QA reruns on it, then pr-body.md is updated, then check-feature.sh runs last. Nothing outside docs/features/ changes.

## Gate: pr, post-PR defect H2 (2026-12-23T22:09:56Z, by Yaima Valdivia)
Question: none; operator-reported defect on PR 4 (found by Copilot's review, reproduced on the real code).
Answer (verbatim):
```
PR 4 is open and CI passes on 3.11, but fix one more bug before merge. Copilot's review found
it, and it was reproduced on the real code. Call it H2. Record this answer in decisions.md.

Bug: Controller.state() (controller.py:118-120) returns tuple(slot.inbox), so the snapshot
shares its message content with the live inbox. Changing
state("w").inbox[0].message.content changes what module w receives on its next run, and a
module changing its input rewrites snapshots taken earlier. spec.md:103 says a snapshot
can't be mutated. The store's record is not affected.

1. Move the stage back from pr. Add tasks for H2: test first, then the fix.
2. Test-writer: add tests that fail on the current code, for both directions:
   - with a cap of 1 and a module left waiting, change the content of its snapshot, then
     tick: the module receives the original content.
   - take a snapshot, then let the module change its input when it runs: the earlier
     snapshot is unchanged.
3. Implementer: in state(), copy each entry's content with a JSON round trip, as the H1 fix
   does. Don't use copy.deepcopy. If a small shared helper is cleaner, use it, but keep one
   json.dumps per tick for delivery. Change nothing else.
4. Correct spec.md:103: each snapshot has its own copy of the content, so changing it never
   affects the controller or another snapshot. Merge or fix nothing else there. Re-pin.
5. I authorize review round 4 for this feature only: set max_review_rounds to 4 in this
   feature's state.json. Don't change pipeline.json. Give the reviewer H2 as an open finding.
   Ask it to also check for any other place where mutable content is shared between the
   store, inboxes, snapshots and modules.
6. Rerun QA. Update pr-body.md with H2, the round 4 result, the new tree hash, and that CI
   passed on Python 3.11 for commit f932b30; the new commit needs its own CI run.
7. Run check-feature.sh workspace-controller --run last, after all doc edits, and report its
   exit code. Leave the commit and push to me.

If round 4 finds a blocker or major, stop and ask me.
```
Interpretation: finding H2 (major, R55 and spec's snapshot contract). Stage returns to `implement` for T13 (tests, both directions) and T14 (fix in `state()`). `max_review_rounds` is 4 for this feature only (state.json); pipeline.json unchanged. A blocker or major in round 4 stops for the operator.

## Gate: implement, T13 test budget (2026-12-24T03:59:46Z, by Yaima Valdivia)
Question: T13 adds 31 test lines against a few source lines expected in T14, over the 2:1 budget in docs/pipeline/roles/test-writer.md:22. Accept T13's test lines as written, so the implementer can start T14?
Answer (verbatim): "Accept T13 as written, continue with T14"
Interpretation: T13's tests stand as written; T14 runs next.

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
5. A module with unread input executes within the decision-8 bound, proving no starvation.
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
5. **A tick with no pending writes** — default: no winner, no module executes, nothing recorded;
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

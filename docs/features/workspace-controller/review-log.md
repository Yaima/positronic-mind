# Review log: workspace-controller

## Requirements review (2026-12-20, round 1 of max_analyst_rounds 2)

Blast radius: low (paths: `src/positronic_mind/workspace/` (new controller module plus re-exports in `__init__.py:3-29`), `tests/test_workspace_controller.py`; one package, no auth, permissions, payments, migrations, public API contract consumers, CI, or build config; `positronic_mind.workspace` is imported by nothing outside `tests/`)

Baseline: `workspace-store` has shipped (`src/positronic_mind/workspace/store.py:1-162`, PR 1 `4d61ee3`); `python -m pytest -q` exit 0 (54 passed). `grep -rn -iE 'salience|controller|tick|quarantine|inbox|age_weight|max_modules|subscribes' src tests --include='*.py'` finds only store symbols: no tick, controller, inbox, aging, or quarantine logic exists.

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R5 | extends | `store.py:109-111` `Store.candidates` (all non-reserved records, no won-ness); `Message.salience` `store.py:29` | winner identity must be by record position, not value equality: two `RecordEntry`s can be equal (`store.py:33-36`, frozen dataclass eq) | S |
| R6 | extends | registered-module set is `Store.modules` `store.py:101-103`; inbox is new controller state | reserved paths never delivered (inherited store R22) holds by construction since winners come from `candidates` `store.py:111` | S |
| R7 | new | cap logic; no existing selector (grep above). Reused: none found | none | S |
| R8 | extends | `ModuleRegistration.subscribes` `store.py:49-52` | R6 delivers every winner to every inbox regardless of subscription; a module whose inbox holds only unsubscribed messages has "unread input" (R7, R13) but no rank under R8 | M |
| R9 | new | aged key; no existing code. Reused: none | R9 calls `ticks_unread` per message ("a 0.1-raw-salience message aged"), R14 per module ("its `ticks_unread` resets"); the two readings give different keys for a message delivered after a module has already waited | S |
| R10 | new | constructor validation; Reused candidate for the rejection type: `RejectionError` `store.py:20` (or a builtin) | none | S |
| R11 | new | as R10 | none | S |
| R12 | new | as R10 | conflicts with R13 (see C1) | S |
| R13 | conflicts | see C1, C2 | acceptance needs a multi-tick fake-module harness | M |
| R14 | new | controller state | see R9 | S |
| R17 | extends | `Store.engine_write` `store.py:84-87`, `ERROR_PATH` `store.py:12`; content must pass strict JSON `store.py:144-156` (store R50) | failure-message `content`, `confidence`, `salience` unspecified; subject module cannot be in `source` (`ENGINE_SOURCE` `store.py:15,87`) | M |
| R18 | new | controller state | none | M |
| R19 | extends | `engine_write` `store.py:84-87`, `QUARANTINE_PATH` `store.py:13` | as R17: R19 acceptance says "a quarantine message for that module" but `source` is always `"engine"` | S |
| R20 | new | as R10 | none | S |
| R21 | conflicts | see C4; `Store.register_module` `store.py:69-72` overwrites silently, no hook | — | M |
| R23 | extends | timestamps from injected clock `store.py:56,92`; insertion order = record order `store.py:93` | source is an unanswered default (C3) | M |
| R25 | extends | `candidates` never shrinks `store.py:109-111` (store R41); won-set is controller state | source is an unanswered default (C3); `should` while R26 `must` depends on it (C2) | S |
| R26 | conflicts | see C2, C3 | — | S |
| R35 | new | inbox deque; Reused: none in repo (stdlib `collections.deque(maxlen=)` fits) | interaction with aging when the oldest (age-driving) message is dropped is unstated | S |
| R36 | new | as R10 | none | S |
| R27 | exists (convention) | `pyproject.toml:25-29`, mypy exit 0 per CODEBASE.md | none | S |
| R28 | exists (convention) | `pyproject.toml:21-23` | source is "not separately answered" (store decisions.md:249-258), see C3 | S |
| R29 | exists (convention) | `pyproject.toml:13`; AST stdlib check pattern `tests/test_workspace_store.py:124-125` to reuse | none | S |
| R30 | conflicts | see C5 | — | S |
| R31 | new | constraint only | none | S |
| R32 | new | constraint only | none | S |
| R33 | new | constraint only | depends on C1 | S |
| R34 | new | constraint only | "six acceptance conditions" includes #5 which is R13 (C1) | S |

Every R-id has a `source` cell. C3 questions the validity of four of them.

### Conflicts (must be resolved before handoff)

- **C1. R13 is false as stated, in two ways.** (a) Already logged (`decisions.md:373-383`, unresolved): R12 makes `age_weight = 0.0` supported, which makes R13's divisor zero. (b) New: the bound ignores the cap. With `max_modules_per_tick = 1`, two competitors receiving a fresh 1.0 message every tick, and a module holding one 0.1 message, the competitors alternate and each carries at most one tick of age (1.1), so the 0.1 module first ranks first at age 10 (tick 11 with timestamp tie-break), not tick 9. A scripted reproduction (Evidence) prints `M executes at tick 12` with insertion-order tie-break. The same holds at the default cap of 3 with four or more such competitors. R13's acceptance ("competitors at raw salience 1.0", count unstated) is therefore not provable in general. Changing R13 is a change to a `must`; operator's words needed.
- **C2. R26 contradicts R13 and depends on a `should`.** R26 says a no-candidate tick executes no module but keeps aging; R13 promises a module with unread input *executes* within the bound. In a quiet system (no new candidates) that module ages forever and never runs, so R26's own rationale ("otherwise... decision 8's bound would not hold", `decisions.md:529-532`) is not achieved. Separately, "no pending candidates" can only occur if won messages leave the candidate set, which is R25, a `should`; without R25 `Store.candidates` (`store.py:109-111`) is never empty after the first write and R26 is unreachable.
- **C3. R23, R25, R26 (and R28) cite sources that are not the operator's words.** `rules/scope.md` requires `decision <ts>` to be "the human said it, verbatim in decisions.md". R23/R25/R26 cite "open question N default", and the PRD's own table marks each "answered? no — default stands" (`prd.md` Open questions). R26 adds behavior (aging on a no-op tick). R28's gate record says "not separately answered... not disputed" (`docs/features/workspace-store/decisions.md:249-258`).
- **C4. R21 is not satisfiable as written** (already logged `decisions.md:398-409`, still unresolved). Verified in shipped code: `Store.register_module` (`store.py:69-72`) replaces the dict entry and notifies nothing; the store holds no per-module failure state, so store R42's "clears per-module state" clears nothing the controller owns. Also, nothing in `Store` holds a module's executable: the controller needs its own module registration (callable) that R21's "re-registers" could mean instead.
- **C5. R30 contradicts store R40 and store R30** (already logged `decisions.md:385-396`, unresolved). PRD R30 still forbids "`time`-derived" ordering and demands byte-identical records; the shipped store defaults to `time.time` (`store.py:4,56`), and store R30 was narrowed to "through an identical clock".

### Questions for the user (defaults only where the answer adds no behavior; `[ADDS SCOPE]` items have none)

1. Module interface shape: the ticket says the feature "executes modules through the interface" (`ticket.md`) but no R-id states what an execution receives (drained inbox?) or how it posts (through `Store.write` with its own name, given identity is caller-asserted per `docs/decisions.md:8`). `[ADDS SCOPE]` — no default.
2. Schema registration for the roster's paths (logged `decisions.md:411-421`): is registering schemas a controller requirement, or does the caller do it via `Store.register_schema` (`store.py:62-67`) before ticking? `[ADDS SCOPE]` — no default.
3. Content of R17 and R19 engine writes (logged `decisions.md:423-451`): what `content`, `confidence`, `salience` they carry, and how the subject module is named given `source` is always `"engine"`. `[ADDS SCOPE]` — no default.
4. `ticks_unread`: per module (since last execution) or per message (since delivery)? R9 and R14 read differently. No default (it changes R13's arithmetic).
5. R8 vs R6: does an inbox message on a path the module does not subscribe to count as "unread input" for R7/R13, and is it drained on execution? No default.
6. Do messages a module posts during tick N compete in tick N or tick N+1? Default: N+1 (terminology "collect pending writes → competition" puts collection at tick start; adds no behavior).

### Suggested PRD edits

- "Users and current behavior" is stale: it says `workspace/__init__.py:1` is the whole package and there is "no current behavior to preserve". The store has shipped (`store.py:1-162`, `__init__.py:3-29`); the section should describe the shipped store API the controller builds on. Editorial; no requirement changes.
- Once C1-C5 are answered in the operator's words, re-source the affected rows with the gate timestamp.

## Evidence

Files read: `docs/pipeline/rules/grounding.md`, `docs/pipeline/rules/scope.md`, `docs/pipeline/pipeline.json` (max_analyst_rounds 2), `docs/pipeline/CODEBASE.md` (regenerated 2026-12-20, newer than last src commit 2026-12-19T14:26:25-08:00), `docs/features/workspace-controller/{state.json,ticket.md,prd.md,decisions.md}` (full), `src/positronic_mind/workspace/store.py:1-162`, `src/positronic_mind/workspace/__init__.py:1-29`, `docs/features/workspace-store/prd.md` rows R1, R3, R22, R24, R30, R37-R44, R46-R50, `docs/features/workspace-store/decisions.md:213-258` and grep hits, `docs/features/workspace-store/state.json:1-30`, `docs/roadmaps/workspace.md:1-80`, `docs/proposal.md:89-96,213-216,232-240`, `docs/decisions.md` (grep).
Related sources (`state.json.related`): all four reachable and read; no contradiction with `docs/proposal.md` or `docs/roadmaps/workspace.md`; contradictions with `docs/features/workspace-store` reported as C4, C5.
Commands: `grep -rn -iE 'salience|controller|tick|quarantine|inbox|age_weight|max_modules|subscribes' src tests --include='*.py'` exit 0 (store symbols only); `python -m pytest -q` exit 0 (54 passed); python3 simulation of R13 with cap 1, two fresh 1.0 competitors, `age_weight` 0.1 → printed "M executes at tick 12" exit 0; `python3 -c 'print(0.1+0.1*9)'` → 1.0.
Not found: any controller, tick, inbox, aging, or quarantine code under `src/`; any module-callable registry in the store; any hook on module re-registration; any `conftest.py`.

## Requirements review (2026-12-20, round 2 of max_analyst_rounds 2)

Blast radius: low (paths: `src/positronic_mind/workspace/` (new controller module plus re-exports in `__init__.py:3-29`), `tests/test_workspace_controller.py`; one package; no auth, permissions, payments, migrations, CI, or build config; `positronic_mind.workspace` is imported by nothing outside `tests/`; no store change is required, since R53 was narrowed to "stop at first rejection")

Round-1 conflicts C1-C5 and questions Q1-Q6 were answered at the handoff gate 2026-12-20T21:53:47Z and its follow-up at 21:57:40Z (`decisions.md`, `## Gate: handoff`), and the PRD rows now carry them. Every R-id, including the new R52-R54, has a `source` cell quoting the gate verbatim. R52-R54 do not collide with the store's R-ids (store PRD ends at R51).

R13 restated, checked by simulation of the PRD rules as written (R5, R6, R8, R9, R14, R23, R25, R26, R54, exact rationals). It holds in the operator's scenario (cap 1, two fresh-1.0 competitors, one 0.1 module) and with cap 3 and five competitors. Over 30,000 random adversarial scenarios (n 2-8, cap 1-3, various `age_weight`), the worst overshoot of the un-incremented bound was exactly 1 tick when counted inclusively, which the "+1 if the tick-counting convention requires it" clause covers. With `max_inbox = 0`, no scenario broke the bound.

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R5 | extends | `Store.candidates` `store.py:109-111`; `Message.salience`/`timestamp` `store.py:29-30` | none beyond R25/R54 | S |
| R6 | new | inboxes are controller state; module set from `Store.modules` `store.py:101-103`. Searched: `inbox` in src; nothing reusable | reserved paths are never delivered (store R22), which holds by construction because winners come from `candidates` (`store.py:111`) | S |
| R7 | new | Searched: `max_modules|select` in src; none | none | S |
| R8 | new | `ModuleRegistration.subscribes` `store.py:49-52` | none | M |
| R9 | new | Searched: `age|ticks_unread` in src; none | float keys: `0.3 + 0.1*12 == 1.5000000000000002`, so R9's acceptance and the R23 ties need approximate or exact-rational comparison (spec) | S |
| R10 | new | Reused candidate: `RejectionError` `store.py:20`, or a builtin (spec choice) | none | S |
| R11 | new | as R10 | none | S |
| R12 | new | constructor parameter | none | S |
| R13 | new | simulation above | float `ceil` in a test's bound computation (spec) | M |
| R14 | new | controller state | B2 (drop vs `ticks_unread`) | S |
| R17 | extends | `Store.engine_write` `store.py:84-87`, `ERROR_PATH` `:12`, `POST` `:16`, strict-JSON content `:144-156` | B5 (malformed return) | S |
| R18 | new | controller state | none | S |
| R19 | extends | `engine_write` `store.py:84-87`, `QUARANTINE_PATH` `:13` | none | S |
| R20 | new | constructor parameter | B4 (no validation stated) | S |
| R21 | extends | through R52; `Store.register_module` overwrites in place `store.py:72` | B3 | S |
| R23 | new | competition key from `store.py:29-30`; record order is `_record` order `store.py:93` | B3 (registration order on re-registration) | S |
| R25 | extends | `candidates` never shrinks `store.py:109-111`; won-set must key on record position because equal `RecordEntry`s compare equal (`store.py:33-36`) | none | S |
| R26 | new | controller tick | none | S |
| R35 | new | Reused: stdlib `collections.deque(maxlen=)`; nothing in repo | B2 | S |
| R36 | new | as R10 | none | S |
| R52 | extends | `Store.register_module` `store.py:69-72`, `Store.modules` `:101-103`, `RecordEntry` `:33-36` | B3 | M |
| R53 | extends | `Store.write` `store.py:74-82`, `RejectionError` `:20`; non-Mapping payload already rejected `store.py:145` | B5 | S |
| R54 | extends | snapshot of `Store.record`/`candidates` `store.py:105-111` at tick start | none | S |
| R27 | exists (convention) | `pyproject.toml:25-29` | none | S |
| R28 | exists (convention) | `pyproject.toml:21-23` | none | S |
| R29 | exists (convention) | `pyproject.toml:13`; stdlib-import check pattern in `tests/test_workspace_store.py` | none | S |
| R30 | extends | injected clock `store.py:56-57,92` | engine writes consume clock calls too (`store.py:92`), so they are part of the replay | S |
| R31 | new | constraint only | none | S |
| R32 | new | constraint only | none | S |
| R33 | new | constraint only | none | S |
| R34 | conflicts | B1 | — | S |

### Conflicts (must be resolved before handoff)

Round 2 is `max_analyst_rounds` (`docs/pipeline/pipeline.json:59`). What still blocks is listed below, with no defaults.

- **B1. R34 vs R13.** R34 requires all six acceptance conditions in `decisions.md` to be provable. Condition 5 (`decisions.md:239`) is "executes within the decision-8 bound", and decision 8 (`decisions.md:61-65`) still states `ceil((max_raw_salience − its_raw_salience) / age_weight)`, "9 ticks". Round 1 showed that bound is false, and the gate replaced it in R13 (C1). As written, R34 is a `must` to prove a superseded and false bound.
- **B2. R35 vs R13/R14: inbox drops can remove a module's unread input.** R35 drops the oldest message whatever its path. A module's only subscribed message can therefore be evicted by later unsubscribed winners before the module executes. Simulation: `max_inbox = 2`, cap 1, two hot competitors, a 0.1 module. The module's input arrives at tick 2 and is dropped at tick 4, so it never executes, against an R13 bound of 11. Two things are unstated: what happens to `ticks_unread` when a module loses all unread input without executing (reset or keep), and whether R13's guarantee covers such a module.
- **B3. Controller re-registration (R21, R52) is underspecified.** R21 only says it clears quarantine and the failure count. Unstated: what happens to the module's inbox and `ticks_unread`, whether its position in registration order (the R23 selection tie-break) is kept or moved to the end, and whether re-registering a module that is not quarantined is allowed. `Store.register_module` overwrites in place (`store.py:72`), and a Python dict keeps the key's original position.
- **B4. R20 states no validation for `quarantine_after`.** R10, R11 and R36 each state their validation. R20 does not, and `quarantine_after = -1` has no defined meaning. `[ADDS SCOPE]`
- **B5. Malformed module return value (R52, R53, R17).** R17 defines failure as "the module raises, or a write it returns is rejected". A return that is not a sequence of 3-tuples (wrong arity, not iterable, a lazy iterable that raises partway) raises in the controller, not in the module or the store. That is neither kind of failure, and "the tick completes normally" would not hold. `[ADDS SCOPE]`

### Questions for the user (defaults only where the answer adds no behavior; `[ADDS SCOPE]` items have none)

None beyond B1-B5 (round cap reached).

### Suggested PRD edits

- Once B1 is answered: annotate `decisions.md:239` condition 5 (or R34) as superseded by R13 at gate C1, quoting the operator's words.
- Editorial, adds no behavior: `docs/roadmaps/workspace.md:35` lists the controller's 20 R-ids and says (`:41`) "the controller's set is unchanged", but R52-R54 now exist. That file says the PRD table is the authority, so this is stale, not a conflict.

## Evidence

Files read: `docs/pipeline/rules/grounding.md`, `docs/pipeline/rules/scope.md`, `docs/pipeline/pipeline.json` (grep `max_analyst_rounds` → 2, line 59), `docs/pipeline/CODEBASE.md:1-5` (rerun 2026-12-20; last src commit 2026-12-19T14:26:25-08:00, so current), `docs/features/workspace-controller/{state.json,ticket.md,prd.md,review-log.md}` (full), `docs/features/workspace-controller/decisions.md:33-92,178-262` plus the uncommitted gate sections (git diff), `src/positronic_mind/workspace/store.py:1-162`, `src/positronic_mind/workspace/__init__.py:1-29`, `docs/features/workspace-store/prd.md` (R-id column; rows R37-R39, R42, R43, R46-R50), `docs/roadmaps/workspace.md:30-45`, `docs/proposal.md:91` (grep).
Related sources (`state.json.related`): all four reachable. No contradiction with `docs/proposal.md`, `docs/decisions.md`, or store R42/R48/R49. The roadmap is stale (editorial, above).
Commands: `python -m pytest -q` → 54 passed (exit 0); `python3 -I sim13.py 1` (scratchpad) exit 0: PRD scenarios within the bound, random worst overshoot 1; `python3 -I sim13b.py` exit 0: 30,000 trials, worst overshoot 1, targeted n=4..9 within the bound; `python3 -I sim13c.py` exit 0: `max_inbox=2` → `lost-input` for the 0.1 module at tick 4; `python3 -c 'print(0.3+0.1*12)'` → 1.5000000000000002.
Not found: any controller, tick, inbox, aging, or quarantine code under `src/`; any validation rule for `quarantine_after` in the PRD or `decisions.md`; any statement of inbox, `ticks_unread`, or order effects of controller re-registration; any rule for a malformed module return.

## Requirements review (2026-12-20, round 3: post-limit pass limited to R-ids edited at the gate 2026-12-20T22:22:26Z)

Blast radius: low (paths: `src/positronic_mind/workspace/` (new controller module plus re-exports in `__init__.py`), `tests/test_workspace_controller.py`; one package; no auth, permissions, payments, migrations, CI, or build config; no store change required)

Scope: R9, R13, R14, R17, R20, R21, R34 (via acceptance condition 5, `decisions.md:239`), R35, R52, R53, and how they interact with other rows. Other rows were not reopened. Every row in scope has a `source` cell, and each one quotes the 22:22:26Z gate (`decisions.md:346-377`) verbatim where it was edited. R34 is the exception, noted under edits.

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R9 | new | Searched: `age|ticks_unread` in src; none. Acceptance arithmetic checked: `0.5 + 0.25*4 == 1.5` → True | none | S |
| R13 | conflicts | see B1 | — | M |
| R14 | conflicts | see B2 | none beyond B2 | S |
| R17 | extends | `Store.engine_write` `store.py:84-87`, `ERROR_PATH` `:12`, strict-JSON content `:144-156` (type name and `str(exc)` are str, so content passes) | for a malformed return, the controller detects the problem without the module raising, so the spec must fix what `error`/`message` contain; whether "anything that goes wrong" includes `BaseException` (e.g. `KeyboardInterrupt`) is a spec choice | S |
| R20 | new | constructor validation; same pattern as R10/R11/R36 | none | S |
| R21 | conflicts | see B2. Overwriting in place keeps the key's position: `store.py:72` | a quarantined module keeps growing `ticks_unread` under R14, so after re-registration it ranks with its accumulated age (consistent with gate B3) | S |
| R34 | extends | condition 5 now reads "within R13's bound" (`decisions.md:239`), consistent with R13; provable by simulation with fakes | inherits B1: the condition is only provable once R13 is | S |
| R35 | new | Reused: stdlib `collections.deque` is not enough for a preference-ordered drop; a list scan per delivery is enough. Searched `inbox` in src; none | under the gate's wording the incoming message is never the one dropped, so with `max_inbox = 1` one unsubscribed winner evicts a module's only subscribed message. R14's second acceptance case depends on this, and R13 is vacuous afterwards. Consistent with the gate; noted for the spec | S |
| R52 | extends | `Store.register_module` `store.py:69-72` (rejects the name `"engine"` `:70-71`), `Store.modules` `:101-103`, `RecordEntry` `:33-36` | none | M |
| R53 | extends | `Store.write` `store.py:74-82`, `RejectionError` `:20` | `Store.write` can raise a non-`RejectionError`: a list `path` raises `TypeError` at `store.py:75` (probe below). R17's "anything that goes wrong" makes this a failure, but R53's stop rule names only "the store rejects a write". The spec should stop on any exception from `Store.write` too, or put type checks in the shape check | S |

### Conflicts (must be resolved before handoff)

This pass is past `max_analyst_rounds` (2, `docs/pipeline/pipeline.json:59`). What blocks is listed below, with no defaults and no questions.

- **B1. R13 as edited is false in the "best remaining" reading.** The gate (`decisions.md:353-355`) and R13 key the bound on "the raw salience of its best remaining unread subscribed message", which can rise during a wait. A module that has waited k ticks on a low message and then receives a higher subscribed one gets a smaller bound than k. Simulation of the round-3 rules (R5, R6, R8, R9, R14, R23, R25, R26, R35's new drop order, R54; exact rationals; 20,000 random scenarios) gives a worst overshoot of 5 ticks. Seed 4484: n=7, cap 2, `age_weight` 0.1, `max_inbox` 3. Module 5 waited 8 ticks with a best of 0.3 (bound 10). A 1.0 subscribed message then arrived, which makes the bound 3, and the module still did not execute that tick. Keying on the **lowest** best during the wait gives 0 overshoot in all 20,000 scenarios. Keying on the best when the wait started gives an overshoot of 5. R13 also does not say where the wait is counted from. Changing R13 changes a `must`, so it needs the operator's words.
- **B2. R14 contradicts R21 on re-registration.** R14: "A module that holds no unread subscribed message has `ticks_unread` 0" (gate B2: "resets to 0 if it holds none"). R21: re-registering "keeps its inbox and `ticks_unread`, with unread input recomputed against the new subscriptions" (gate B3). Take a module with `ticks_unread` 5 that re-registers with subscriptions matching nothing in its inbox. R14 makes it 0; R21 keeps 5. The difference shows at the next tick: if a winner on a new subscription arrives, its selection key is r + 0.5 under R21 and r under R14. Neither row says whether the R14 reset is an invariant or happens only at the end of a tick.

### Questions for the user

None (past the round cap).

### Suggested PRD edits

- Editorial: R34's source cell cites only decision 2026-11-03. Condition 5 changed at 2026-12-20T22:22:26Z (B1, `decisions.md:348`), so the cell could also quote "Change acceptance condition 5 to "within R13's bound"".
- Editorial: decision 8 (`decisions.md:61-65`) still states the superseded `ceil((max_raw_salience − its_raw_salience) / age_weight)` bound and "9 ticks" without a pointer to the C1 gate. Open question 5 (`decisions.md:253-257`) still says a no-op tick runs no module, which the C2 gate superseded. Neither is an R-id. Annotating both would prevent misreading.

## Evidence

Files read: `docs/pipeline/rules/grounding.md`, `docs/pipeline/rules/scope.md`, `docs/features/workspace-controller/{state.json,ticket.md,review-log.md}` (full), `prd.md` rows R5-R14, R17-R21, R23, R25, R26, R30, R34-R36, R52-R54 (grep), `decisions.md:33-107,229-378`, `src/positronic_mind/workspace/store.py:1-162`, `docs/pipeline/CODEBASE.md:1-5` (rerun 2026-12-20; last src commit 2026-12-19T14:26:25-08:00, so current), `docs/pipeline/pipeline.json:59`, `.claude/skills/handoff/SKILL.md:14-15`, `docs/roadmaps/workspace.md` (grep: `:36` now lists R52-R54, so the round-2 stale note is resolved).
Related sources (`state.json.related`): all four reachable. Only the roadmap and the store were rechecked in this limited pass; no new contradiction.
Commands: `python3 -I sim_r3.py 20000` (scratchpad) exit 0 → overshoot current-best/start-best/min-best `[5, 5, 0]`; `python3 -I sim_r3_trace.py` exit 0 → seed 4484 trace above; `python -I -c` store probe exit 0 → `TypeError cannot use 'list' as a set element` from `Store.write`, and `0.5+0.25*4==1.5` True; `python -m pytest -q` → 54 passed.
Not found: any statement of where R13's wait is counted from; any statement of when R14's reset to 0 applies (invariant or end of tick); any controller, inbox, aging, or quarantine code under `src/`.

## Requirements review (2026-12-20, round 4: limited pass on R13, R14, R21, authorized at the gate 2026-12-21T03:16:02Z)

Blast radius: low (paths: `src/positronic_mind/workspace/` (new controller module plus re-exports in `__init__.py`), `tests/test_workspace_controller.py`; one package; no auth, permissions, payments, migrations, CI, or build config; no store change required)

Scope: R13, R14, R21 as edited at the 03:16:02Z gate (`decisions.md:383-407`), and how they interact with other rows. Other rows were not reopened. All three have a `source` cell that quotes the 03:16:02Z gate verbatim (`prd.md:58,59,64`). The round-3 editorial notes are done: decision 8 (`decisions.md:61-62`) and open question 5 (`decisions.md:253-254`) are marked superseded, condition 5 reads "within R13's bound" (`decisions.md:241`), and R34's source cites 22:22:26Z (`prd.md:127`).

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R13 | conflicts | see B1. Bound arithmetic: salience is in `[0.0, 1.0]` (`store.py:147-148`, store R24), so `ceil(1 / age_weight)` is salience-free as the gate says | none beyond B1. Not a problem: `n` growing mid-wait. With `n` taken at the start of each wait, 20,000 scenarios that add registrations mid-run show 0 overshoot | M |
| R14 | new | Searched: `ticks_unread|inbox|quarantin` in `src`; only the reserved-path constants `store.py:13-14`. The "at all times" invariant agrees with R21's re-registration rule and with R26 and R35 | the invariant reset to 0 is the reason B1's counting origin fails | S |
| R21 | extends | `Store.register_module` overwrites in place (`store.py:72`), so the key keeps its dict position. R21's `ticks_unread` rule now matches R14 (round-3 B2 resolved) | a re-registered quarantined module is covered by B1 | S |

### Conflicts (must be resolved before handoff)

This pass is past `max_analyst_rounds` (2, `docs/pipeline/pipeline.json:59`). What blocks is listed below, with no defaults and no questions.

- **B1. R13 counts from the wrong tick, so the bound is false whenever a module loses all its unread subscribed input before it executes.** R13 counts from "the first tick it holds unread subscribed input since it last executed" (`prd.md:58`, gate `decisions.md:390-391`). R14, which now holds at all times, resets `ticks_unread` to 0 when that input is gone (`prd.md:59`). The bound's age term is therefore lost, but the clock keeps running. Three paths lead there:
  (a) R35 with `max_inbox = 1`. One unsubscribed winner evicts the only subscribed message. The gate says "max_inbox = 1 behaves as R35 states; no special case", and R14's own acceptance case is this situation. Trace: n=2, cap 1, `age_weight` 0.5, bound 3. C is registered first and subscribes p0 and p1. M subscribes p0. Winners alternate p0/p1 at 0.5. M holds input on every odd tick, loses it on every even tick, and never executes: 11 ticks past its first input by tick 12. R13's own acceptance scenario ("a small `max_inbox` with winners on paths the module does not subscribe to") includes this case.
  (b) R21 re-registration with subscriptions that match nothing in the inbox, followed later by new input.
  (c) A module that gained input while quarantined and is then re-registered under R21. It is non-quarantined, and its "first tick since it last executed" can be any number of ticks back, so it is already past the bound when R13 starts to apply.
  The gate's rationale "the bound holds whatever messages the module receives or loses while it waits" (`decisions.md:392-393`) does not hold for losing all of them. Simulation of the round-4 rules over 20,000 random scenarios per run (n 2-7, cap 1-3, `age_weight` 1/2-1/10, `max_inbox` 0-3, exact rationals) gives these worst overshoots. Counted as R13 states: 109 ticks with `max_inbox = 1`; 28 with `max_inbox` ≥ 2 plus re-registration; 0 with `max_inbox` ≥ 2 and no re-registration. Counted from the most recent tick the module began holding unread subscribed input (the tick `ticks_unread` last left 0): 0 in every run, including mid-run registrations. Under that count the module in (a) has no guarantee to execute, which matches the round-2 gate's "R13 applies while the module holds unread subscribed input" (`decisions.md:357-359`). Changing R13 changes a `must`, so it needs the operator's words.

### Questions for the user

None (past the round cap).

### Suggested PRD edits

None beyond B1.

## Evidence

Files read: `docs/pipeline/rules/grounding.md`, `docs/pipeline/rules/scope.md`, `docs/pipeline/pipeline.json` (`max_analyst_rounds` 2, `:59`), `docs/pipeline/CODEBASE.md:1-5` (rerun 2026-12-20; last src commit 2026-12-19T14:26:25-08:00, so current), `docs/features/workspace-controller/{state.json,review-log.md}` (full), `decisions.md:55-66,247-262,340-407`, `prd.md` rows R5-R14, R17-R19, R21, R23, R25, R26, R34-R36, R52-R54 (grep), `docs/features/workspace-store/prd.md` row R24, `src/positronic_mind/workspace/store.py:13-14,69-72,147-148` (grep and sed).
Related sources (`state.json.related`): all four entries are reachable. Only store R24 was rechecked in this limited pass; no new contradiction.
Commands, all run in the scratchpad:
- `python3 -I sim_r4.py 20000 0` exit 0: `[109, 0]`.
- `python3 -I sim_r4.py 20000 1` exit 0: `[108, 0]`.
- `python3 -I sim_r4_nomax1.py 20000 0` exit 0: `[0, 0]`.
- `python3 -I sim_r4_nomax1.py 20000 1` exit 0: `[28, 0]`.
- `python3 -I sim_r4_grow.py 20000 1` exit 0: `[29, 0]`.
- `python3 -I trace_r4.py` exit 0: M never executes over 12 ticks.
- `grep -rn -iE "ticks_unread|inbox|quarantin" src --include='*.py'` exit 0: reserved-path constants only.

The bracketed pairs are worst overshoot `[counted from first input since last execution, counted from last regain of input]`.
Not found: any statement in R13 of how a loss of all unread subscribed input, or a quarantine period, affects the tick the wait is counted from; any controller, inbox, aging, or quarantine code under `src/`.

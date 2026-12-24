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

## Review round 1 (2026-12-21, HEAD abfe02e, working tree hash a52b3b4edb5305083b9efde61799d37d05f50a4f)
VERDICT: CHANGES_REQUESTED
Tree: 9c2e568d54c3c7d2124717d65bed806a21702a5a
Stopping criterion for next round: another round is justified only by a blocker or major. R1-1 (major) must be closed by a test that fails when `controller.py:75-76` is reverted. Minors and nits alone do not justify a round.

### Checks run
| command | exit code |
|---|---|
| `python -m pytest -q` | 0 (106 passed) |
| `python -m ruff check src tests` | 0 |
| `python -m mypy` | 0 (no issues in 10 source files) |
| `python -m pip_audit` | 0 (no known vulnerabilities; the local package `positronic-mind` 0.0.1 is skipped as not on PyPI) |
| `coverage_cmd` | not set (`""` in pipeline.json) |
| `python -m ruff check --select BLE src/positronic_mind/workspace/controller.py` | 0 |
| mutation runs against a copy of `src/` (scratchpad), real `tests/` with `PYTHONPATH` override; see Evidence | 31 mutants, 5 survivors |

Inputs: `state.json.spec_sha` abea6f01… equals `git hash-object docs/features/workspace-controller/spec.md`. The diff is not empty. No data-model.md, so step 12 does not apply.

### Requirement coverage
| R-id | spec | implementation | test | status |
|---|---|---|---|---|
| R5 | spec.md §R5, data flow 2 | controller.py:79-86 | test_workspace_controller.py::test_R5_R23_R25_R26_R54_competition[highest_raw_wins]; tracer | met |
| R6 | §R6, data flow 3 | controller.py:87-90 | tracer; ::test_R6_R18_R19_R20_R21_R33_quarantine[quarantined_still_receives_delivery] | met |
| R7 | §R7 | controller.py:171 | ::test_R7_R8_R9_R12_R23_R33_selection[default_cap_three_of_eight] | met |
| R8 | §R8 | controller.py:159-171, 147-149 | ::test_R7_…_selection[aged_rank_cap_two, unsubscribed_only_not_selected] | met |
| R9 | §R9 | controller.py:168 | ::test_R7_…_selection[aged_key_exact, aged_key_exact_reversed] | met |
| R10 | §R10 | controller.py:43,48-49 | ::test_R10_R11_R20_R36_constructor_defaults_and_rejections[cap_zero]; R7 default case | met |
| R11 | §R10/R11 | controller.py:44,50-51 | ::test_R10_…[age_weight_negative] | met |
| R12 | §R12 | controller.py:168 (no special case) | ::test_R7_…_selection[age_weight_zero_unaged] | met |
| R13 | §R13 convention | controller.py:78-114 (emergent) | ::test_R13_starvation_bound[6 scenarios] | met |
| R14 | §R14, data flow 3/5/6 | controller.py:91-93, 98-100, 111-114 | ::test_R14_R26_R52_aging_and_drain; ::test_R14_R33_R35_R36_inbox_bound[only_subscribed_dropped_resets_age] | met |
| R17 | §R17 | controller.py:102-107, 120-133 | ::test_R17_R53_module_failures[7 cases] | met |
| R18 | §R18 | controller.py:108-109, 134-136, 162-163 | ::test_R6_…_quarantine[consecutive_not_cumulative] | met |
| R19 | §R19 | controller.py:137-145 | ::test_R6_…_quarantine[quarantine_record] | met |
| R20 | §R20 | controller.py:45,52-53,135 | ::test_R10_…[quarantine_after_negative]; ::test_R6_…_quarantine[zero_disables] | met |
| R21 | §R21, register step 3 | controller.py:72-76 | ::test_R21_R23_R52_reregistration; ::test_R6_…_quarantine[reregister_clears_quarantine] | partial (R1-1: the "ticks_unread … 0 if none is" clause is not exercised; reverting controller.py:75-76 passes all 106 tests) |
| R23 | §R23 | controller.py:82-85, 167-170 | ::test_R5_…_competition[equal_salience_*]; ::test_R7_…_selection[tie_registration_order, aged_key_exact*] | met (R1-3 minor gap on the best-message tie) |
| R25 | §R25 | controller.py:62,80,86 | ::test_R5_…_competition[winner_not_candidate_again] | met |
| R26 | §R26 | controller.py:81 (skip), 95-114 | ::test_R5_…_competition[no_candidate_still_executes]; ::test_R14_…[no_candidate_unselected_age] | met |
| R27 | §R27/R28 | whole module annotated | `python -m mypy` exit 0 | met |
| R28 | §R27/R28 | — | `python -m ruff check src tests` exit 0 | met |
| R29 | §R29/R31/R32 | controller.py:3-15 (stdlib + store) | test_workspace_store.py::test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io[controller.py] | met |
| R30 | §R30 | explicit sort keys controller.py:84,169; won-set only probed | ::test_R30_replay_is_identical | met |
| R31 | §R29/R31/R32 | no thread/async | AST check [controller.py] | met |
| R32 | §R29/R31/R32 | no I/O | AST check [controller.py]; `git status --short` after the run shows no new files | met |
| R33 | §R33 | no code path | age_weight_zero_unaged, zero_disables, zero_is_unbounded_200; combined construction at test_workspace_controller.py:117 | met |
| R34 | §R34 | — | full suite exit 0 with fakes only | met |
| R35 | §R35, data flow 3 | controller.py:88-89, 151-157 | ::test_R14_R33_R35_R36_inbox_bound[drops_oldest_unsubscribed_first, drops_oldest_subscribed_when_all_subscribed] | met (R1-2 minor gap: "oldest" among several unsubscribed not discriminated) |
| R36 | §R10/R36 | controller.py:46,54-55,88 | ::test_R10_…[max_inbox_negative]; ::test_R14_…[zero_is_unbounded_200] | met |
| R52 | §R52 | controller.py:64-71, 98, 103 | tracer; ::test_R14_…_aging_and_drain[executed_drained_and_reset]; ::test_R21_…[engine_name_rejected] | met |
| R53 | §R53, data flow 5.2 | controller.py:102-105 | tracer; ::test_R17_R53_module_failures | met |
| R54 | §R54, data flow 1 | controller.py:79 | tracer; ::test_R5_…_competition[write_during_tick_competes_next] | met |
| R55 | §R55 | controller.py:90 | ::test_R55_each_inbox_gets_its_own_copy | met |
| R56 | §R56 | controller.py:50 | ::test_R10_…[age_weight_nan, age_weight_inf] | met |
| R57 | §R57 | controller.py:121-124 | ::test_R17_R53_module_failures[unprintable_exception] | met |
| store R22 (inherited, delivery) | §Inherited | controller.py:79 (`candidates` excludes reserved paths) | tracer; ::test_R17_R53_module_failures (no ERROR_PATH in any inbox) | met |

### Findings
| id | severity | confidence | file:line | R-id | problem | reproduction | suggested fix |
|---|---|---|---|---|---|---|---|
| R1-1 | major | 85 | src/positronic_mind/workspace/controller.py:75-76; tests/test_workspace_controller.py:514-515 | R21, R14 | The re-registration reset of `ticks_unread` (R21: "0 if none is") is not exercised by any test. Case `ticks_unread_zero_when_no_input_remains` asserts 0 only after tick 3, where end-of-tick aging (controller.py:114) zeroes it anyway; R13 row `reregister_nonmatching_then_input` has the same masking. Reverting the hunk leaves a stale age that inflates the module's selection key when input on the new subscription arrives in the next tick, so it runs ahead of a module it should lose the registration tie to. | (1) Remove controller.py:75-76 in a copy of `src/`, run the real suite with `PYTHONPATH` on the copy: `106 passed`, exit 0. (2) Scenario (scratchpad `demo.py`): cap 1, age_weight 0.25; x [A,B], n [C], m [A]; feed A 0.5, tick; feed B 0.9, tick (m ticks_unread 2); re-register m with subscribes [C]; feed C 0.5, tick. Real code: `ticks_unread 0` after re-registration, executions `['x','x','n']`. Hunk reverted: `ticks_unread 2`, executions `['x','x','m2']`, so m runs on a stale age and wins a tie that R23 gives to n. | Test-writer adds a case that tells the two apart: assert `controller.state("a").ticks_unread == 0` right after the re-register hook (before the tick), or add the scenario above, where a message on the new subscription arrives in the tick right after re-registration. No source change is needed; the implementation is correct. |
| R1-2 | minor | 90 | tests/test_workspace_controller.py:469-470 | R35 | The drop rule's "oldest" unsubscribed message is never told apart from another unsubscribed one. Each case holds at most one unsubscribed message when a drop happens. The PRD's own acceptance scenario is tested as written, so this is filed as a minor coverage gap, not a missing criterion. | Mutant: iterate `controller.py:153` in reverse (drop the newest unsubscribed): `106 passed`. | Add a case with two unsubscribed messages in a full inbox and assert that the older one is dropped. |
| R1-3 | minor | 80 | tests/test_workspace_controller.py:258-294 | R23 | spec.md data flow 4 picks a module's best message by earliest timestamp on a salience tie. That timestamp then feeds the selection tie-break. No case has a module holding two equal-salience messages with different timestamps. | Mutant: `controller.py:167` key `-e.message.timestamp`: `106 passed`. | Add a selection case where a module's two equal-salience unread messages have different timestamps and the tie against a second module turns on the earlier one. |
| R1-4 | nit | 90 | src/positronic_mind/workspace/controller.py:106,123 | R28 | `# noqa: BLE001` suppresses a rule the repo does not enable (`pyproject.toml` `[tool.ruff]` has no `select`). It loosens no check that runs, so it is not a suppressed-lint blocker. It is inert annotation. | `ruff check --select BLE controller.py` exit 0 with the noqa in place; the repo's `ruff check src tests` exit 0. | Optional: drop the noqa and keep the R17/R57 comment. |

### Carried forward from round 0
None. This is the first code-review round. The earlier entries in this file are requirements-review rounds.

### What I did not check (and why)
- Coverage percentage: `coverage_cmd` is empty and `min_coverage_percent` is 0. I used mutation runs instead (Evidence).
- I could not create a scratch `git worktree`. `git worktree add` failed without output, and copying test files to scratch is blocked by the guard-git hook. Mutants ran on a copy of `src/` in the scratchpad, against the real `tests/`, with `PYTHONPATH` pointing at the copy. I confirmed the copy was the module imported. The real `src/` and `tests/` were never modified.
- `security_cmd` (pip_audit) checks dependencies only. The feature adds none (R29). The diff touches no network, auth, deserialization, or file boundary. The engine identity boundary is unchanged: only the controller calls `engine_write` (controller.py:125,137). Unbounded growth: `_won` (controller.py:62) and the per-tick `store.candidates` decode grow with the record. spec.md "Risks" accepts this, and `max_inbox = 0` is opt-in.
- Re-entrancy (a module calling `tick`/`register` from inside its callable) and `BaseException` propagation are not guarded. spec.md "Risks" lists both as accepted, so neither is a finding.
- Constructor parameters are not type-checked: a float `max_modules_per_tick` passes validation, then fails at slicing. A non-numeric value raises `TypeError` instead of `RejectionError`. No R-id asks for type validation, and mypy strict covers typed callers. Not a finding.
- The test-to-source ratio is about 3.9:1 (685 test lines against 177 source lines), over the 2:1 guideline. The operator accepted this at the T3, T5, T7 and T9 gates (decisions.md), and the unlisted `aged_key_exact_reversed` at the T5 gate. Not re-filed.

## Evidence
- Read in full: `src/positronic_mind/workspace/controller.py:1-172`, `src/positronic_mind/workspace/store.py:1-163`, `tests/test_workspace_controller.py:1-685`; diff of `src/positronic_mind/workspace/__init__.py`, `tests/test_workspace_store.py:124`, `docs/roadmaps/workspace.md`, `decisions.md`.
- Read: `spec.md:1-517`, `tasks.md`, `prd.md` functional and non-functional tables plus inherited obligations, `ticket.md` (head), `state.json`, `pipeline.json`, `rules/review-standards.md` (grep), `pyproject.toml` `[tool.ruff]`.
- `git hash-object docs/features/workspace-controller/spec.md` → abea6f01b33112a01c18aca5f6ee518bde169869, equal to `state.json.spec_sha`.
- Checks: pytest exit 0 (106 passed); ruff exit 0; mypy exit 0; pip_audit exit 0.
- Mutation script (scratchpad `mut/mutate.py`), 31 mutants. Killed: no_deepcopy, sel_ts_reversed, sel_no_ts, comp_ts_reversed, comp_index_reversed, no_won_set, drop_always_oldest, drop_newest_sub, ge_vs_gt_inbox, no_reset_failures_on_success, rereg_no_clear_q, rereg_no_reset_failures, rereg_always_zero_age, aging_all_inbox, quarantined_not_delivered, quarantined_ages_not, q_threshold_gt, no_isfinite, apply_while_reading, unread_all_inbox_select, no_drain_unsub, age_weight_ignored, select_no_quarantine_skip, no_qafter_zero_guard, no_unprintable_fallback. Survived (106 passed each):
  - best_ts_reversed → R1-3.
  - drop_newest_unsub → R1-2.
  - rereg_always_keep_age / no_rereg_ifblock_KEEP → R1-1.
  - no_post_delivery_invariant: equivalent. With no unread input, a module is not eligible for selection and aging zeroes its count in the same tick, so `state()` can never observe the difference between ticks.
  - quarantine_rec_count_after: equivalent, because `slot.failures == quarantine_after` at the moment of the write.
- Scratchpad `mut/demo.py`: real `after rereg ticks_unread 0`, `ran ['x','x','n']`; with controller.py:75-76 removed, `after rereg ticks_unread 2`, `ran ['x','x','m2']`.
- `bash docs/pipeline/enforcement/tree-hash.sh` → 9c2e568d54c3c7d2124717d65bed806a21702a5a, exit 0. `git stash create` → a52b3b4e…, exit 0.
- Looked for and not found: deleted or weakened existing tests (the only change to test_workspace_store.py is one added parametrize value); CI or lint config edits; QA scratch test files; a duplicate controller, inbox or tick implementation elsewhere in `src/`.

## Review round 2 (2026-12-21, HEAD abfe02e, working tree hash 1890b7fcb50888bde9c5679881762507b53ba815)
VERDICT: APPROVE
Tree: 39f5481f6091f5370db636c8f164217155ab4470
Stopping criterion for next round: none needed. Only a new blocker or major (for example a regression introduced by a later edit) would justify another round. The minors and the nit carried forward below do not.

### Checks run
| command | exit code |
|---|---|
| `python -m pytest -q` | 0 (106 passed) |
| `python -m ruff check src tests` | 0 |
| `python -m mypy` | 0 (no issues in 10 source files) |
| `python -m pip_audit` | 0 (no known vulnerabilities; local `positronic-mind` 0.0.1 skipped as not on PyPI) |
| `coverage_cmd` | not set (`""` in pipeline.json) |
| mutants on scratchpad copies of `src/` against the real `tests/` (`PYTHONPATH` override; imported path confirmed) | see Evidence |

Inputs: `state.json.spec_sha` abea6f01… equals `git hash-object docs/features/workspace-controller/spec.md`. Diff not empty. No data-model.md, so step 12 does not apply.

Re-read scope: of the files in `state.json.last_reviewed_files`, only `tests/test_workspace_controller.py` changed hash (093b331e… → 6a892cb4…). It was re-read around the change (`_drive` 216-250, `_rereg` 365-377, the re-registration table 511-541). `controller.py` (52a4903d…), `__init__.py` (c0b344f1…) and `tests/test_workspace_store.py` (a230d185…) are byte-identical to round 1. The other changes since round 1 are documents only: `tasks.md` check-offs and the operator's test-budget gates in `decisions.md`.

### Requirement coverage
Unchanged from round 1, except for R21.
| R-id | spec | implementation | test | status |
|---|---|---|---|---|
| R21 | §R21, register step 3 | controller.py:72-76 | test_workspace_controller.py::test_R21_R23_R52_reregistration[ticks_unread_zero_when_no_input_remains, ticks_unread_kept_when_input_remains] (assert at :375, right after `register`, before the tick); ::test_R6_…_quarantine[reregister_clears_quarantine] | met |
| R5-R14, R17-R20, R23, R25-R36, R52-R57, store R22 (inherited) | as round 1 | as round 1 (controller.py unchanged) | as round 1 | met (R23 and R35 keep the minor gaps R1-3 and R1-2) |

### Findings
No new findings this round.

### Carried forward from round 1
| id | severity | status | evidence |
|---|---|---|---|
| R1-1 | major | fixed | `_rereg(..., unread=...)` (test_workspace_controller.py:365-377) now asserts `state(name).ticks_unread` right after `register`, before end-of-tick aging can hide it. Mutant `rereg_keep` (controller.py:75-76 replaced by `pass`) fails `test_R21_R23_R52_reregistration[ticks_unread_zero_when_no_input_remains]`. Mutant `rereg_zero` (reset unconditionally) fails `[ticks_unread_kept_when_input_remains]` and `test_R13_starvation_bound[quarantined_gains_input_then_reregistered]`. |
| R1-2 | minor | open | Mutant `drop_newest_unsub` (iterate controller.py:153 in reverse) still gives `106 passed`. Coverage gap only; R35's stated acceptance scenario is tested. |
| R1-3 | minor | open | Mutant `best_ts_rev` (controller.py:167 key `-e.message.timestamp`) still gives `106 passed`. Coverage gap only. |
| R1-4 | nit | open | `# noqa: BLE001` remains at controller.py:106,123. Inert; ruff selects no BLE rules. |

### What I did not check (and why)
- Coverage percentage: `coverage_cmd` is empty and `min_coverage_percent` is 0. I used targeted mutants instead.
- No scratch `git worktree`, for the same reason as round 1. Mutants ran on copies of `src/` in the scratchpad against the real `tests/`. The real `src/` and `tests/` were not modified.
- `security_cmd` (pip_audit) audits dependencies only. The diff adds none. `controller.py` is unchanged since the round-1 security reading, so the boundaries were not re-walked.
- I did not re-read the unchanged parts of the test file line by line. The test count is unchanged at 106, and no case id from round 1 is missing.
- The test-to-source ratio is still above 2:1. The operator accepted this at the T3, T5, T7 and T9 gates (decisions.md), so it is not re-filed.

## Evidence
- `git hash-object` on the four files in `last_reviewed_files`: only `tests/test_workspace_controller.py` differs (6a892cb4a065a2797fe7877acfd66077fe17c017).
- Read: `src/positronic_mind/workspace/controller.py:1-171` (full), `tests/test_workspace_controller.py:1-32,200-400,495-569`, `state.json`, `pipeline.json`, review-log round 1, `git diff HEAD -- tasks.md decisions.md`.
- Mutants (scratchpad `r2/<name>`), each run as `PYTHONPATH=<copy> python -m pytest -q tests`. `rereg_keep`: 1 failed, 105 passed. `rereg_zero`: 2 failed, 104 passed. `drop_newest_unsub`: 106 passed. `best_ts_rev`: 106 passed.
- `bash docs/pipeline/enforcement/tree-hash.sh` → 39f5481f6091f5370db636c8f164217155ab4470, exit 0. `git stash create` → 1890b7fc…, exit 0.
- Looked for and not found: any source change since round 1; deleted or weakened tests; CI or lint config edits; QA scratch test files.

## Review round 3 (2026-12-23, HEAD abfe02e, working tree hash 901159187ddfbd1c4592ae5d55c10ffc75f35c2b)
VERDICT: APPROVE
Tree: 454843f1c9f556cc067629bdd3bd9684a62cd86b
Stopping criterion for next round: none needed. Another round is justified only by a new blocker or major, for example a failure of the H1 case on Python 3.11 in CI. The nits below do not justify one.

### Checks run
| command | exit code |
|---|---|
| `python -m pytest -q` (Python 3.14.5) | 0 (109 passed) |
| `python -m ruff check src tests` | 0 |
| `python -m mypy` | 0 (no issues in 10 source files) |
| `python -m pip_audit` | 0 (no known vulnerabilities; local `positronic-mind` 0.0.1 skipped as not on PyPI) |
| `coverage_cmd` | not set (`""` in pipeline.json) |
| mutants on scratchpad copies of `src/` against the real `tests/` (`PYTHONPATH` override; imported path confirmed per mutant) | see Evidence |

Inputs: `state.json.spec_sha` 9b2c715f… equals `git hash-object docs/features/workspace-controller/spec.md`. The diff is not empty. There is no data-model.md, so step 12 does not apply.

Re-read scope: from `last_reviewed_files`, two files changed hash. `controller.py` (52a4903d… → cd36cbe0…) was re-read in full. The diff against the round-2 blob touches only imports, `:87` and `:91-92`. `tests/test_workspace_controller.py` (6a892cb4… → 838d05dc…) was diffed against the round-2 blob: it adds `_depth` and `test_R55_R6_deeply_nested_winner_delivered_to_every_inbox` (:204-228), `test_R23_best_message_tie_uses_earliest_timestamp` (:333-345), and the table case `drops_older_of_two_unsubscribed` (:514-516). No existing line was removed or changed. `__init__.py` and `tests/test_workspace_store.py` are byte-identical to round 2.

### Requirement coverage
Unchanged from round 2 except for these rows:
| R-id | spec | implementation | test | status |
|---|---|---|---|---|
| R55 | §R55, data flow 3 | controller.py:87, 91-92 | ::test_R55_each_inbox_gets_its_own_copy; ::test_R55_R6_deeply_nested_winner_delivered_to_every_inbox | met |
| R6 | data flow 3 | controller.py:88-92 | ::test_R55_R6_deeply_nested_winner_delivered_to_every_inbox plus the round-1 cases | met |
| R35 | §R35, data flow 3 | controller.py:89-90, 153-159 | ::test_R14_R33_R35_R36_inbox_bound[drops_oldest_unsubscribed_first, drops_older_of_two_unsubscribed, drops_oldest_subscribed_when_all_subscribed] | met (R1-2 closed) |
| R23 | §R23, data flow 4 | controller.py:82-85, 169-171 | ::test_R23_best_message_tie_uses_earliest_timestamp plus the round-1 cases | met (R1-3 closed) |
| all other R-ids (R5-R14, R17-R21, R25-R36, R52-R54, R56, R57, store R22 inherited) | as round 2 | as round 2 (no change outside controller.py:3-6, 87, 91-92) | as round 2 | met |

Correctness of the H1 fix: the store holds content only after `json.dumps(allow_nan=False)` and `json.loads` succeed (`store.py:151-153`), and `candidates` returns `json.loads` output (`store.py:159-161`). So the winner's content is always strict JSON with `str` keys, and `json.dumps` followed by `json.loads` reproduces it exactly. `dataclasses.replace` on the frozen `Message` reuses only immutable scalars (source, confidence, salience, timestamp). Each inbox receives a fresh `RecordEntry` and its own content object. A fidelity probe over edge-case content (`-0.0`, `5e-324`, `1e308`, `10**40`, a lone surrogate, astral unicode, an empty key, nested empty containers, top-level scalars) showed that each inbox message has the same `repr` as the candidate, the sign of `-0.0` survives, and the two inboxes do not share a container. The probe exited 0.

### Findings
| id | severity | confidence | file:line | R-id | problem | reproduction | suggested fix |
|---|---|---|---|---|---|---|---|
| R3-1 | nit | 95 | docs/features/workspace-controller/spec.md:381-384 | R55 | §R55 has two `- Tests:` bullets. The new one (H1 case) was added and the old one was kept, so the section lists `test_R55_each_inbox_gets_its_own_copy` twice. | `grep -n '^- Tests: .test_R55' spec.md` → lines 381 and 383. | Merge the two bullets at the next spec edit. Do not re-pin for this alone. |

### Carried forward from round 2
| id | severity | status | evidence |
|---|---|---|---|
| H1 | major | fixed | Mutant `deepcopy` (restores `copy.deepcopy(winner)` at controller.py:91-92) fails `test_R55_R6_deeply_nested_winner_delivered_to_every_inbox` with `RecursionError: maximum recursion depth exceeded` (copy.py:177), 1 failed / 108 passed. With the real code, all 109 pass. Mutant `shared` (`content=winner.message.content`) fails `test_R55_each_inbox_gets_its_own_copy`, so the per-inbox copy is still pinned. The test asserts that the store accepted the 700-level content before `tick()` (:221), as the H1 depth gate requires. |
| R1-2 | minor | fixed | Mutant `drop_newest` (iterate controller.py:155 in reverse) fails `test_R14_R33_R35_R36_inbox_bound[drops_older_of_two_unsubscribed]`. In round 2 this mutant passed. |
| R1-3 | minor | fixed | Mutant `best_ts_rev` (controller.py:169 key `-e.message.timestamp`) fails `test_R23_best_message_tie_uses_earliest_timestamp`. In round 2 this mutant passed. |
| R1-4 | nit | open | `# noqa: BLE001` remains at controller.py:108,125. It is inert because ruff selects no BLE rules, and it loosens no check that runs. |

### What I did not check (and why)
- Python 3.11: no 3.11 interpreter is installed (`which python3.11 python3.12 python3.13` found nothing). The H1 case ran only on 3.14.5. On 3.11, C-level JSON recursion shares the Python frame limit. The store's acceptance at 700 levels plus the pytest stack is therefore unverified until CI (`.github/workflows/sdlc-check.yml`) runs. The test asserts store acceptance first (:221), so a 3.11 failure would point at the setup, not the controller. The operator recorded this gap at the H1 depth gate.
- Coverage percentage: `coverage_cmd` is empty and `min_coverage_percent` is 0. Targeted mutants were used instead.
- No scratch `git worktree`. Mutants ran on copies of `src/` in the scratchpad against the real `tests/`. The real `src/` and `tests/` were not modified.
- `security_cmd` (pip_audit) audits dependencies only, and the diff adds none. The change adds no boundary: no endpoint, command, I/O or deserialization of untrusted input beyond JSON the store already validated.
- `qa-report.md` and `pr-body.md` predate this round. QA must rerun (H1 gate step 3). They were not judged here.
- The test-to-source ratio is still above 2:1. The operator accepted this at the T3, T5, T7 and T9 gates and assigned T11 at the H1 gate, so it is not re-filed.

## Evidence
- `git hash-object` on `last_reviewed_files`: controller.py cd36cbe0…, tests/test_workspace_controller.py 838d05dc…, and the other two unchanged. `git cat-file -p <round-2 blob> | diff - <file>` for both changed files (output summarized above).
- Read: `src/positronic_mind/workspace/controller.py:1-174` (full); `store.py` grep for Message/RecordEntry/candidates/JSON (`:24-36, 110-111, 151-161`); `spec.md:115-135, 379-391`; `decisions.md:448-483` (H1 gates); `tasks.md:103-115`; `state.json`; `pipeline.json`; review-log rounds 1-2.
- Mutants (scratchpad `r3/<name>`), each run as `PYTHONPATH=<copy> python -m pytest -q -p no:cacheprovider tests`: `deepcopy` 1 failed (H1 test, RecursionError); `shared` 1 failed (R55 copy test); `drop_newest` 1 failed (`drops_older_of_two_unsubscribed`); `best_ts_rev` 1 failed (R23 best-message tie test).
- Fidelity probe `r3/rt.py`: exit 0.
- `bash docs/pipeline/enforcement/tree-hash.sh` → 454843f1c9f556cc067629bdd3bd9684a62cd86b, exit 0. `git stash create` → 90115918…, exit 0.
- Looked for and not found: deleted or weakened tests (no line removed from the test file since round 2); CI, pyproject or lint config edits (`git diff main --stat -- .github pyproject.toml` empty); QA scratch test files; any `copy` import left in controller.py.

## Review round 4 (2026-12-23, HEAD f932b30, working tree hash 3df3c074fdffce66948496b019b7e8eccc6c0a68)
VERDICT: APPROVE
Tree: 1c4bdc69928ed4ae880f7b408a4e96ff9b9c66c2
Stopping criterion for next round: none needed. Only a new blocker or major would justify another round. This was the last authorized round (max_review_rounds 4). The minor and nit below do not justify one.

### Checks run
| command | exit code |
|---|---|
| `python -m pytest -q` (Python 3.14.5) | 0 (111 passed) |
| `python -m ruff check src tests` | 0 |
| `python -m mypy` | 0 (no issues in 10 source files) |
| `python -m pip_audit` | 0 (no known vulnerabilities; local `positronic-mind` 0.0.1 skipped as not on PyPI) |
| `coverage_cmd` | not set (`""` in pipeline.json) |
| H2 mutants and sharing-audit probe (scratchpad, `PYTHONPATH` override, imported path confirmed) | see Evidence |

Inputs: `state.json.spec_sha` 9bf526d6… equals `git hash-object docs/features/workspace-controller/spec.md`. The diff is not empty. There is no data-model.md, so step 12 does not apply.

Re-read scope: from `last_reviewed_files`, two files changed hash. `controller.py` (cd36cbe0… → 816dfbdb…) was re-read in full (1-178). The change adds `_with_content` (:38-40), which delivery now calls (:96, still one `json.dumps` per tick at :92), and `state()` gives each snapshot entry its own JSON round trip (:124). `tests/test_workspace_controller.py` (838d05dc… → bdd229c6…) adds only `test_R55_H2_snapshot_content_is_not_shared_with_inbox` (:204-232). No existing line was removed or changed. `__init__.py` and `tests/test_workspace_store.py` are byte-identical to round 3. The only other diff from HEAD is in docs/features (spec.md:103-104 re-pinned per the H2 gate; tasks T13/T14; decisions; state).

### Requirement coverage
Unchanged from round 3 except for this row:
| R-id | spec | implementation | test | status |
|---|---|---|---|---|
| R55 (with the spec.md:103-104 snapshot contract) | §R55, data flow 3, spec.md:103-104 | controller.py:38-40, 92, 96, 124 | ::test_R55_each_inbox_gets_its_own_copy; ::test_R55_R6_deeply_nested_winner_delivered_to_every_inbox; ::test_R55_H2_snapshot_content_is_not_shared_with_inbox[snapshot_to_inbox, inbox_to_snapshot] | met |
| all other R-ids | as round 3 | as round 3 (only the delivery lines moved into `_with_content`, with the same behavior) | as round 3 | met |

Correctness of the H2 fix: `state()` builds a new `RecordEntry` and `Message` per inbox entry. Its content comes from `json.loads(json.dumps(content))`. Inbox content is always strict JSON with `str` keys, because it comes from `candidates` (`store.py:110-111, 159-161`) after the store's `allow_nan=False` dump and its key check (`store.py:150-153`). So the round trip reproduces the content exactly, and the copy shares no container. `replace` reuses only immutable scalars. A 700-level nested inbox entry still snapshots without `RecursionError` on 3.14.5 (probe item 10).

Sharing audit requested by the operator. A probe with nested content (`{"a": {"b": [1, {"c": "orig"}]}}`) checked every path. None share mutable content:
1. Snapshot vs. snapshot: two `state()` calls, with a nested change in one, leave the other unchanged, and so does a later `state()`. Each call does its own round trip (:124).
2. Module input vs. another module's input in the same tick (nested change): isolated. Each inbox gets its own `json.loads` (:96).
3. Module input vs. store: `record` and `candidates` are unchanged. The store holds only `content_json` strings (`store.py:40-46, 93-95`).
4. Module write payload changed after `store.write`: `record` and later inbox deliveries are unchanged. The store serializes at `_accept` (`store.py:91`).
5. Values returned by `Store.record` and `Store.candidates`, when changed: later `record`, `candidates` and inboxes are unchanged. `_decode` runs `json.loads` on every access (`store.py:106-111, 159-161`).
6. Error and quarantine records: the controller builds a fresh dict per call (controller.py:136, 148), and the store serializes it. Changing the returned record does not change the next read.
7. `Store.modules` and `Store.schemas`: `MappingProxyType` over frozen `ModuleRegistration`, `frozenset` values (`store.py:49-52, 97-103`). Nothing in them can be changed.
8. Entries passed to a module (:104): the controller clears the inbox right after (:105) and keeps no other reference, so nothing the controller holds aliases them. (Snapshots are separate copies; see 1 and the H2 test.)
Not a finding: a generator module that changes a payload it already yielded, before the generator finishes, has the changed value recorded (probe item 9). The spec requires this. The controller reads the whole return before it applies any write (spec.md:142-143). The payload object belongs to the module until the store serializes it, and nothing else holds it.

### Findings
| id | severity | confidence | file:line | R-id | problem | reproduction | suggested fix |
|---|---|---|---|---|---|---|---|
| R4-1 | minor | 85 | tests/test_workspace_controller.py:204-232 | R55 | The H2 test uses flat content `{"k": "v"}`, so it does not catch a shallow snapshot copy. A `state()` that copies only the top-level dict passes all 111 tests, but nested content would still be shared with the live inbox. The shipped code does a full JSON round trip, and the probe confirms it isolates nested content (audit item 1), so this is a gap in the tests, not a defect. | Mutant `shallow` (controller.py:124 → `RecordEntry(e.path, replace(e.message, content=dict(c) if dict else c))`): `PYTHONPATH=<copy> python -m pytest -q tests` → 111 passed. | Optional: use nested content (for example `{"k": {"n": ["v"]}}`) in the H2 test and change a nested value. Needs a test-writer task. |

### Carried forward from round 3
| id | severity | status | evidence |
|---|---|---|---|
| H2 | major | fixed | Mutant `revert` (controller.py:124-125 restored to `ModuleState(tuple(slot.inbox), ...)`) fails both `test_R55_H2_snapshot_content_is_not_shared_with_inbox[snapshot_to_inbox]` and `[inbox_to_snapshot]`, 2 failed / 109 passed. With the real code, all 111 pass. The test covers both directions the operator named: cap 1 with a waiting module, then a snapshot change (the module receives `{"k": "v"}`), and a module change after a snapshot (the earlier snapshot keeps `{"k": "v"}`). spec.md:103-104 now states the contract. Nested depth is not pinned by the test (R4-1). |
| R1-4 | nit | open | `# noqa: BLE001` is still at controller.py:112,130. It is inert because ruff selects no BLE rules, and it loosens no check that runs. |
| R3-1 | nit | not re-checked as open | The operator applied it to spec.md before round 4 (state.json history, 2026-12-23T07:00:00Z). It is not carried. |

### What I did not check (and why)
- Python 3.11: no 3.11 interpreter is installed locally. The new `state()` round trip and the deep-content probe ran only on 3.14.5. CI on the new commit covers 3.11 (H2 gate, step 6).
- Coverage percentage: `coverage_cmd` is empty and `min_coverage_percent` is 0. Targeted mutants were used instead.
- No scratch `git worktree`. Mutants ran on copies of `src/` in the scratchpad against the real `tests/`. The real `src/` and `tests/` were not modified.
- `security_cmd` (pip_audit) audits dependencies only, and the diff adds none. The change adds no boundary (no endpoint, command, I/O, or untrusted input).
- `qa-report.md` and `pr-body.md` predate this round. QA must rerun (H2 gate, step 6). They were not judged.
- Test-line budget: T13's 31 test lines were accepted at the gate 2026-12-24T03:59:46Z, so the 2:1 ratio is not re-filed.

## Evidence
- `git hash-object` on `last_reviewed_files`: controller.py 816dfbdb… (was cd36cbe0…), tests/test_workspace_controller.py bdd229c6… (was 838d05dc…), `__init__.py` c0b344f1… and tests/test_workspace_store.py a230d185… unchanged. `git diff HEAD -- src tests docs/features/workspace-controller/{spec,tasks,decisions,state}*`.
- Read: `src/positronic_mind/workspace/controller.py:1-178` (full); `src/positronic_mind/workspace/store.py:1-162` (full); `__init__.py`; `spec.md:14, 57, 100-104, 142-143, 374-384`; `prd.md:73`; `decisions.md` H2 gates; `tasks.md` T13/T14; `state.json`; `pipeline.json`; review-log round 3 and the finding ids from rounds 1-2.
- Mutants (scratchpad `r4/<name>`), run as `PYTHONPATH=<copy> python -m pytest -q -p no:cacheprovider tests`: `revert` 2 failed (both H2 params); `shallow` 111 passed (R4-1).
- Sharing probe `r4/audit.py`, run with `python -I`: exit 0. It printed True for snap_vs_snap_nested, module_vs_module_nested, module_vs_record, payload_after_write_vs_record, payload_after_write_vs_inbox, record_return_isolated, record_vs_inbox, error_quarantine_isolated and deep_state_ok. For generator_payload_value_recorded it printed `{'v': 'mutated-before-end'}`, which is spec-mandated (see audit note).
- `bash docs/pipeline/enforcement/tree-hash.sh` → 1c4bdc69928ed4ae880f7b408a4e96ff9b9c66c2, exit 0. `git stash create` → 3df3c074…, exit 0.
- Looked for and not found: deleted or weakened tests (the test file diff only adds lines); CI, pyproject or lint config edits (`git diff main --stat -- .github pyproject.toml` empty); QA scratch test files; `copy.deepcopy` in controller.py; behavior changes outside `state()` and the `_with_content` extraction.

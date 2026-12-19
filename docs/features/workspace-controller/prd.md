# PRD: workspace-controller

Status: draft
Owner: Yaima Valdivia
Decisions: see `decisions.md`
Roadmap: `docs/roadmaps/workspace.md` — feature 2 of 2. **Depends on `workspace-store`.**

## Summary

`workspace-store` gives the Phase 0 workspace a validated, path-partitioned store and a record,
but nothing drives it: no tick, no competition, no module ever executes. This feature builds the
**tick half** named in `docs/proposal.md:215` and `:93` — a raw-salience competition that
broadcasts one winning message per tick to every registered module, a controller that executes
at most `max_modules_per_tick` modules ranked by aged salience, failure capture, and three
guards (salience aging against starvation, quarantine after consecutive failures, a bounded
inbox) that each carry a disabling value.

This feature carries `docs/proposal.md:239`'s prescribed module test — "the highest-salience
message wins each cycle and reaches every module" — which is why Phase 0's module test is not
green until this ships.

Now, because `workspace-store` lands first and every acceptance condition is provable with fake
modules: no model, no hardware, no dependency.

## Users and current behavior

- Affected users/roles: the **author of a future faculty module** (LLM core, working memory,
  execution — `docs/proposal.md:215`), who implements the module interface this feature executes
  through, and the **Phase 6 ablation operator** who must sweep the cap and disable every guard
  without editing source (decisions 7, 8, 9, 11). There is no end user: approval cards and every
  user-facing surface are out of scope.
- What they do today: nothing. `src/positronic_mind/workspace/__init__.py:1` is the whole
  package — `"""workspace package. See docs/proposal.md."""` — and `grep -rn -iE
  'salience|controller|tick|quarantine|inbox|partition' src tests` matches only
  `src/positronic_mind.egg-info/PKG-INFO:27` (packaged README prose), no source symbol. There is
  **no current behavior to preserve**.
- Terminology is fixed by the table in `decisions.md`, copied whole from
  `docs/features/workspace-store/decisions.md:6-22`. Neither feature may redefine a word.

## Functional requirements

| R-id | must/should | requirement | acceptance (Given / When / Then) | source |
|---|---|---|---|---|
| R5 | must | The message with the highest **raw** salience among the tick's candidates wins the tick. | Given pending candidates with raw salience 0.9, 0.4, 0.2; When a tick runs; Then the 0.9 message is the winner. | ticket: "The highest-salience message wins each cycle and reaches every module" |
| R6 | must | The winning message is delivered into the inbox of **every** registered module, quarantined modules included. | Given three registered modules of which one is quarantined; When a tick produces a winner; Then all three inboxes contain that message. | decision 2026-11-03: "A tick delivers the winning message to every module's inbox" and "Still receives delivery" |
| R7 | must | At most `max_modules_per_tick` modules execute in a tick. | Given eight registered modules with unread input and `max_modules_per_tick = 3`; When a tick runs; Then exactly three modules execute. | ticket: "a controller that selects at most three modules per tick" |
| R8 | must | The controller ranks modules by the highest **aged** salience among unread messages on their subscribed paths and executes the top `max_modules_per_tick`. | Given modules A, B, C whose best unread aged salience is 0.5, 0.8, 0.3 and a cap of 2; When a tick runs; Then B and A execute and C does not. | decision 2026-11-03: "The controller ranks modules by the highest *aged* salience among unread messages on their subscribed paths and executes the top N" |
| R9 | must | Aged salience is `raw_salience + age_weight × ticks_unread` and is used only for controller selection, never for the competition. | Given a 0.1-raw-salience message aged to an aged salience of 1.5 and a 1.0-raw-salience fresh candidate; When a tick runs; Then the 1.0 message wins the competition while the aged message drives its module's selection rank. | decision 2026-11-03: "Two rankings, two keys, one currency" |
| R10 | must | `max_modules_per_tick` is a constructor parameter defaulting to `3` and validated `>= 1`; there is no env var and no config file. | Given construction with `max_modules_per_tick = 0`; When the controller is constructed; Then construction is rejected, and when the parameter is omitted the effective cap is 3. | decision 2026-11-03: "Yes — make it configurable" |
| R11 | must | `age_weight` is a constructor parameter defaulting to `0.1` and validated `>= 0.0`. | Given construction with `age_weight = -0.1`; When the controller is constructed; Then construction is rejected, and when the parameter is omitted the effective weight is 0.1. | decision 2026-11-03: "`age_weight: float = 0.1`, validated `>= 0.0`" |
| R12 | must | `age_weight = 0.0` reduces selection exactly to unaged raw-salience ranking, restoring the pre-guard behavior with no code change. | Given `age_weight = 0.0` and a module whose unread message has waited 40 ticks; When ticks run; Then its selection rank is its raw salience alone and the tick sequence matches the unaged ranking. | decision 2026-11-03: "`age_weight = 0.0` reduces exactly to decision 4's unaged behavior" |
| R13 | must | A module with unread input executes within `ceil((max_raw_salience − its_raw_salience) / age_weight)` ticks. | Given a module whose only unread message has raw salience 0.1, competitors at raw salience 1.0, and defaults; When ticks run; Then that module executes no later than tick 9. | decision 2026-11-03: "a module with unread input executes within `ceil((max_raw_salience − its_raw_salience) / age_weight)` ticks" |
| R14 | must | Executing a module drains its inbox so its `ticks_unread` resets, while a module that does not execute keeps accumulating age. | Given module A executes on tick 5 and module B does not; When tick 6 is computed; Then A's age contribution is reset to zero and B's has grown by one tick. | decision 2026-11-03: "An executing module drains its inbox so its age resets, while a waiting module's age only grows" |
| R17 | must | A module that raises during execution is caught at the controller boundary, the failure is recorded on the reserved path `workspace/error`, and the tick completes normally. | Given three selected modules where the second raises; When the tick runs; Then a failure message appears on `workspace/error`, the third module still executes, and the tick returns without propagating the exception. | decision 2026-11-03: "the failure is recorded on a reserved `workspace/error` path and the tick completes" |
| R18 | must | After `quarantine_after` **consecutive** failures a module is no longer selected for execution, and a success before the threshold resets the counter to zero. | Given `quarantine_after = 3` and a module that raises twice, succeeds once, then raises twice; When ticks run; Then the module is still selectable, and when it raises a third consecutive time it stops being selected. | decision 2026-11-03: "after `quarantine_after: int = 3` *consecutive* failures a module is no longer selected" |
| R19 | must | The quarantine event is recorded on the reserved path `workspace/quarantine`. | Given a module crossing the consecutive-failure threshold; When the quarantining tick completes; Then a quarantine message for that module appears in the record on `workspace/quarantine`. | decision 2026-11-03: "the quarantine event is recorded on a reserved `workspace/quarantine` path" |
| R20 | must | `quarantine_after` is a constructor parameter defaulting to `3`; `quarantine_after = 0` disables quarantine entirely. | Given `quarantine_after = 0` and a module that raises on every execution; When many ticks run; Then the module remains selectable indefinitely and no `workspace/quarantine` message is recorded. | decision 2026-11-03: "`quarantine_after = 0` disables quarantine" |
| R21 | must | A quarantined module re-enters selection only when the caller re-registers it; there is no automatic re-entry, cooldown, or backoff. | Given a quarantined module; When arbitrarily many ticks pass without caller action; Then it is never selected, and when the caller re-registers it; Then it is selectable again with its consecutive-failure count cleared. | decision 2026-11-03: "No auto re-entry, no cooldown, no backoff ... A quarantined module returns only by the caller re-registering it" |
| R23 | must | Ties are broken by earliest `timestamp`, then by insertion order, in both the competition and controller selection. | Given two candidates with equal keys and equal timestamps; When a tick runs; Then the earlier-inserted candidate wins, and repeating the identical write sequence produces the identical winner. | decision 2026-11-03 (open question 1 default) and constraint "A given sequence of writes always produces the same tick sequence" |
| R25 | should | A message wins at most once: after winning it is delivered and removed from the candidate set, while the record keeps it. | Given a message that won tick 1 and no new writes; When tick 2 runs; Then that message is not a candidate again and the record still contains it. | decision 2026-11-03 (open question 4 default) |
| R26 | must | A tick with no pending candidates is a no-op that returns normally — no winner, no execution, nothing recorded — but still increments `ticks_unread` for modules with unread input. | Given no pending writes and a module holding an unread message; When a tick runs; Then nothing is recorded and no module executes, and the module's `ticks_unread` has increased by one. | decision 2026-11-03 (open question 5 default, including the sub-question default "yes") |
| R35 | must | Every module's inbox is bounded: once it holds `max_inbox` undelivered-and-unconsumed messages, the oldest is dropped to make room. The bound applies to all modules, not only quarantined ones. No drop event is recorded, because the store's record already retains every message. | Given `max_inbox = 2` and a module that never executes; When three winners are delivered to it; Then its inbox holds the two most recent, the first has been dropped, and all three remain in the record. | decision 2026-11-03 (prd gate): "Bound every inbox" |
| R36 | must | `max_inbox` is a constructor parameter, `int = 64`, validated `>= 0`, where `0` means unbounded. Constructor only — no env var, no config file. | Given `max_inbox = -1`; When the controller is constructed; Then construction fails. Given `max_inbox = 0` and a module that never executes; When 200 winners are delivered; Then its inbox holds all 200. | decision 2026-11-03 (prd gate): "max_inbox: int = 64, 0 = unbounded" |

### Inherited obligations from `workspace-store`

Not restated as R-ids, since no requirement may appear in both PRDs. This feature must honour
them and is tested against the first one:

- **Store R22, delivery clause** — reserved-path messages (`workspace/error`,
  `workspace/quarantine`) are **never delivered to any inbox**. The store enforces that they are
  never competition candidates; delivery lives here, so this half is enforced and tested here.
- **Store R37, R38, R39, R43** — a module may only write to paths it declared, and a module
  writing a reserved path is rejected outright (store R38). This controller is the **engine**:
  it writes `workspace/error` (R17) and `workspace/quarantine` (R19) through the store's
  engine-only entry point (store R39), which applies the schema check but not the declaration
  check. Rejections raise one shared exception type (store R43). This replaces a prose note that
  told the architect to invent the write path; the store's handoff gate on 2026-11-08 made it
  R38/R39/R43 there.
- **Store R40** — the store sets `timestamp` from a clock injected at construction; no caller
  supplies it. R23's tie-break key is therefore store-generated, not module input, and R30's
  replay determinism holds when the same clock is injected.
- **Store R41** — candidates are a derived read-only view and the store tracks no won-ness.
  **R25's "removed from the candidate set" is this feature's bookkeeping**, not a store
  operation: the controller keeps the set of messages that have already won and filters the
  store's view.
- **Store R46, R47, R48** — a path has no schema until this controller, as the store's holder,
  registers one; a registration declares both the payload schema and the path's legal action set;
  and a path's schema is set once, so a re-registration is rejected. **R5's acceptance
  presupposes module writes that store R3 rejects until R46 has been called**, so registering the
  schemas for the paths the roster writes is this feature's setup obligation. In Phase 0 the only
  legal action is `post`.
- **Store R44, R49** — the store sets `source` from the writer's identity, and the engine's
  `source` is a reserved identifier no module may register under. This controller writes the
  reserved paths as the engine, so its R17 and R19 messages carry that identifier, not the
  subject module's name.
- **Store R4** — the message field set is frozen at five fields. `ticks_unread` is controller
  state and must not become a message field.
- **Store R24** — `salience` is bounded to `[0.0, 1.0]`. R13's bound is only meaningful because
  of this; it was promoted to `must` in the store's PRD for exactly that reason.
- **Store R2, R15, R16** — the controller writes through the store's validated path and into its
  record; it adds no persistence and bypasses no validation.

## Non-functional requirements

| R-id | must/should | requirement | acceptance | source |
|---|---|---|---|---|
| R27 | must | `python -m mypy` passes under strict mode; every public symbol carries annotations. | `python -m mypy` exits 0 after the feature lands (config `pyproject.toml:25-29`, `strict = true` at `:27`). | decision 2026-11-03 constraint: "mypy strict must pass (`pyproject.toml:27`); every public symbol carries annotations" |
| R28 | must | `python -m ruff check src tests` passes at line-length 100, target `py311`. | `python -m ruff check src tests` exits 0 (`pyproject.toml:21-23`). | decision 2026-11-03 (prd gate): confirmed as a requirement at the gate; repo convention at `pyproject.toml:21-23` |
| R29 | must | The feature adds no runtime dependency; implementation uses the standard library only. | `pyproject.toml:13` still reads `dependencies = []` and no third-party import appears in the feature's source. | decision 2026-11-03 constraint: "`dependencies = []` holds. Validation is stdlib only — no pydantic, no attrs" |
| R30 | must | The controller contains no randomness: an identical write sequence always produces an identical tick sequence, including identical aging and quarantine outcomes. | Replaying the same write sequence twice in one process yields byte-identical records; no `random`, `uuid4`, `time`-derived, or set/dict-iteration-order-dependent ordering decides a winner or a selection. | decision 2026-11-03 constraint: "Determinism: no randomness in store or controller" |
| R31 | must | Ticks are sequential and single-threaded: no async, no locking, no parallel module execution. | A tick runs to completion on the calling thread; the feature introduces no thread, task, loop, or lock. | decision 2026-11-03 out of scope: "Concurrency: ticks are sequential and single-threaded. No async, no locking, no parallel module execution" |
| R32 | must | The feature creates no instance data: no file, directory, or database is written anywhere. | After a full test run, `git status --short` shows no untracked instance data and no file was created outside the repo's tracked source and tests. | decision 2026-11-03 constraint: "Instance data stays out of the repo (`AGENTS.md`)" |
| R33 | must | The pre-guard behavior stays reachable without a code change, so the Phase 6 ablation against a single ReAct-style loop remains possible: `age_weight = 0.0`, `quarantine_after = 0`, and `max_inbox = 0` each disable their guard. | Constructing with `age_weight = 0.0, quarantine_after = 0, max_inbox = 0` reproduces decision 4's unaged, unquarantined, unbounded behavior; `max_modules_per_tick` is a cap rather than a guard and stays validated `>= 1`. | ticket: "a single ReAct-style loop on the same task suite" |
| R34 | must | All six acceptance conditions in `decisions.md` are provable with fake modules alone: no model, no hardware, no dependency, nothing running. | `python -m pytest -q` exits 0 from the repo root with only the `dev` extra installed. | decision 2026-11-03: "All seven are provable with fake modules: no model, no hardware, no dependencies." |

## Data and permissions

- Data created/changed/deleted: **none persisted.** The controller writes only into the store's
  in-memory record (store R15, R16). No file format, no output-path config key, no
  disk-failure behavior, no table, no migration. `pyproject.toml:13` stays `dependencies = []`
  and nothing under `.gitignore:5-11` (`memory/episodes/`, `memory/graph/`, `trace/`, `*.db`,
  `*.sqlite`) is touched; the durable decision-event trace is Phase 1.
- Who may do what: the in-process caller constructs the controller and sets the four parameters
  (R10, R11, R20, R36) and drives ticks; registered modules are executed through the module
  interface and may post only through the store's validated path; the reserved paths are written
  by the controller and are record-only. There is no authentication, authorization, user, or
  network surface in this feature.

## Rollout and migration

- Flag / phased / big-bang: **none of these apply.** This is a new in-repo Python library with no
  deployment, no service, and no entry point (`docs/pipeline/CODEBASE.md:64-68`: no
  `[project.scripts]`, no `__main__.py`), so there is no feature flag and no phased rollout to
  design. It ships when the branch merges, after `workspace-store`.
- Backward compatibility: `workspace-store` ships first and nothing else imports the workspace
  package, so nothing can break. No data exists, so there is nothing to migrate. The forward
  obligations are the frozen message field set (store R4) and R33's parameter-reachable
  pre-guard behavior, so the Phase 6 ablation is not blocked.

## Out of scope

- **The store**: message type, schema registry, write validation, write-path declarations, the
  record. That is **every functional R-id in `docs/features/workspace-store/prd.md`'s Functional
  requirements table**, which this feature depends on. A pointer rather than a range: this
  sentence has been corrected three times as that table grew.
- The OLMo-3-7B GGUF substrate and llama.cpp integration.
- LLM core, working memory, and execution modules — the interface is defined and exercised with
  fakes; no real module is implemented.
- The 50-task owner-written baseline suite and token-cost-per-task recording.
- The veto check, conscience LLM, and AgentTrust ID rules (Phase 1).
- Durable trace / decision-event schema and any file or database persistence (Phase 1).
- Approval cards and any user-facing surface.
- Auto re-entry from quarantine, cooldowns, and retry/backoff policy (decision 9).

## Open questions (with default)

| question | default | answered? |
|---|---|---|
| 1. Tie-break on equal keys | earliest `timestamp` wins; if timestamps also tie, insertion order wins; applies to both the competition and controller selection | no — default stands, stated as R23 |
| 4. Does a message that has won stay in contention? | no — a message wins at most once; after winning it is delivered and removed from the candidate set, and the record keeps it | no — default stands, stated as R25 |
| 5. A tick with no pending writes | no winner, no module executes, nothing recorded, the tick is a no-op returning normally; sub-question "does a no-op tick still increment `ticks_unread`?" default **yes** | no — default stands, stated as R26, promoted to `must` at the prd gate because R13 depends on it |
| 6. Determinism | no randomness anywhere, so a given write sequence always produces the same tick sequence | no — default stands, stated as R30 |

Questions 2 and 3 concern write validation and belong to `workspace-store`. Questions 7 and 8
were answered individually at the prd gate 2026-11-03: question 7 became R35 and R36 here;
question 8 became R37 in the store. The verbatim answers are in
`docs/features/workspace-store/decisions.md` under `## Gate: prd`.

## Evidence

- `docs/features/workspace-controller/ticket.md:1-80` — scope authority; proposal text quoted
  verbatim.
- `docs/features/workspace-controller/decisions.md` — terminology copied from the store's grill
  record, decisions 3, 4, 6, 7, 8, 9, 11, inherited constraints, and the six acceptance
  conditions.
- `docs/features/workspace-store/decisions.md` — the original grill interview and the
  `## Gate: prd` verbatim answers.
- `docs/features/workspace-store/prd.md` — the store half, read to confirm no R-id appears in
  both and that every inherited obligation above is actually stated there. **Correction:** when
  this PRD was first written that claim was false — R37's module/non-module distinction existed
  only as prose in both documents, which the requirements-analyst caught on 2026-11-06. The
  store's handoff gate on 2026-11-08 made it stated requirements (store R38, R39, R43), so the
  claim now holds. It did not hold when originally made.
- `docs/roadmaps/workspace.md` — the approved split and R-id allocation.
- `docs/proposal.md:91-95, 215, 234, 239` — architecture, the two mitigations, the Phase 0
  build-plan row, the one-test-per-module rule, the prescribed salience-competition test.
- `pyproject.toml:1-32` — `dependencies = []` at `:13`, ruff at `:21-23`, mypy strict at
  `:25-29`.
- `src/positronic_mind/workspace/__init__.py:1` — the entire existing package: one docstring.
- `docs/pipeline/CODEBASE.md:64-68` — no entry point, no `[project.scripts]`, no `__main__.py`.

Commands: `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition' src tests` → exit
0, no source symbol, nothing reusable. Allocation check across both PRDs → 29 functional R-ids,
disjoint, none dropped, none invented.

Looked for and not found: any existing tick, controller, inbox, or quarantine symbol under
`src/` (not found); any `conftest.py` or fixture (not found); any latency, throughput, or memory
budget in the ticket or decisions (not found — so no performance target is stated).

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
- What they do today: `workspace-store` has shipped (PR 1, `4d61ee3`) and nothing drives it.
  `src/positronic_mind/workspace/store.py` holds the `Store`: `register_schema(path, actions)`
  (`:62-67`), `register_module(name, writes, subscribes)` (`:69-72`), `write(module, path, action,
  payload)` (`:74-82`), the engine-only `engine_write(path, action, payload)` for the reserved
  paths `workspace/error` and `workspace/quarantine` (`:84-87`), timestamps from a clock injected
  at construction (`:56-57`), and read-only views `record` and `candidates` (`:105-111`), where
  `candidates` is every non-reserved record and tracks no won-ness. Rejections raise
  `RejectionError` (`:20`). `workspace/__init__.py:3-29` re-exports the store's public names.
  There is no tick, competition, inbox, selection, aging, or quarantine code (`grep -rn -iE
  'controller|tick|quarantine|inbox|age_weight' src --include='*.py'` finds only store symbols),
  so the store's behavior is the only behavior to preserve.
- Terminology is fixed by the table in `decisions.md`, copied whole from
  `docs/features/workspace-store/decisions.md:6-22`. Neither feature may redefine a word.

## Functional requirements

| R-id | must/should | requirement | acceptance (Given / When / Then) | source |
|---|---|---|---|---|
| R5 | must | The message with the highest **raw** salience among the tick's candidates wins the tick. | Given pending candidates with raw salience 0.9, 0.4, 0.2; When a tick runs; Then the 0.9 message is the winner. | ticket: "The highest-salience message wins each cycle and reaches every module" |
| R6 | must | The winning message is delivered into the inbox of **every** registered module, quarantined modules included. | Given three registered modules of which one is quarantined; When a tick produces a winner; Then all three inboxes contain that message. | decision 2026-11-03: "A tick delivers the winning message to every module's inbox" and "Still receives delivery" |
| R7 | must | At most `max_modules_per_tick` modules execute in a tick. | Given eight registered modules with unread input and `max_modules_per_tick = 3`; When a tick runs; Then exactly three modules execute. | ticket: "a controller that selects at most three modules per tick" |
| R8 | must | The controller ranks the non-quarantined modules that hold unread input by their **aged** salience (R9) and executes the top `max_modules_per_tick`. Unread input means inbox messages on the module's subscribed paths only; an inbox message on an unsubscribed path is not unread input for R7, R8, or R13. | Given modules A, B, C whose aged salience is 0.5, 0.8, 0.3 and a cap of 2; When a tick runs; Then B and A execute and C does not. Given a module whose inbox holds only messages on unsubscribed paths; When a tick runs; Then it is not selected. | decision 2026-11-03: "The controller ranks modules by the highest *aged* salience among unread messages on their subscribed paths and executes the top N"; decision 2026-12-20T21:53:47Z (handoff gate Q5): "only messages on subscribed paths count as unread input for R7, R8 and R13" |
| R9 | must | A module's aged salience is the highest raw salience among its unread subscribed messages plus `age_weight × ticks_unread`, where `ticks_unread` is per module (R14). Aged salience is used only for controller selection, never for the competition. Keys are compared exactly, with no tolerance; plain float arithmetic is deterministic, which is what R30 needs. | Given a module whose unread subscribed messages have raw salience 0.25 and 0.5 and whose `ticks_unread` is 4, `age_weight = 0.25`, and a 1.0-raw-salience fresh candidate; When a tick runs; Then the 1.0 message wins the competition, and the module's selection key is 0.5 + 0.25 × 4 = 1.5 exactly. Acceptance tests use exactly representable values or `pytest.approx`. | decision 2026-11-03: "Two rankings, two keys, one currency"; decision 2026-12-20T21:53:47Z (handoff gate Q4): "Aged salience = highest raw salience among its unread subscribed messages + age_weight × ticks_unread"; decision 2026-12-20T22:22:26Z (handoff gate round 2, floats note): "no tolerance in the controller. Keys are compared exactly" |
| R10 | must | `max_modules_per_tick` is a constructor parameter defaulting to `3` and validated `>= 1`; there is no env var and no config file. | Given construction with `max_modules_per_tick = 0`; When the controller is constructed; Then construction is rejected, and when the parameter is omitted the effective cap is 3. | decision 2026-11-03: "Yes — make it configurable" |
| R11 | must | `age_weight` is a constructor parameter defaulting to `0.1` and validated `>= 0.0`. | Given construction with `age_weight = -0.1`; When the controller is constructed; Then construction is rejected, and when the parameter is omitted the effective weight is 0.1. | decision 2026-11-03: "`age_weight: float = 0.1`, validated `>= 0.0`" |
| R12 | must | `age_weight = 0.0` reduces selection exactly to unaged raw-salience ranking, restoring the pre-guard behavior with no code change. | Given `age_weight = 0.0` and a module whose unread message has waited 40 ticks; When ticks run; Then its selection rank is its raw salience alone and the tick sequence matches the unaged ranking. | decision 2026-11-03: "`age_weight = 0.0` reduces exactly to decision 4's unaged behavior" |
| R13 | must | With `age_weight > 0`, a non-quarantined module executes within `ceil(1 / age_weight) + ceil((n − 1) / max_modules_per_tick)` ticks, where `n` is the number of registered modules (plus one if the spec's tick-counting convention requires it), counted from the later of: the tick its `ticks_unread` last left 0, and the tick it last became non-quarantined. The guarantee holds only while the module keeps unread subscribed input; if that input is dropped (R35) and `ticks_unread` returns to 0 (R14), the count starts again when input next arrives. With `age_weight = 0.0` there is no starvation bound; R12 governs. | A simulation test checks the bound over fake-module scenarios, including: `max_modules_per_tick = 1`, two competitors that each receive a fresh 1.0-salience message every tick, and a module holding one 0.1 message; the default cap with four or more such competitors; a module that receives a higher subscribed message while it waits; `max_inbox = 1` with winners alternating between subscribed and unsubscribed paths; a module that re-registers with subscriptions matching nothing in its inbox and later receives input; and a module that gains input while quarantined and is then re-registered. In every scenario, whenever the module holds unread subscribed input continuously for the bound, counted from the origin above, it executes within it. | decision 2026-12-21T17:47:03Z (handoff gate round 4 B1): "with age_weight > 0, a non-quarantined module executes within ceil(1 / age_weight) + ceil((n − 1) / max_modules_per_tick) ticks (plus one if the spec's tick-counting convention requires it), counted from the later of: the tick its ticks_unread last left 0, and the tick it last became non-quarantined. The guarantee holds only while the module keeps unread subscribed input" and "The R13 simulation test required by its acceptance must include the max_inbox = 1, re-registration, and quarantine-then-re-registration scenarios from round 4." |
| R14 | must | `ticks_unread` is per module. Executing a module drains its whole inbox, subscribed or not, and resets its `ticks_unread` to 0. A non-executing module that holds any unread subscribed message at the end of a tick gains one tick, on every tick, including a tick with no candidate (R26). A module that holds no unread subscribed message has `ticks_unread` 0; this holds at all times, not only at the end of a tick. | Given module A executes on tick 5 and module B, holding unread subscribed input, does not; When tick 6 is computed; Then A's inbox is empty and its `ticks_unread` is 0, and B's has grown by one. Given a module with `ticks_unread` 3 whose only subscribed message is dropped (R35); Then its `ticks_unread` is 0. | decision 2026-11-03: "An executing module drains its inbox so its age resets, while a waiting module's age only grows"; decision 2026-12-20T21:53:47Z (handoff gate Q4, Q5): "it resets to 0 when the module executes" and "When a module executes, its whole inbox is drained, subscribed or not"; decision 2026-12-20T22:22:26Z (handoff gate round 2 B2): "ticks_unread keeps counting while the module holds any unread subscribed message, and resets to 0 if it holds none."; decision 2026-12-21T03:16:02Z (handoff gate round 3 B2): "R14's rule holds at all times." |
| R17 | must | A module failure (R53: anything that goes wrong between calling the module and applying its writes) is caught at the controller boundary and recorded by an engine write on the reserved path `workspace/error` with `confidence = 1.0`, `salience = 0.0`, and content `{"module": <name>, "error": <exception type name>, "message": <str(exception)>}`, with no traceback. For a malformed return, `error` is the type name of the exception raised while reading the return and `message` is its text; it counts toward quarantine (R18) and the tick completes normally. | Given three selected modules where the second raises `ValueError("bad")`; When the tick runs; Then `workspace/error` holds a message with content `{"module": "<second>", "error": "ValueError", "message": "bad"}`, confidence 1.0, salience 0.0; the third module still executes; and the tick returns without propagating the exception. Given a selected module that returns a value that is not a sequence of `(path, action, payload)` triples; When the tick runs; Then `workspace/error` holds a failure for it and the tick returns normally. | decision 2026-11-03: "the failure is recorded on a reserved `workspace/error` path and the tick completes"; decision 2026-12-20T21:53:47Z (handoff gate Q3): "Engine writes carry confidence 1.0 and salience 0.0. Error content: {"module": <name>, "error": <exception type name>, "message": <str(exception)>}"; decision 2026-12-20T22:22:26Z (handoff gate round 2 B5): "Anything that goes wrong between calling the module and applying its writes is a module failure: recorded on workspace/error and counted toward quarantine, and the tick completes normally."; decision 2026-12-21T03:16:02Z (handoff gate round 3, spec items): "For a malformed return, R17's "error" is the type name of the exception raised while reading the return, and "message" is its text." |
| R18 | must | After `quarantine_after` **consecutive** failures a module is no longer selected for execution, and a success before the threshold resets the counter to zero. | Given `quarantine_after = 3` and a module that raises twice, succeeds once, then raises twice; When ticks run; Then the module is still selectable, and when it raises a third consecutive time it stops being selected. | decision 2026-11-03: "after `quarantine_after: int = 3` *consecutive* failures a module is no longer selected" |
| R19 | must | The quarantine event is recorded by an engine write on the reserved path `workspace/quarantine` with `confidence = 1.0`, `salience = 0.0`, and content `{"module": <name>, "consecutive_failures": <count>}`. | Given `quarantine_after = 3` and a module crossing the threshold; When the quarantining tick completes; Then `workspace/quarantine` holds a message with content `{"module": "<name>", "consecutive_failures": 3}`, confidence 1.0, salience 0.0. | decision 2026-11-03: "the quarantine event is recorded on a reserved `workspace/quarantine` path"; decision 2026-12-20T21:53:47Z (handoff gate Q3): "Quarantine content: {"module": <name>, "consecutive_failures": <count>}" |
| R20 | must | `quarantine_after` is a constructor parameter defaulting to `3`, validated `>= 0`; `quarantine_after = 0` disables quarantine entirely. | Given construction with `quarantine_after = -1`; When the controller is constructed; Then construction is rejected. Given `quarantine_after = 0` and a module that raises on every execution; When many ticks run; Then the module remains selectable indefinitely and no `workspace/quarantine` message is recorded. | decision 2026-11-03: "`quarantine_after = 0` disables quarantine"; decision 2026-12-20T22:22:26Z (handoff gate round 2 B4): "quarantine_after is validated >= 0 and construction with a negative value is rejected, like R10, R11 and R36." |
| R21 | must | A quarantined module re-enters selection only when the caller re-registers it with the controller (R52); there is no automatic re-entry, cooldown, or backoff. Any registered module may re-register at any time, quarantined or not. Re-registering replaces its callable, writes, and subscribes; clears its quarantine and consecutive-failure count; keeps its inbox; unread input is recomputed against the new subscriptions, and `ticks_unread` is kept only if the module still holds unread subscribed input under them, otherwise it is 0 (R14); and keeps its original position in registration order for R23 tie-breaks. | Given a quarantined module; When arbitrarily many ticks pass without caller action; Then it is never selected, and when the caller re-registers it with the controller; Then it is selectable again with its consecutive-failure count at 0. Given a non-quarantined module registered first, holding inbox messages, that re-registers with a new callable and new subscriptions; Then its inbox is unchanged, its unread input counts only messages on the new subscriptions, its `ticks_unread` is unchanged if some inbox message is on a new subscription and 0 if none is, the new callable runs on its next execution, and it still wins R23's registration-order tie-break against a module registered second. | decision 2026-11-03: "No auto re-entry, no cooldown, no backoff ... A quarantined module returns only by the caller re-registering it"; decision 2026-12-20T21:53:47Z (handoff gate C4): "Re-registering a module with the controller clears its quarantine and consecutive-failure count"; decision 2026-12-20T22:22:26Z (handoff gate round 2 B3): "Any registered module may re-register at any time, quarantined or not."; decision 2026-12-21T03:16:02Z (handoff gate round 3 B2): "Re-registering keeps ticks_unread only if the module still holds unread subscribed input under its new subscriptions; otherwise it is 0." |
| R23 | must | Competition ties break by earliest `timestamp`, then record order. Selection ties break by the `timestamp` of each module's best unread message, then module registration order. | Given two candidates with equal raw salience and equal timestamps; When a tick runs; Then the earlier-recorded one wins. Given two modules with equal aged salience whose best unread messages have equal timestamps; When a tick with a cap of 1 runs; Then the earlier-registered module executes. Repeating the identical write sequence produces the identical tick sequence. | decision 2026-12-20T21:53:47Z (handoff gate C3): "competition ties break by earliest timestamp, then record order. Selection ties break by the timestamp of each module's best unread message, then module registration order." |
| R25 | must | A message wins at most once: after winning it is delivered and removed from the candidate set, while the record keeps it. | Given a message that won tick 1 and no new writes; When tick 2 runs; Then that message is not a candidate again and the record still contains it. | decision 2026-12-20T21:53:47Z (handoff gate C2, C3): "Promote R25 to must" and "R25: confirmed, now must" |
| R26 | must | Competition and selection are independent. A tick with no candidate has no winner, delivers nothing, and records nothing for the competition; selection and aging proceed as on any other tick, so modules with unread input may execute. | Given no candidates and a module holding an unread subscribed message; When a tick runs; Then no winner is chosen or delivered, and the module is selected and executes. Given more such modules than the cap; When a tick with no candidate runs; Then the unselected ones gain one tick of `ticks_unread`. | decision 2026-12-20T21:53:47Z (handoff gate C2): "A tick with no candidate has no winner and delivers nothing, but selection still runs over modules with unread inbox input, and those modules may execute." |
| R35 | must | Every module's inbox is bounded. When an inbox holding `max_inbox` messages receives a delivery, the oldest message on a path the module does not subscribe to is dropped; only if every message in the inbox is on a subscribed path is the oldest subscribed message dropped. The bound applies to all modules, not only quarantined ones. No drop event is recorded, because the store's record already retains every message. | Given `max_inbox = 2` and a module that never executes, holding one subscribed message and then one unsubscribed message; When a third winner, on an unsubscribed path, is delivered; Then the older unsubscribed message is dropped and the subscribed one stays. Given `max_inbox = 2` and an inbox of two subscribed messages; When a third winner is delivered; Then the oldest subscribed message is dropped. In both cases all three messages remain in the record. | decision 2026-11-03 (prd gate): "Bound every inbox"; decision 2026-12-20T22:22:26Z (handoff gate round 2 B2): "when an inbox is full, drop the oldest message on a path the module does not subscribe to; only if every message in the inbox is on a subscribed path, drop the oldest subscribed message." |
| R36 | must | `max_inbox` is a constructor parameter, `int = 64`, validated `>= 0`, where `0` means unbounded. Constructor only — no env var, no config file. | Given `max_inbox = -1`; When the controller is constructed; Then construction fails. Given `max_inbox = 0` and a module that never executes; When 200 winners are delivered; Then its inbox holds all 200. | decision 2026-11-03 (prd gate): "max_inbox: int = 64, 0 = unbounded" |
| R52 | must | A module is registered only through the controller, as a name, a callable, its write paths, and its subscribed paths; the controller's registration calls `Store.register_module`. Re-registration follows R21. The callable receives its drained inbox as a tuple of `RecordEntry`, oldest first, and returns a sequence of `(path, action, payload)` writes. | Given a module registered with the controller; Then `Store.modules` lists it with its writes and subscribes. Given that module holds two inbox messages and is selected; When it executes; Then its callable receives both, oldest first, as a tuple of `RecordEntry`. | decision 2026-12-20T21:53:47Z (handoff gate C4, Q1): "The controller has its own registration (name, callable, writes, subscribes), which calls Store.register_module." and "A module is a callable that receives its drained inbox (tuple of RecordEntry, oldest first)"; decision 2026-12-20T21:57:40Z (handoff gate follow-up 1): "Triples (Recommended)" |
| R53 | must | After the module returns, the controller reads its whole return value before applying any write, then applies the writes in order through `Store.write` under the module's registered name. Anything that goes wrong between calling the module and applying its writes is a module failure (R17, R18): the module raises; its return is not a sequence of `(path, action, payload)` triples; the return raises while being read; or `Store.write` raises any exception, which is handled like a rejection. If the failure happens before any write is applied, none are applied. If `Store.write` rejects a write or raises, the controller stops there: writes applied before it stay in the record and the rest are not applied. | Given a module that returns two valid writes; When it executes; Then both are in the record in order with the module as `source`. Given a module that returns a valid write, then a write to an undeclared path, then another valid write; When it executes; Then only the first is in the record, `workspace/error` holds a failure for the module, and its consecutive-failure count rises by one. Given a module that raises, or returns a generator that yields one valid triple and then raises, or returns a sequence containing a 2-tuple; Then none of its writes are in the record and `workspace/error` holds a failure for it. | decision 2026-12-20T21:53:47Z (handoff gate Q1): "The controller applies them via Store.write under the module's registered name after the module returns. If the module raises, none of its writes are applied. If any returned write is rejected by the store, that counts as a failure for R17/R18"; decision 2026-12-20T21:57:40Z (handoff gate follow-up 2): "Stop at first rejection"; decision 2026-12-20T22:22:26Z (handoff gate round 2 B5): "The controller reads the whole return value before applying any write, so a return that fails while being read applies none."; decision 2026-12-21T03:16:02Z (handoff gate round 3, spec items): "Any exception raised by Store.write is handled like a rejection under R53: the controller stops there and it counts as a module failure." |
| R54 | must | Tick N's candidates are the messages recorded before tick N starts and not yet won (R25). Writes applied during tick N compete from tick N+1. | Given a module that, executing in tick 1, writes a message with raw salience 1.0 while the tick-1 candidates are at most 0.5; When tick 1 completes; Then tick 1's winner is the 0.5 message, and tick 2's winner is the 1.0 message. | decision 2026-12-20T21:53:47Z (handoff gate Q6): "Tick N's candidates are messages recorded before tick N starts and not yet won. Writes made during tick N compete from tick N+1." |
| R55 | must | Each module's inbox receives its own copy of the winning message, so a module that mutates a delivered message's `content` changes nothing another module receives. | Given two modules that both receive a winner whose `content` is a dict, the first of which mutates its delivered copy when it executes; When the second executes in the same tick; Then the second receives the original content. | decision 2026-12-21T18:27:42Z (handoff gate, task list): "Order confirmed; yes to copies, reject non-finite, add fallback" (question 1, "yes to copies") |
| R56 | must | `age_weight` must be finite: construction with `math.inf` or NaN is rejected, as R11 rejects negative values. | Given construction with `age_weight = math.inf` or `age_weight = math.nan`; When the controller is constructed; Then construction is rejected. | decision 2026-12-21T18:27:42Z (handoff gate, task list): "Order confirmed; yes to copies, reject non-finite, add fallback" (question 2, "reject non-finite") |
| R57 | must | If converting the exception to text raises while R17 builds the `workspace/error` record, the record's `message` is `"<unprintable>"`, the failure is recorded and counted as in R17 and R18, and the tick completes normally. | Given a selected module that raises an exception whose `__str__` raises; When the tick runs; Then `workspace/error` holds a failure for it with `message` `"<unprintable>"` and the tick returns normally. | decision 2026-12-21T18:27:42Z (handoff gate, task list): "Order confirmed; yes to copies, reject non-finite, add fallback" (question 3, "add fallback"); the text `"<unprintable>"` is the example offered in the question |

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
- **Store R46, R47, R48** — a path has no schema until it is registered; a registration declares
  both the payload schema and the path's legal action set; and a path's schema is set once, so a
  re-registration is rejected. **The caller registers schemas with `Store.register_schema` before
  the first tick; the controller registers no path schema** (handoff gate 2026-12-20T21:53:47Z,
  Q2). Tests for R5 and later register the schemas their fake modules write before ticking. In
  Phase 0 the only legal action is `post`.
- **Store module registration** — modules are registered only through the controller (R52),
  which calls `Store.register_module`; the caller never calls it directly for a module the
  controller executes.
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
| R28 | must | `python -m ruff check src tests` passes at line-length 100, target `py311`. | `python -m ruff check src tests` exits 0 (`pyproject.toml:21-23`). | decision 2026-12-20T21:53:47Z (handoff gate C3): "R28: confirmed, ruff passes at line-length 100, target py311." |
| R29 | must | The feature adds no runtime dependency; implementation uses the standard library only. | `pyproject.toml:13` still reads `dependencies = []` and no third-party import appears in the feature's source. | decision 2026-11-03 constraint: "`dependencies = []` holds. Validation is stdlib only — no pydantic, no attrs" |
| R30 | must | The controller contains no randomness: an identical write sequence under an identical injected clock produces byte-identical records, including identical aging and quarantine outcomes. | Replaying the same write sequence twice in one process, each run with a store built on the same injected clock, yields byte-identical records; no `random`, `uuid4`, ambient-clock, or set/dict-iteration-order-dependent ordering decides a winner or a selection. | decision 2026-11-03 constraint: "Determinism: no randomness in store or controller"; decision 2026-12-20T21:53:47Z (handoff gate C5): "Narrow R30 to: an identical write sequence under an identical injected clock produces byte-identical records." |
| R31 | must | Ticks are sequential and single-threaded: no async, no locking, no parallel module execution. | A tick runs to completion on the calling thread; the feature introduces no thread, task, loop, or lock. | decision 2026-11-03 out of scope: "Concurrency: ticks are sequential and single-threaded. No async, no locking, no parallel module execution" |
| R32 | must | The feature creates no instance data: no file, directory, or database is written anywhere. | After a full test run, `git status --short` shows no untracked instance data and no file was created outside the repo's tracked source and tests. | decision 2026-11-03 constraint: "Instance data stays out of the repo (`AGENTS.md`)" |
| R33 | must | The pre-guard behavior stays reachable without a code change, so the Phase 6 ablation against a single ReAct-style loop remains possible: `age_weight = 0.0`, `quarantine_after = 0`, and `max_inbox = 0` each disable their guard. | Constructing with `age_weight = 0.0, quarantine_after = 0, max_inbox = 0` reproduces decision 4's unaged, unquarantined, unbounded behavior; `max_modules_per_tick` is a cap rather than a guard and stays validated `>= 1`. | ticket: "a single ReAct-style loop on the same task suite" |
| R34 | must | All six acceptance conditions in `decisions.md` are provable with fake modules alone: no model, no hardware, no dependency, nothing running. | `python -m pytest -q` exits 0 from the repo root with only the `dev` extra installed. | decision 2026-11-03: "All seven are provable with fake modules: no model, no hardware, no dependencies."; decision 2026-12-20T22:22:26Z (handoff gate round 2 B1): "Change acceptance condition 5 to "within R13's bound"." |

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
| 1. Tie-break on equal keys | earliest `timestamp` wins; if timestamps also tie, insertion order wins; applies to both the competition and controller selection | yes — handoff gate 2026-12-20T21:53:47Z (C3), with selection breaking on the best unread message's timestamp, then registration order; R23 |
| 4. Does a message that has won stay in contention? | no — a message wins at most once; after winning it is delivered and removed from the candidate set, and the record keeps it | yes — handoff gate 2026-12-20T21:53:47Z (C2, C3), promoted to `must`; R25 |
| 5. A tick with no pending writes | no winner, no module executes, nothing recorded, the tick is a no-op returning normally; sub-question "does a no-op tick still increment `ticks_unread`?" default **yes** | yes, changed — handoff gate 2026-12-20T21:53:47Z (C2): no winner and no delivery, but selection and aging run, so modules may execute; R26 |
| 6. Determinism | no randomness anywhere, so a given write sequence always produces the same tick sequence | yes — handoff gate 2026-12-20T21:53:47Z (C5), narrowed to an identical injected clock; R30 |
| 9. Action for module writes | none: R52 has a module return `(path, payload)` and `Store.write` requires an `action` (`src/positronic_mind/workspace/store.py:74`) | yes — handoff gate 2026-12-20T21:57:40Z: modules return `(path, action, payload)`; R52 |
| 10. All-or-nothing application in R53 | none: `Store.write` validates and appends one write at a time (`store.py:74-95`) and the store has no way to check a write without recording it, while the store is out of scope here | yes — handoff gate 2026-12-20T21:57:40Z: stop at the first rejection, earlier writes stay; R53 |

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
- `src/positronic_mind/workspace/store.py:1-162` and `__init__.py:3-29` — the shipped store the
  controller builds on (read 2026-12-20 for the handoff gate).
- `docs/pipeline/CODEBASE.md:64-68` — no entry point, no `[project.scripts]`, no `__main__.py`.

Commands: `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition' src tests` → exit
0, no source symbol, nothing reusable. Allocation check across both PRDs → 29 functional R-ids,
disjoint, none dropped, none invented.

Looked for and not found: any existing tick, controller, inbox, or quarantine symbol under
`src/` (not found); any `conftest.py` or fixture (not found); any latency, throughput, or memory
budget in the ticket or decisions (not found — so no performance target is stated).

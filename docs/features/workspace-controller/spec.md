# Spec: workspace-controller

PRD: `prd.md` (R-ids below), as edited through the handoff gate 2026-12-21T17:47:03Z
(`decisions.md`, `## Gate: handoff, round 4 blocker`), which closed the requirements review.
Every functional and non-functional R-id carries a `source` cell (`prd.md:50-72,120-127`); none
was dropped. Decisions: `decisions.md`. Scope authority: `ticket.md`.

Patterns followed (the repo has one layer with code; layers it lacks are named, not invented):

| layer | example followed | how it is used here |
|---|---|---|
| package module | `src/positronic_mind/workspace/store.py:1` (module docstring), `:10` (type alias `Clock = Callable[[], float]`), `:24-36` (`@dataclass(frozen=True, slots=True)` value types) | `controller.py` opens with a docstring, declares `Module` and `Write` aliases the same way, and uses a frozen slotted dataclass for the read-only `ModuleState` |
| rejection | `src/positronic_mind/workspace/store.py:20` (`RejectionError`, one exception type for the layer; `docs/pipeline/CODEBASE.md` "One exception type per layer for every rejection") | constructor validation raises the same `RejectionError` |
| read-only views | `src/positronic_mind/workspace/store.py:97-111` (properties returning `MappingProxyType` / tuples) | `Controller.state()` returns an immutable snapshot; no internal list escapes |
| re-exports | `src/positronic_mind/workspace/__init__.py:3-29` | new public names added to the import list and `__all__` |
| tests | `tests/test_workspace_store.py:41` (tracer test), `:194-199` (table test with `parametrize` ids), `:124-141` (AST stdlib/no-I/O check), `:415` (replay test) | one flat file `tests/test_workspace_controller.py`, names `test_<R-ids>_<behavior>`, table-driven per behavior |
| services / repositories / handlers / migrations / logging | none exist (`grep -rn -E 'logging|getLogger|print\(' src --include='*.py'` → exit 1; `docs/pipeline/CODEBASE.md`, AGENTS.md "No DB, queues, or API layer yet") | none added |
| fixtures | none (`ls tests/__init__.py tests/conftest.py conftest.py` → not found; `conftest.py` is protected config, `pipeline.json` `protected_config_globs`) | each test builds its own `Store` and `Controller` inline |

No `data-model.md`: this feature changes no entity, table, schema, or persisted structure. The
message field set stays frozen (store R4, `store.py:24-30`); the controller's per-module state
(inbox, `ticks_unread`, failure count, quarantine flag) is in-memory runtime state that is never
written to the record or to disk (`prd.md:131-135`, "Data created/changed/deleted: none
persisted").

## Shape of the change

- **create** `src/positronic_mind/workspace/controller.py`: the whole controller.
- **change** `src/positronic_mind/workspace/__init__.py`: import and add to `__all__` the names
  `Controller`, `Module`, `ModuleState`, `Write`. Nothing else in the file changes.
- **create** `tests/test_workspace_controller.py`: every new test.
- **change** `tests/test_workspace_store.py:124`: add `"controller.py"` to the parametrize list of
  the existing AST check, so R29, R31 and R32 are proven for the new module by the existing test
  rather than a copy of it. No other line of that file changes.
- **no change** to `src/positronic_mind/workspace/store.py`. The PRD puts the store out of scope
  (`prd.md:155-158`), and every store operation the controller needs exists (below).

Store operations the controller uses, each read in this run:
`Store.register_module` (`store.py:69-72`, overwrites in place so the dict key keeps its position),
`Store.write` (`store.py:74-82`), `Store.engine_write` (`store.py:84-87`), `Store.modules`
(`store.py:101-103`, for each module's `subscribes`), `Store.candidates` (`store.py:109-111`,
append-only, so a candidate's index never changes), `RecordEntry` (`store.py:33-36`),
`RejectionError` (`store.py:20`), `ERROR_PATH`, `QUARANTINE_PATH`, `POST` (`store.py:12-16`).

Reuse, one line per created item. The shared search is
`grep -rn -iE 'controller|tick|quarantin|inbox|age_weight|ticks_unread|select|Callable' src --include='*.py'`
→ only the reserved-path constants and the `Clock` alias (`store.py:6,10,13-14`,
`__init__.py:7,21`).

| created | reuse line |
|---|---|
| `controller.py` (module) | Searched: shared pattern; nothing reusable, no tick, selection or inbox code exists. The store is not extended because the PRD puts it out of scope and decision "the store has no knowledge of ticks" (`docs/roadmaps/workspace.md:27-30`). |
| `Controller` | Searched: shared pattern; no class drives the store. |
| `Module` (type alias) | Reused: the alias style of `store.py:10` (`Clock`). Searched `Callable\[` → only `Clock`, which has a different signature. |
| `Write` (type alias) | Reused: `Store.write`'s parameter types `(path: str, action: str, payload: Mapping[str, object])` (`store.py:74`); the alias is that triple, not a new shape. |
| `ModuleState` (frozen dataclass) | Searched: shared pattern plus `class ` → `ModuleRegistration` (`store.py:49-52`) holds `writes`/`subscribes`, not runtime state. Not generalized: adding inbox or failure fields to a store type would put controller state in the store (`decisions.md`, inherited store R4 note). |
| `_Slot` (private mutable per-module record: callable, inbox list, `ticks_unread`, failures, quarantined) | Searched: shared pattern; nothing holds a callable. `writes`/`subscribes` are **not** copied into it: the controller reads them from `Store.modules` (`store.py:101-103`), so there is one copy of each declaration. |
| inbox container | Searched: `deque` in src → none. `collections.deque(maxlen=)` rejected: it always evicts the oldest element, and R35 evicts the oldest *unsubscribed* one first. A plain `list` is enough. |
| won-set (`set[int]` of candidate indices) | Reused: `Store.candidates` (`store.py:109-111`) as the candidate source. Won-ness is the controller's (store R41, `prd.md:92-95`). |
| `tests/test_workspace_controller.py` | Searched: `ls tests/` → `test_package.py`, `test_workspace_store.py`; neither tests a controller. |
| test clock | Searched: `_counter_clock` exists at `tests/test_workspace_store.py:29-31`, but `tests/` is not a package (no `__init__.py`) and `conftest.py` is protected, so it cannot be shared without a cross-test-module import. Tests use the stdlib one-liner `itertools.count(1.0).__next__` (verified: yields `1.0, 2.0`, type `float`), so no helper is copied. |

## Public interface (`positronic_mind.workspace`)

```python
Write = tuple[str, str, Mapping[str, object]]            # (path, action, payload), as Store.write
Module = Callable[[tuple[RecordEntry, ...]], Iterable[Write]]

@dataclass(frozen=True, slots=True)
class ModuleState:
    inbox: tuple[RecordEntry, ...]       # oldest first
    ticks_unread: int
    consecutive_failures: int
    quarantined: bool

class Controller:
    def __init__(
        self,
        store: Store,
        *,
        max_modules_per_tick: int = 3,   # R10, validated >= 1
        age_weight: float = 0.1,         # R11, R56: finite and >= 0.0
        quarantine_after: int = 3,       # R20, validated >= 0; 0 disables
        max_inbox: int = 64,             # R36, validated >= 0; 0 = unbounded
    ) -> None: ...
    def register(
        self, name: str, module: Module, writes: Iterable[str], subscribes: Iterable[str]
    ) -> None: ...                       # R52, R21
    def tick(self) -> None: ...          # one tick; never raises for a module failure
    def state(self, name: str) -> ModuleState: ...  # KeyError if not registered here
```

- Construction: an invalid value raises `RejectionError` naming the parameter. Validation is
  written as `if not value >= bound` so a NaN `age_weight` is rejected by the same comparison.
  The caller builds the `Store` (with its clock) and registers every schema with
  `Store.register_schema` before the first tick (`prd.md:96-101`, gate Q2). The controller
  registers no schema.
- `register` calls `store.register_module(name, writes, subscribes)` first. If the store rejects
  it (the name `"engine"`, `store.py:70-71`), the `RejectionError` propagates and controller state
  is unchanged.
- `tick` returns `None`. What happened is observable through the record, through `state()`, and
  through the calls the fake modules receive. No tick-result type is added.
- `state` returns a snapshot. Each snapshot has its own copy of the content, so changing it never
  affects the controller or another snapshot.

## Data flow

One call to `Controller.tick()`:

1. **Snapshot candidates (R54, R25).** `snapshot = store.candidates`, taken before anything else,
   so writes applied later in this tick are not in it. Unwon candidates are the indices `i` of
   `snapshot` with `i not in self._won`. Indices are stable because the record is append-only
   (`store.py:93`) and `candidates` filters it in order (`store.py:111`).
2. **Competition (R5, R23, R26).** If there is no unwon candidate: no winner, go to step 4. Else
   the winner is the unwon candidate with the smallest key
   `(-message.salience, message.timestamp, i)`: highest raw salience, then earliest timestamp,
   then record order. Add `i` to `self._won`.
3. **Delivery (R6, R35, R14).** For every module registered with the controller, in registration
   order, quarantined or not: if `max_inbox > 0` and the inbox already holds `max_inbox`
   messages, remove one first. The victim is the oldest inbox message whose path is not in the
   module's `subscribes`; if every inbox message is subscribed, the oldest message. Then append
   the module's own copy of the winner (R55), so no two inboxes share a message object: the
   winner's content is serialized once per tick with `json.dumps`, and each inbox gets a
   `RecordEntry` rebuilt around its own `json.loads` of that string. The incoming message is never the one dropped (gate 2026-12-21T03:16:02Z: "max_inbox
   = 1 behaves as R35 states; no special case"). Then apply the R14 invariant: a module with no
   unread subscribed message has `ticks_unread = 0`. Reserved-path messages are never delivered,
   because the winner comes from `candidates`, which excludes them (`store.py:111`).
4. **Selection (R7, R8, R9, R12, R23).** Eligible: modules that are not quarantined and hold at
   least one unread subscribed message (inbox entry whose path is in `store.modules[name].subscribes`).
   For each, its *best* message is the unread subscribed message with the highest raw salience,
   earliest timestamp on a tie, earliest in the inbox after that. Key:
   `aged = best.salience + age_weight * ticks_unread`, a plain float compared exactly.
   Sort ascending by `(-aged, best.timestamp, registration_index)` and take the first
   `max_modules_per_tick`. `registration_index` is the module's position in the controller's
   registration dict, which re-registration does not move (R21).
5. **Execution (R52, R53, R17, R18, R19, R14)**, in selected order, one module at a time:
   1. `entries = tuple(inbox)`; clear the inbox; set `ticks_unread = 0`. The drain happens on
      every execution, including one that fails.
   2. Inside one `try` that catches `Exception`:
      `returned = module(entries)`; then
      `writes = [(path, action, payload) for path, action, payload in returned]`. This reads the
      whole return before any write is applied. A non-iterable, an item that is not a 3-item
      iterable, or an iterator that raises all raise here, so none are applied. Then, for each
      write in order, `store.write(name, path, action, payload)`. The first exception of any type
      stops the loop. Writes applied before it stay in the record.
   3. On an exception `exc`: `text = str(exc)`, or `"<unprintable>"` if that raises any
      `Exception` (R57). Call `store.engine_write(ERROR_PATH, POST, {"content": {"module":
      name, "error": type(exc).__name__, "message": text}, "confidence": 1.0, "salience":
      0.0})` and increment `consecutive_failures`. If `quarantine_after > 0` and the count has
      reached `quarantine_after`, set `quarantined = True` and call
      `store.engine_write(QUARANTINE_PATH, POST, {"content": {"module": name,
      "consecutive_failures": count}, "confidence": 1.0, "salience": 0.0})`. These records are
      written immediately, before the next selected module runs.
   4. On no exception, set `consecutive_failures = 0`.
6. **Aging (R14, R26).** For every module that did not execute in this tick (quarantined ones
   included): if it holds an unread subscribed message, `ticks_unread += 1`. Otherwise
   `ticks_unread = 0`. This runs on every tick, including a tick with no candidate.
7. `tick()` returns `None`.

`register(name, module, writes, subscribes)`:

1. `store.register_module(name, writes, subscribes)`. A store rejection propagates and nothing
   else changes.
2. New name: append a `_Slot(module, inbox=[], ticks_unread=0, failures=0, quarantined=False)`.
   This is the module's registration position.
3. Existing name (R21): replace the callable, set `failures = 0` and `quarantined = False`, keep
   the inbox and the dict position. If no inbox message is on a new subscribed path, set
   `ticks_unread = 0`. Otherwise keep it.

## R13 counting convention

R13 lets the spec add one tick "if the spec's tick-counting convention requires it". It does not
require it under this convention:

- Ticks are numbered 1, 2, … in call order. The **origin** `O` is a count of completed ticks.
  - When `ticks_unread` leaves 0 at the end of tick `t` (step 6), the origin is `O = t`.
  - When a quarantined module is re-registered between tick `r` and tick `r + 1`, the origin is
    `O = r`.
  - The origin is the later of the two.
- **Guarantee:** with `age_weight > 0`, the module executes at some tick `t ≤ O + B`, where
  `B = ceil(1 / age_weight) + ceil((n − 1) / max_modules_per_tick)` and `n` is the number of
  modules registered with the controller at tick `t`. `n` never decreases, because there is no
  unregister. This holds only if the module held unread subscribed input and was not quarantined
  at the end of every tick from `O` to `t − 1`. If `ticks_unread` returns to 0, a new origin is
  taken the next time it leaves 0.
- Evidence: the data flow above, modelled in Python and run on stdin in this session (no file
  written), with 6,000 random scenarios per mode. The scenarios used n 2–7, cap 1–3, `age_weight`
  in {1, 1/2, 1/4, 1/5, 1/8, 1/10}, `max_inbox` 0–3, `quarantine_after` 0–3, random failures,
  random re-registration, and, in some modes, modules added mid-run. Worst value of
  `(t − O) − B`: 0 with fixed n; 0 with growth and n taken at the origin; 0 with growth and n
  taken at `t`. In the operator's named scenario (cap 1, two competitors fed a fresh 1.0 every
  tick, M's 0.1 delivered at tick 2), M executes at tick 12: `t − O = 10`, `B = 12`. With cap 3
  and eight competitors, M executes at tick 12: `t − O = 10`, `B = 13`.

## Per requirement

Test names are in `tests/test_workspace_controller.py` unless stated otherwise. "Table" means one
parametrized test whose ids name the Given/When/Then cases.

### R5: highest raw salience wins
- Approach: data flow step 2.
- Files: `controller.py` (`Controller.tick`).
- Interfaces: `tick() -> None`. The winner is observable as the entry appended to every inbox.
- Tests: `test_R5_R6_R22_R52_R53_R54_tracer_tick_delivers_executes_and_applies` (single
  candidate); `test_R5_R23_R25_R26_R54_competition` case `highest_raw_wins` (0.9, 0.4, 0.2 → 0.9).

### R6: delivery to every module, quarantined included
- Approach: step 3 iterates every slot regardless of `quarantined`.
- Files: `controller.py`.
- Tests: the tracer (two modules, both inboxes hold the winner);
  `test_R6_R18_R19_R20_R21_R33_quarantine` case `quarantined_still_receives_delivery` (three modules,
  one quarantined, all three inboxes hold the winner).

### R7: at most `max_modules_per_tick` execute
- Approach: step 4 slices the sorted list to `max_modules_per_tick`.
- Tests: `test_R7_R8_R9_R12_R23_R33_selection` case `default_cap_three_of_eight` (eight modules with
  unread input, cap omitted → exactly three fake modules are called).

### R8: rank by aged salience; unread means subscribed only
- Approach: step 4. Eligibility and `best` use only inbox entries whose path is in
  `store.modules[name].subscribes`.
- Tests: `test_R7_R8_R9_R12_R23_R33_selection` cases `aged_rank_cap_two` (A, B, C at 0.5, 0.8, 0.3,
  cap 2 → B and A run, C does not) and `unsubscribed_only_not_selected`.

### R9: aged key, selection only, exact comparison
- Approach: step 4 key `best.salience + age_weight * ticks_unread`; step 2 never reads
  `ticks_unread`. No tolerance and no rounding.
- Tests: `test_R7_R8_R9_R12_R23_R33_selection` case `aged_key_exact`. The module holds 0.25 and 0.5
  subscribed and has `ticks_unread` 4 with `age_weight = 0.25`. A fresh 1.0 candidate wins the
  competition. The module's key equals 1.5 exactly: with cap 1 and a constant clock, it ties a
  second module whose key is exactly 1.5 (1.0 + 0.25 × 2), and registration order decides in both
  registration orders. Values are exactly representable (`0.5 + 0.25*4 == 1.5` → `True`, probed
  in this session).

### R10, R11, R20 (validation part), R36 (validation part): constructor parameters
- Approach: `Controller.__init__` validates each parameter in order and raises `RejectionError`.
  `age_weight` must satisfy `math.isfinite(age_weight) and age_weight >= 0.0` (R11, R56).
- Interfaces: keyword-only parameters as above. No env var and no config file (nothing in the
  module reads `os`, which the AST check forbids, `tests/test_workspace_store.py:118-120`).
- Tests: `test_R10_R11_R20_R36_constructor_defaults_and_rejections`, a table with cases
  `cap_zero`, `age_weight_negative`, `age_weight_nan`, `age_weight_inf` (R56), `quarantine_after_negative`,
  `max_inbox_negative` → `pytest.raises(RejectionError)`. Defaults are checked through
  `inspect.signature(Controller).parameters`, the same technique as
  `tests/test_workspace_store.py:98-104`: 3, 0.1, 3, 64. The behavior of the defaults is covered
  by the R7 case (cap omitted) and the R13 scenarios (`age_weight` omitted).

### R12: `age_weight = 0.0` is unaged ranking
- Approach: no special case. The key reduces to `best.salience`.
- Tests: `test_R7_R8_R9_R12_R23_R33_selection` case `age_weight_zero_unaged`. A module holds a 0.1
  message for 40 ticks while a higher-salience module receives fresh input every tick. Its rank
  stays its raw salience, and the sequence of executed names equals the sequence from a run that
  ranks by raw salience alone. With cap 1 it never runs.

### R13: starvation bound
- Approach: emergent from steps 3–6 and the convention above. No code exists only for R13.
- Tests: `test_R13_starvation_bound`, parametrized over scenarios. A shared helper drives ticks,
  feeds writes between ticks through a feeder module (registered with the controller, subscribes
  to nothing, so it never executes), and records each module's executions. After each tick it
  reads `controller.state(name)` and tracks the origin by the convention above: `ticks_unread`
  leaving 0, and re-registration out of quarantine. It asserts `t − O ≤ B` at every execution of
  a module whose wait qualifies. Scenarios:
  1. `cap1_two_hot_competitors`: cap 1, two competitors subscribed to `hot`, fed a fresh 1.0
     every tick, and M subscribed to `quiet` with one 0.1 delivered at tick 2. M executes at tick
     12; `t − O = 10 ≤ 12`.
  2. `default_cap_eight_competitors`: as 1, with cap omitted (3) and eight competitors. M executes
     at tick 12; `t − O = 10 ≤ 13`.
  3. `higher_message_while_waiting`: M receives a higher subscribed message mid-wait.
  4. `max_inbox_one_alternating`: `max_inbox = 1`, winners alternate between M's subscribed path
     and an unsubscribed one. M's input is evicted and the origin restarts, so the test asserts
     only the qualifying waits.
  5. `reregister_nonmatching_then_input`: M re-registers with subscriptions matching nothing in
     its inbox (`ticks_unread` → 0), then receives input.
  6. `quarantined_gains_input_then_reregistered`: M is quarantined, gains input, then is
     re-registered. The origin is the re-registration.
  Rows 1–3 are written with T5, rows 4–5 with T7, row 6 with T9 (see `tasks.md`).
- With `age_weight = 0.0` there is no bound to test; R12 covers it.

### R14: per-module `ticks_unread`, drain, invariant
- Approach: step 5.1 drains and resets; step 6 ages; the invariant is reapplied after delivery
  (step 3) and after re-registration.
- Tests: `test_R14_R26_R52_aging_and_drain`, a table with cases `executed_drained_and_reset`
  (cap 1 keeps the module waiting while it gains a second message; when it runs, its callable
  receives both as a `tuple` of `RecordEntry`, oldest first, unsubscribed entries included;
  afterwards its inbox is empty and `ticks_unread` 0) and
  `waiting_module_gains_one`; `test_R14_R33_R35_R36_inbox_bound` case
  `only_subscribed_dropped_resets_age` (`ticks_unread` 3 → 0).

### R17: failure capture on `workspace/error`
- Approach: step 5.2–5.3. `except Exception` (not `BaseException`, see risks).
- Tests: `test_R17_R53_module_failures`, a table. Each case has three selected modules where the
  middle one fails. Cases: `raises_value_error` (content `{"module": ..., "error": "ValueError",
  "message": "bad"}`), `returns_none` (`TypeError`), `returns_two_tuple` (`ValueError`),
  `generator_raises_after_one` (the raised type), `undeclared_path_mid_sequence`
  (`RejectionError`; the first write is applied), `store_write_type_error` (a list path →
  `TypeError`, probed in this session), `unprintable_exception` (R57: `__str__` raises; `message`
  is `"<unprintable>"`). Each case asserts: source `ENGINE_SOURCE`, confidence 1.0,
  salience 0.0, the third module still ran, `tick()` returned normally, and
  `consecutive_failures` rose by one.

### R18: quarantine after consecutive failures; success resets
- Approach: step 5.3–5.4. A quarantined slot is excluded at step 4.
- Tests: `test_R6_R18_R19_R20_R21_R33_quarantine` case `consecutive_not_cumulative`. With
  `quarantine_after = 3`, the module raises, raises, succeeds, raises, raises and is still
  selectable. On the third consecutive failure it is never selected again, even with fresh input
  over many ticks.

### R19: quarantine record
- Approach: step 5.3.
- Tests: same table, case `quarantine_record`: `workspace/quarantine` holds content
  `{"module": name, "consecutive_failures": 3}`, confidence 1.0, salience 0.0, source
  `ENGINE_SOURCE`, recorded right after that failure's `workspace/error` entry.

### R20: `quarantine_after` validation and disabling
- Approach: constructor check; step 5.3 skips quarantine when the value is 0.
- Tests: validation in `test_R10_R11_R20_R36_constructor_defaults_and_rejections`; disabling in
  `test_R6_R18_R19_R20_R21_R33_quarantine` case `zero_disables`. A module that raises on every one of
  10 ticks is selected every tick and no `workspace/quarantine` entry exists.

### R21: re-registration
- Approach: `register` step 3.
- Tests: `test_R21_R23_R52_reregistration`, a table with cases
  `keeps_inbox_and_position_replaces_callable` (registered first, re-registers with a new callable
  and subscriptions; inbox unchanged; new callable runs next; still wins R23's registration tie
  against a module registered second), `ticks_unread_kept_when_input_remains`, and
  `ticks_unread_zero_when_no_input_remains`. `test_R6_R18_R19_R20_R21_R33_quarantine` case
  `reregister_clears_quarantine`: never selected over 20 ticks without caller action;
  re-registering makes it selectable with `consecutive_failures` 0.

### R23: tie-breaks
- Approach: competition key in step 2, selection key in step 4. With equal keys, "by the timestamp
  of each module's best unread message" is read as earliest first, mirroring the competition (see
  risks).
- Tests: `test_R5_R23_R25_R26_R54_competition` case `equal_salience_equal_time_record_order`
  (clock `lambda: 1.0`); `test_R7_R8_R9_R12_R23_R33_selection` case `tie_registration_order`;
  reproducibility in `test_R30_replay_is_identical`.

### R25: a message wins at most once
- Approach: won-set, step 1–2.
- Tests: `test_R5_R23_R25_R26_R54_competition` case `winner_not_candidate_again`. Tick 2 with no
  new writes delivers nothing, and `store.record` still holds the message.

### R26: no candidate; selection and aging still run
- Approach: step 2 finds no winner, step 3 is skipped, and steps 4–6 run unchanged.
- Tests: `test_R5_R23_R25_R26_R54_competition` case `no_candidate_still_executes` (no delivery;
  the module holding unread input executes); `test_R14_R26_R52_aging_and_drain` case
  `no_candidate_unselected_age` (more modules than the cap; the unselected gain one tick).

### R35, R36 (unbounded part): inbox bound
- Approach: step 3.
- Tests: `test_R14_R33_R35_R36_inbox_bound`, a table with cases `drops_oldest_unsubscribed_first`
  (`max_inbox = 2`), `drops_oldest_subscribed_when_all_subscribed`, and
  `zero_is_unbounded_200`. Each case also asserts that every delivered message is still in
  `store.record`.

### R52: module interface and registration
- Approach: `register` and step 5.1–5.2.
- Tests: the tracer (`store.modules[name]` equals `ModuleRegistration(writes, subscribes)`, and
  the callable receives a `tuple` of `RecordEntry`); `test_R14_R26_R52_aging_and_drain` case
  `executed_drained_and_reset` (two entries, oldest first);
  `test_R21_R23_R52_reregistration`; and a case `engine_name_rejected` in the same table
  (`register("engine", ...)` → `RejectionError`; `state("engine")` → `KeyError`).

### R53: applying writes
- Approach: step 5.2.
- Tests: the tracer (two valid writes recorded in order with the module as `source`);
  `test_R17_R53_module_failures` (all failure kinds and the stop-at-first-rejection case).

### R54: candidates are fixed at tick start
- Approach: step 1.
- Tests: the tracer. The module writes 1.0 in tick 1 while the tick-1 candidate is 0.5, so tick 1
  delivers the 0.5 message and tick 2 delivers the 1.0 message. Also
  `test_R5_R23_R25_R26_R54_competition` case `write_during_tick_competes_next`.

### R55: each inbox gets its own copy
- Approach: step 3 serializes the winner's content once with `json.dumps` and gives each inbox a
  `RecordEntry` whose `Message` carries its own `json.loads` of that string; the other `Message`
  fields are immutable scalars and are reused. The content is strict JSON the store already
  encoded and decoded (`store.py:150-155`, `:159-160`), so the round trip is complete and yields
  the same value `candidates` returns. `copy.deepcopy` is not used: it recurses about two frames
  per nesting level and raised `RecursionError` out of `tick()` at 500 levels, content the store
  accepts (finding H1, decisions.md gate 2026-12-23).
- Tests: `test_R55_each_inbox_gets_its_own_copy` (two modules, a dict-content winner, the first
  mutates its copy, the second receives the original), and
  `test_R55_R6_deeply_nested_winner_delivered_to_every_inbox` (H1: content nested 700 levels,
  built with a loop, delivered to every inbox; `tick()` returns).

### R56: `age_weight` must be finite
- Approach: see R10/R11 validation; `math.isfinite` rejects `inf` and NaN.
- Tests: `test_R10_R11_R20_R36_constructor_defaults_and_rejections` cases `age_weight_inf`,
  `age_weight_nan`.

### R57: fallback when the exception text cannot be built
- Approach: step 5.3; `str(exc)` inside `try`/`except Exception`, falling back to
  `"<unprintable>"`.
- Tests: `test_R17_R53_module_failures` case `unprintable_exception`.

### Inherited: store R22 delivery clause
- Approach: step 3 delivers only winners drawn from `candidates`.
- Tests: the tracer calls `store.engine_write(ERROR_PATH, ...)` before ticking and asserts no
  inbox holds a reserved-path entry; `test_R17_R53_module_failures` asserts no inbox ever holds an
  `ERROR_PATH` entry after a failure.

### R27, R28: mypy strict, ruff
- Approach: annotate every public and private symbol; line length 100.
- Proof: `python -m mypy` and `python -m ruff check src tests` exit 0 (run by the implementer per
  task and by the reviewer).

### R29, R31, R32: stdlib only, single-threaded, no instance data
- Approach: `controller.py` imports only `collections.abc`, `dataclasses`, `math` if needed, and
  `positronic_mind.workspace.store`. No threading, async, I/O, or `open`.
- Tests: `tests/test_workspace_store.py::test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io[controller.py]`.
  This is the existing AST check with one parametrize value added. It also checks `__init__.py`,
  which this feature edits.

### R30: determinism
- Approach: no randomness and no ambient clock. Every ordering decision uses an explicit key
  (steps 2 and 4) or dict insertion order (registration). The won-set is only probed for
  membership and never iterated.
- Tests: `test_R30_replay_is_identical`. One scripted scenario with failures, a quarantine, aging
  and a drop runs twice, each on a fresh `Store(clock=itertools.count(1.0).__next__)`. The two
  `store.record` tuples compare equal, and so do the lists of executed names. This follows
  `tests/test_workspace_store.py:415-423`.

### R33: pre-guard behavior reachable
- Approach: the three disabling values need no code path of their own.
- Tests: the disabling cases sit in tests whose names carry R33: `age_weight_zero_unaged` (R12),
  `zero_disables` (R20), `zero_is_unbounded_200` (R36). No duplicate test is written (test-writer
  role: "a criterion already asserted elsewhere gets a reference").

### R34: provable with fakes
- Proof: every test above uses plain-callable fake modules. `python -m pytest -q` exits 0 with
  only the `dev` extra installed.

## Failure modes

| failure | behavior | R-id |
|---|---|---|
| module raises any `Exception` | recorded on `workspace/error`, its writes not applied, failure counted, the tick continues with the next selected module | R17, R53 |
| module returns a non-iterable, a non-triple item, or an iterator that raises | same as above, reading fails before any write | R17, R53 |
| `Store.write` raises `RejectionError` or any other exception partway through | stop there; earlier writes stay; failure recorded and counted | R53 |
| module raises `BaseException` that is not an `Exception` (`KeyboardInterrupt`, `SystemExit`) | propagates out of `tick()`; the tick is incomplete (the module's inbox is already drained) | not covered by a requirement; see risks |
| `str(exc)` itself raises | `message` is `"<unprintable>"`; recorded and counted like any failure | R57 |
| consecutive failures reach `quarantine_after > 0` | quarantined; recorded on `workspace/quarantine`; still receives delivery; re-enters only by re-registration | R18, R19, R21, R6 |
| invalid constructor value | `RejectionError` at construction | R10, R11, R20, R36 |
| registering the name `"engine"` | `RejectionError` from the store; controller unchanged | R52 (store R49) |
| a module registered on the `Store` directly, bypassing the controller | the controller does not know it: no inbox, never executes | R52 says modules are registered only through the controller |
| inbox full | oldest unsubscribed dropped, else oldest subscribed; no record entry, since the record keeps every message | R35 |
| no candidate | no winner and no delivery; selection and aging run | R26 |
| `state()` for an unknown name | `KeyError` | R52 |

## Security

- Authorization: none applies. The feature is in-process with no user, network, or
  authentication surface (`prd.md:136-140`). The only privilege boundary is the engine identity.
  Only the controller calls `Store.engine_write`, and only for `ERROR_PATH` and
  `QUARANTINE_PATH`. Module writes go through `Store.write(name, ...)` under the registered name,
  so a module cannot write as another module or as the engine (`store.py:75-79`, store R38).
- Input validation: constructor parameters in `Controller.__init__`. Module write content, paths,
  actions and payload shape in `Store.write` (`store.py:74-95`), not duplicated in the
  controller. Engine-write content is built by the controller from `str` values only, so it is
  always strict JSON (store R50, `store.py:144-156`).

## Observability

- Logs, metrics, and traces: none added. The repo has no logging (`grep -rn -E
  'logging|getLogger|print\('` → exit 1). The PRD names the record as the trace
  (`docs/proposal.md:91`). Failures and quarantines are visible there as engine writes (R17,
  R19); everything else is visible through `Controller.state()`.

## Risks and rejected alternatives

| risk or alternative | decision | reason |
|---|---|---|
| one `RecordEntry` object shared by every inbox | each inbox gets its own JSON round trip of the content (R55); `copy.deepcopy` rejected (H1: `RecursionError` on deep content the store accepts) | answered at the task-list gate 2026-12-21T18:27:42Z; method set at the H1 gate 2026-12-23 |
| `age_weight = math.inf` or NaN | rejected at construction (R56) | answered at the task-list gate 2026-12-21T18:27:42Z |
| `str(exc)` can raise | fallback `"<unprintable>"` (R57) | answered at the task-list gate 2026-12-21T18:27:42Z |
| catch `BaseException` | rejected; catch `Exception` | it would swallow `KeyboardInterrupt`/`SystemExit` and make the process unstoppable from a module. The gate's "anything that goes wrong" is read as program errors. |
| a module re-entering `tick()` or `register()` from inside its callable | not guarded | R31 makes ticks single-threaded and sequential. A re-entrancy guard is new behavior. Listed so review does not treat it as a defect. |
| selection tie on timestamp read as earliest first | adopted | the gate says "by the timestamp of each module's best unread message" without a direction. Earliest mirrors the competition rule in the same answer. R23's acceptance does not depend on it. The task-list gate can overturn it. |
| `store.candidates` decodes every non-reserved record on each tick (`store.py:109-111`), O(record) per tick | accepted | no performance budget is stated (`prd.md:214`), and the store is out of scope. Noted for Phase 2. |
| `collections.deque(maxlen=)` for inboxes | rejected | it evicts the oldest element whatever its path, and R35 prefers unsubscribed ones |
| track won messages by `RecordEntry` value | rejected | equal entries compare equal (`store.py:33-36`, frozen dataclass), so indices are used |
| controller pre-validates writes before applying any | rejected | it would duplicate store validation. The gate chose "Stop at first rejection" (2026-12-20T21:57:40Z). |
| a store batch-write API for all-or-nothing | rejected | it changes the store, which is out of scope, and the operator chose stop at first rejection |
| `ValueError` for constructor validation | rejected | the layer convention is one exception type for every rejection (`store.py:20`, `CODEBASE.md`) |
| `tick()` returns a result object (winner, executed names) | rejected | it adds a public type that no requirement asks for. The record, `state()` and the fakes observe everything. |
| copying `writes`/`subscribes` into controller state | rejected | the store already holds them (`store.py:101-103`). One copy avoids drift on re-registration. |

## Evidence

Files read (this run):
- `docs/features/workspace-controller/state.json:1-31`, `ticket.md:1-81`, `prd.md:1-214`,
  `decisions.md:1-426` (all gates through 2026-12-21T17:47:03Z), `review-log.md:1-225` (all four
  requirements-review rounds).
- `docs/pipeline/rules/grounding.md`, `rules/scope.md`, `rules/tdd.md`, `templates/spec.md`,
  `templates/tasks.md`, `templates/data-model.md`, `stages/handoff.md`, `roles/architect.md`,
  `roles/test-writer.md:1-40`, `PROCESS.md:20-83` (grep), `pipeline.json` (full;
  `max_task_loc` 300), `CODEBASE.md:1-5,14-27,73-103` (header and grep; regenerated 2026-12-20,
  newer than the last `src` commit 2026-12-19T14:26:25-08:00).
- `src/positronic_mind/workspace/store.py:1-162`, `src/positronic_mind/workspace/__init__.py:1-29`,
  `tests/test_workspace_store.py:1-423`, `tests/test_package.py:1-5`, `pyproject.toml:1-32`.
- Related (`state.json.related`), all reachable: `docs/roadmaps/workspace.md:25-50`,
  `docs/features/workspace-store/{spec.md:1-50,tasks.md:1-60}` (format precedent),
  `docs/proposal.md:89-95,213-216,232-240`, `docs/decisions.md:19-24` (grep). No contradiction
  with the PRD found.

Commands (exit codes):
- `python -m pytest -q` → 54 passed, exit 0. `python -m ruff check src tests` → exit 0.
  `python -m mypy` → "no issues found in 9 source files", exit 0. Python 3.14.5 in `.venv`.
- `grep -rn -iE 'controller|tick|quarantin|inbox|age_weight|ticks_unread|select|Callable' src --include='*.py'`
  → exit 0, store constants and `Clock` only.
- `grep -rn -E 'logging|getLogger|print\(' src --include='*.py'` → exit 1 (none).
- `ls tests/__init__.py tests/conftest.py conftest.py` → not found (all three).
- `python -I` probe (stdin) → exit 0: `itertools.count(1.0).__next__` yields floats; 2-tuple
  unpack raises `ValueError`; `None` return raises `TypeError`; a generator raising
  `RuntimeError` propagates; `Store.write` with a list path raises `TypeError`; `inf*0` is
  `nan`; `nan >= 0.0` is `False`; `0.5+0.25*4 == 1.5` is `True`.
- R13 model (stdin, `python3 -I - 20000`, then `- 6000` with the strict re-registration rule) →
  exit 0; worst `(t − O) − B` = 0 in every mode. Named scenarios (stdin) → exit 0: M at tick 12,
  `t − O` 10, `B` 12 (cap 1, two competitors) and 13 (cap 3, eight competitors).

Looked for and not found: any tick, controller, inbox, selection, aging or quarantine code in
`src/`; any logging; any `conftest.py` or `tests/__init__.py`; any performance budget in the
ticket or PRD; any requirement covering inbox isolation, a non-finite `age_weight`, a failing
`str(exc)`, `BaseException`, or re-entrant calls (raised above as `[ADDS SCOPE]` or risks).

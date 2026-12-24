# Tasks: workspace-controller

Format: `- [ ] T<n> (R-ids) <verb phrase> — tests: <file>::<name>; files: <paths>; est_loc: <n> (tests / source)`
T1 is the tracer bullet: the thinnest end-to-end path, with a test proving the layers connect.

`max_task_loc` = 300 (`docs/pipeline/pipeline.json`). Every task is under it. Test tasks and
implementation tasks alternate. A test task has no source and an implementation task has no
tests, so test:source is computed per pair. Every pair is at or under 2. Interfaces, data flow,
test names and case ids are in `spec.md`. There is no `data-model.md`, because no entity,
schema, or persisted structure changes (`spec.md`, header).

The feature touches one layer, `positronic_mind.workspace`, on top of the shipped store: a new
`controller.py`, re-exports in `__init__.py`, and fake modules in the tests. The tracer path runs
from a `Store` the caller builds (clock and schemas), through controller registration into
`Store.register_module`, a feeder write, `tick()`, competition, delivery to every inbox,
selection, a fake module's call with its drained inbox, and its returned writes applied through
`Store.write`, to `store.record` and the package-level import. Later tasks widen it: constructor
validation and the competition rules, then selection and aging, then the inbox bound and
re-registration, then failure capture and quarantine.

Test conventions: one flat file `tests/test_workspace_controller.py`, one table-driven test per
behavior with `parametrize` ids (`tests/test_workspace_store.py:194-199`). Each test builds its
own `Store(clock=itertools.count(1.0).__next__)`, registers the schemas its fakes write
(`prd.md:96-101`), and its own `Controller`. Fake modules are plain callables (closures that log
calls and return a fixed list of `(path, POST, payload)` triples). Inputs are fed between ticks by
a feeder module registered with the controller with `subscribes=[]`, so it never executes. There
is no `conftest.py`, and it is protected config.

- [x] T1 (R5, R6, R22-inherited, R29, R31, R32, R52, R53, R54) write the failing tracer-bullet test and extend the existing AST check to `controller.py` — tests: tests/test_workspace_controller.py::test_R5_R6_R22_R52_R53_R54_tracer_tick_delivers_executes_and_applies, tests/test_workspace_store.py::test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io[controller.py]; files: tests/test_workspace_controller.py, tests/test_workspace_store.py (line 124: add `"controller.py"` to the parametrize list, nothing else); est_loc: 55 (tests 55 / source 0)
  - Tracer, importing every name from `positronic_mind.workspace`:
    - Register schemas `in/task` and `out/result` with `[POST]`.
    - Through `Controller(store)`, register `feeder` (writes `in/task`, subscribes nothing),
      `worker` (writes `out/result`, subscribes `in/task`, returns two valid writes at salience
      1.0 then 0.2), and `watcher` (subscribes nothing).
    - `store.engine_write(ERROR_PATH, POST, ...)`, then the feeder writes 0.5 on `in/task`.
    - Tick 1. Assert:
      - all three inboxes received the 0.5 entry, and none holds an `ERROR_PATH` entry;
      - `worker` was called once with a `tuple` of `RecordEntry`;
      - its two writes are in `store.record` in order with `source == "worker"`;
      - `store.modules["worker"] == ModuleRegistration(...)`.
    - Tick 2 delivers the 1.0 entry, not the 0.5 one (R54).
  - It fails now because `Controller` is not exported from `positronic_mind.workspace`, and the
    AST case fails because `controller.py` does not exist. Both are the missing behavior (same
    situation as the store's T1, `docs/features/workspace-store/tasks.md` T1).
- [x] T2 (R5, R6, R22-inherited, R29, R31, R32, R52, R53, R54) implement the tracer path — files: src/positronic_mind/workspace/controller.py (create: docstring, `Write`, `Module`, `ModuleState`, `_Slot`, `Controller.__init__` storing the four parameters with their defaults, `register` for a new name, `tick` with the candidate snapshot, highest-raw-salience winner, delivery to every inbox, selection of modules with unread subscribed input up to the cap, drain, call, and write application, plus `state`), src/positronic_mind/workspace/__init__.py (re-export `Controller`, `Module`, `ModuleState`, `Write`); est_loc: 95 (tests 0 / source 95). T1+T2 test:source = 55/95 = 0.58
  - Smallest implementation that makes T1 pass. Leave out the following, which later tasks
    force: validation, won-set, tie-breaks, aging, inbox bound, re-registration semantics, and
    failure capture.
  - Reused / Searched lines for every created symbol: `spec.md` "Shape of the change".
- [x] T3 (R5, R10, R11, R20, R23, R25, R26, R36, R54, R55, R56) write failing tests for constructor validation and defaults, for the competition rules, and for per-inbox copies — tests: tests/test_workspace_controller.py::test_R10_R11_R20_R36_constructor_defaults_and_rejections, ::test_R5_R23_R25_R26_R54_competition, ::test_R55_each_inbox_gets_its_own_copy; files: tests/test_workspace_controller.py; est_loc: 80 (tests 80 / source 0)
  - Validation table: `cap_zero`, `age_weight_negative`, `age_weight_nan`,
    `age_weight_inf` (R56), `quarantine_after_negative`, `max_inbox_negative` → `RejectionError`. Defaults read through
    `inspect.signature(Controller).parameters` (3, 0.1, 3, 64).
  - Competition table: `highest_raw_wins`, `equal_salience_equal_time_record_order` (clock
    `lambda: 1.0`), `equal_salience_earlier_time_wins`, `winner_not_candidate_again`,
    `no_candidate_still_executes`, `write_during_tick_competes_next`.
  - R55: two modules receive a dict-content winner; the first mutates its copy; the second
    receives the original content.
  - Fails because T2 has no validation, no won-set (a won message wins again), and no
    timestamp/record-order tie-break.
- [x] T4 (R5, R10, R11, R20, R23, R25, R26, R36, R54, R55, R56) implement constructor validation (finite `age_weight`), the won-set, competition tie-breaks, the no-candidate path, and per-inbox copies — files: src/positronic_mind/workspace/controller.py; est_loc: 40 (tests 0 / source 40). T3+T4 test:source = 80/40 = 2.0
- [x] T5 (R7, R8, R9, R12, R13, R14, R23, R26, R33, R52) write failing tests for selection, aging and drain, and the first R13 scenarios — tests: tests/test_workspace_controller.py::test_R7_R8_R9_R12_R23_R33_selection, ::test_R14_R26_R52_aging_and_drain, ::test_R13_starvation_bound[cap1_two_hot_competitors], ::test_R13_starvation_bound[default_cap_eight_competitors], ::test_R13_starvation_bound[higher_message_while_waiting]; files: tests/test_workspace_controller.py; est_loc: 100 (tests 100 / source 0)
  - Selection table: `default_cap_three_of_eight`, `aged_rank_cap_two`,
    `unsubscribed_only_not_selected`, `aged_key_exact` (the tie method in `spec.md` R9),
    `age_weight_zero_unaged`, `tie_registration_order`.
  - Aging table: `executed_drained_and_reset` (two entries oldest first, unsubscribed included),
    `waiting_module_gains_one`, `no_candidate_unselected_age`.
  - R13: one shared scenario helper and an origin-tracking oracle per `spec.md` "R13 counting
    convention", with rows 1–3 only. Expected: rows 1 and 2 have M execute at tick 12 with
    `t − O = 10`.
  - Fails because T2 ranks without age, keeps no `ticks_unread`, and does not drain unsubscribed
    entries. Without aging, M in rows 1–2 never executes.
- [x] T6 (R7, R8, R9, R12, R13, R14, R23, R26, R33, R52) implement aged-salience selection, the selection tie-break, the drain-and-reset, end-of-tick aging, and the R14 invariant — files: src/positronic_mind/workspace/controller.py; est_loc: 50 (tests 0 / source 50). T5+T6 test:source = 100/50 = 2.0
- [x] T7 (R13, R14, R21, R23, R33, R35, R36, R52) write failing tests for the inbox bound, re-registration without quarantine, and R13 rows 4–5 — tests: tests/test_workspace_controller.py::test_R14_R33_R35_R36_inbox_bound, ::test_R21_R23_R52_reregistration, ::test_R13_starvation_bound[max_inbox_one_alternating], ::test_R13_starvation_bound[reregister_nonmatching_then_input]; files: tests/test_workspace_controller.py; est_loc: 70 (tests 70 / source 0)
  - Inbox table: `drops_oldest_unsubscribed_first`,
    `drops_oldest_subscribed_when_all_subscribed`, `only_subscribed_dropped_resets_age`,
    `zero_is_unbounded_200`. Every delivered message is still in `store.record`.
  - Re-registration table: `keeps_inbox_and_position_replaces_callable`,
    `ticks_unread_kept_when_input_remains`, `ticks_unread_zero_when_no_input_remains`,
    `engine_name_rejected` (`RejectionError`; `state("engine")` → `KeyError`).
  - Fails because T2–T6 have no bound and treat a second `register` as unsupported.
- [x] T8 (R13, R14, R21, R23, R33, R35, R36, R52) implement the R35 drop rule and re-registration (replace the callable, keep the inbox and position, recompute `ticks_unread`) — files: src/positronic_mind/workspace/controller.py; est_loc: 35 (tests 0 / source 35). T7+T8 test:source = 70/35 = 2.0
- [x] T9 (R6, R13, R17, R18, R19, R20, R21, R22-inherited, R23, R30, R33, R53, R57) write failing tests for failure capture, quarantine, R13 row 6, and replay determinism — tests: tests/test_workspace_controller.py::test_R17_R53_module_failures, ::test_R6_R18_R19_R20_R21_R33_quarantine, ::test_R13_starvation_bound[quarantined_gains_input_then_reregistered], ::test_R30_replay_is_identical; files: tests/test_workspace_controller.py; est_loc: 110 (tests 110 / source 0)
  - Failure table (three selected modules, the middle one fails): `raises_value_error`,
    `returns_none`, `returns_two_tuple`, `generator_raises_after_one`,
    `undeclared_path_mid_sequence`, `store_write_type_error`, `unprintable_exception` (R57).
    Each case asserts:
    - the exact `workspace/error` content, `ENGINE_SOURCE`, confidence 1.0, and salience 0.0;
    - which writes were applied;
    - that the third module ran and `tick()` returned;
    - that `consecutive_failures` rose by one and no inbox holds an `ERROR_PATH` entry.
  - Quarantine table: `consecutive_not_cumulative`, `quarantine_record`,
    `quarantined_still_receives_delivery`, `zero_disables`, `reregister_clears_quarantine`.
  - Replay: one scripted scenario with a failure, a quarantine, aging and a drop, run on two
    fresh stores. The records and the executed-name sequences are equal.
  - Fails because T2–T8 propagate module exceptions out of `tick()` and have no quarantine.
- [x] T10 (R6, R13, R17, R18, R19, R20, R21, R22-inherited, R23, R27, R28, R30, R33, R34, R53, R57) implement failure capture and the `workspace/error` record (with the `"<unprintable>"` fallback), consecutive-failure counting, quarantine and the `workspace/quarantine` record, quarantine exclusion from selection, and quarantine clearing on re-registration — files: src/positronic_mind/workspace/controller.py; est_loc: 55 (tests 0 / source 55). T9+T10 test:source = 110/55 = 2.0
  - After T10, run `python -m pytest -q`, `python -m ruff check src tests`, and `python -m mypy`.
    All three must exit 0 (R27, R28, R34).

Totals: tests 415, source 275, overall 1.51.

## Post-QA fix (H1, decisions.md gates 2026-12-23)

- [x] T11 (R55, R6, R35, R23) tests for H1, R1-2 and R1-3 — files: tests/test_workspace_controller.py
  - H1: a winner whose content is a list nested 700 levels (built with a loop) is delivered to every inbox and `tick()` returns; assert the store accepted the message before the tick; one-line comment on why 700 (deepcopy fails at that depth; the store accepts it on 3.11). No recursion-limit change.
  - R1-2: full inbox holding two unsubscribed messages; the older one is dropped.
  - R1-3: a module's two equal-salience unread messages with different timestamps; the selection tie against a second module turns on the earlier one.
  - Fails before T12 on H1 (RecursionError out of `tick()`). R1-2 and R1-3 may pass against current code; they close coverage gaps.
- [x] T12 (R55, R6) replace `copy.deepcopy(winner)` with a per-inbox JSON round trip of the content (`json.dumps` once per tick, `json.loads` per inbox) — files: src/positronic_mind/workspace/controller.py

## Post-PR fix (H2, decisions.md gate 2026-12-23T22:09:56Z)

- [x] T13 (R55) tests for H2, both directions, failing on the current code — files: tests/test_workspace_controller.py
  - Snapshot to inbox: with `max_modules_per_tick = 1` and a module left waiting, change the content of its `state()` snapshot, then tick; the module receives the original content.
  - Inbox to snapshot: take a snapshot, then let the module change its input when it runs; the earlier snapshot is unchanged.
- [x] T14 (R55) in `Controller.state()`, give each snapshot entry its own content via a JSON round trip, as the H1 fix does; no `copy.deepcopy`; a small shared helper is allowed, but delivery keeps one `json.dumps` per tick; nothing else changes — files: src/positronic_mind/workspace/controller.py

## Follow-ups (minors/nits from review, deferred defects)

- R1-2 (minor, R35; moved to T11): add an inbox-bound case with two unsubscribed messages in a full inbox and assert the older one is dropped (review-log round 1).
- R1-3 (minor, R23; moved to T11): add a selection case where a module's two equal-salience unread messages have different timestamps and the tie against a second module turns on the earlier one (review-log round 1).
- R4-1 (minor, R55; review round 4): the H2 test uses flat content (`{"k": "v"}`), so a `state()` that copied only the top-level dict would pass; add a nested-content case to the H2 test. The shipped code copies the full content.
- R1-4 (nit, R28): reviewer judged `# noqa: BLE001` at controller.py:106,123 inert; ruff run with the repo's settings on a noqa-free copy flags BLE001, so the comments are kept pending a decision.

## Test disputes

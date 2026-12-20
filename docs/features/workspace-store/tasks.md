# Tasks: workspace-store

Format: `- [ ] T<n> (R-ids) <verb phrase> — tests: <file>::<name>; files: <paths>; est_loc: <n> (tests / source)`
T1 is the tracer bullet: the thinnest end-to-end path, with a test proving the layers connect.

`max_task_loc` = 300 (`docs/pipeline/pipeline.json`). Every task is under it. Test and
implementation tasks alternate. test:source is computed per pair, because a test task has no
source and an implementation task has no tests. The spec is `spec.md` (interfaces, data flow,
test names) and the data model is `data-model.md`. Written against `prd.md` blob
`fb47236b783038b75b9c4ce088cc1c5f5a6eae92`. The T1–T7 order was confirmed at the task-list gate,
conditional on this revision (`decisions.md`, "## Gate: handoff, task list — superseding
answer").

The feature touches one layer, `positronic_mind.workspace`: a new `store.py` plus the
re-export in `__init__.py`. The tracer path through it runs from constructing the store,
through schema registration, module registration and a module write, to the message as composed
by the store, the record read, and the package-level import. Later tasks widen that path:
write rejection with strict-JSON content and the encoded-string storage of R51, then the reserved
paths, the engine and the registration rules, then the repo gates.

Every test is in `tests/test_workspace_store.py`, a single flat file (convention:
`tests/test_package.py:1-5`). Each test builds its own `Store` and counter clock inline (no
`conftest.py` exists, and it is protected config). Tests compare against `ENGINE_SOURCE`,
`ERROR_PATH`, `QUARANTINE_PATH` and `POST`. Every rejection case asserts the record is unchanged
and the clock was not advanced: the next accepted write gets the next counter value.

- [x] T1 (R1, R2, R4, R15, R16, R24, R29, R30, R31, R32, R40, R44) write the failing tracer-bullet test and the module-wide property tests — tests: tests/test_workspace_store.py::test_R1_R2_R4_R15_R40_R44_R46_tracer_module_write_reaches_record, ::test_R24_boundaries_accepted, ::test_R40_default_clock_is_system_time, ::test_R40_R44_write_signatures_take_no_source_or_timestamp, ::test_R16_R32_store_creates_no_files, ::test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io; files: tests/test_workspace_store.py; est_loc: 105 (tests 105 / source 0)
  - Tracer: `from positronic_mind.workspace import Store, Message, ...`. Then
    `Store(clock=counter)`, `register_schema("perception/language", [POST])`,
    `register_module("perception", writes=["perception/language"], subscribes=["memory/working"])`,
    then `write("perception", "perception/language", POST, {"content": {"text": "hi"},
    "confidence": 0.5, "salience": 0.7})`. Assert:
    - `record` has one `RecordEntry` with path `perception/language`;
    - the message fields are exactly the five, in order, and `ticks_unread` is absent;
    - `source == "perception"`, `timestamp == 1.0`, and `content == {"text": "hi"}`;
    - setting a message attribute raises `FrozenInstanceError`;
    - `modules["perception"]` reads back both declared path sets.
  - The property tests are written here because once T2 lands they can no longer fail first. They
    are:
    - R16/R32: no files created;
    - an AST check: stdlib-only imports, no I/O, no concurrency, no `random`/`uuid`, no `open`, no
      `async def`;
    - the default clock;
    - the write signatures;
    - R24 boundaries.

    They fail now because `positronic_mind.workspace.store` does not exist.
- [x] T2 (R1, R2, R4, R15, R16, R29, R30, R31, R32, R40, R44) implement the tracer: the accept path only — files: src/positronic_mind/workspace/store.py (create: constants, `Clock`, `RejectionError`, `Message`, `RecordEntry`, `ModuleRegistration`, `Store.__init__`/`register_schema`/`register_module`/`write`/`schemas`/`modules`/`record`, plus `engine_write` with its spec signature as a stub that raises `RejectionError` on every call until T6, so T1's `[engine_write]` signature case passes; added by the orchestrator at T1, see note under Test disputes), src/positronic_mind/workspace/__init__.py (re-exports and `__all__` under the existing docstring); est_loc: 90 (tests 0 / source 90). T1+T2 test:source = 105/90 = 1.17
  - The implementation is the smallest one that makes T1 pass. `write` composes and appends with
    no validation beyond what T1 forces. Holding a decoded `Message` internally is acceptable
    here; T4 replaces it with `_StoredEntry` (R51).
  - Reused / Searched lines for every created symbol are in `spec.md` ("Shape of the change").
- [x] T3 (R2, R3, R24, R37, R42, R43, R46, R47, R50, R51) write failing tests for module-write rejection, int conversion, strict-JSON content at any depth, reader immutability, re-registration and register-then-write — tests: tests/test_workspace_store.py::test_R2_R3_R24_R37_R43_R47_R50_rejected_writes, ::test_R24_int_converted_to_float, ::test_R50_R51_content_is_strict_json_copy, ::test_R43_R50_deep_content_recorded_or_rejected, ::test_R51_record_content_immutable_to_readers, ::test_R42_reregistration_replaces_declarations, ::test_R46_register_schema_then_write_accepted; files: tests/test_workspace_store.py; est_loc: 160 (tests 160 / source 0)
  - Rejection table, parametrized by case id. Each case asserts `pytest.raises(RejectionError)`,
    an unchanged `record`, and a clock that was not advanced. Cases:
    - payload: `payload_has_source`, `payload_has_timestamp`, `payload_extra_key`,
      `payload_missing_salience`, `payload_not_mapping`;
    - action: `action_not_declared` (`amend` on a `{post}` path), `action_declared_but_not_post`
      (path registered with `{"post", "amend"}`, `amend` write rejected; R47 Phase 0);
    - schema and declaration: `no_schema_for_declared_path`, `undeclared_path_with_schema`
      (`cognition/plan`), `unregistered_module`;
    - range and type: `salience_1_4`, `confidence_neg_0_1`, `salience_nan`, `salience_true`,
      `confidence_false`, `salience_str` (`"0.5"`), `salience_int_out_of_range` (`2`);
    - content: `content_object`, `content_set`, `content_nan`, `content_inf`, `content_int_key`
      (`{1: "a"}`), `content_nested_int_key` (`{"a": [{2: "b"}]}`), `content_bool_key`
      (`{True: 1}`).
  - Int conversion: `salience=1, confidence=0` is accepted and recorded as `1.0`/`0.0`, with
    `type(...) is float` (R24).
  - Strict-JSON copy: a dict of str/numbers/lists is accepted and equal; `(1, 2)` is recorded as
    `[1, 2]`; a caller mutating its dict after the write leaves the record unchanged.
  - Deep content: parametrized over a 5,000-deep `list` and a 5,000-deep `dict`, both built with a
    loop.
    - The write either succeeds or raises `RejectionError`; any other exception fails the test.
    - On success, the record grows by one and the read-back `content` is verified by an iterative
      depth count. Do not use `==`, which recurses.
    - On rejection, the record is unchanged and the clock was not advanced.
    - Probed on 3.14.5: both are accepted. Neither outcome is asserted, because 3.11 is unprobed.
  - Reader immutability: read the content from `record`, mutate it (add a key, append to a nested
    list), and a fresh `record` read returns the original.
- [x] T4 (R2, R3, R24, R37, R42, R43, R47, R50, R51) implement module-write validation, int conversion, strict-JSON content and encoded-string storage — files: src/positronic_mind/workspace/store.py. Changes:
  - `Store.write` checks 4.1–4.5 from `spec.md` Data flow;
  - `_check_action`, with `action != POST` first;
  - `_validate_payload`: bool first, then the number type, then the range on the raw value, then
    `float()`;
  - `dumps`, the iterative `_check_str_keys` with an explicit stack, and a write-time `loads`, all
    in one `try` that converts `TypeError`, `ValueError` and `RecursionError` to `RejectionError`;
  - `_StoredEntry` with `content_json`, plus `_decode`, and `record` decoding fresh on every read;
  - the clock called only after every check.

  est_loc: 85 (tests 0 / source 85). T3+T4 test:source = 160/85 = 1.88
  - `_check_action`, `_validate_payload` and `_decode` are each used again in T6. Extracting them
    here is the "two tasks need it" case in `rules/scope.md`.
- [x] T5 (R15, R22, R30, R38, R39, R41, R43, R44, R46, R47, R48, R49, R51) write failing tests for reserved paths, the engine entry point, the candidate view (including reader immutability), schema and module registration rules, and replay — tests: tests/test_workspace_store.py::test_R38_R47_reserved_paths_preregistered_with_post, ::test_R39_R44_R49_engine_write_recorded_with_engine_source, ::test_R15_R22_R41_reserved_writes_recorded_not_candidates, ::test_R41_R51_candidate_content_immutable_to_readers, ::test_R38_R39_R43_R46_R48_R49_engine_and_registration_rejections, ::test_R30_R40_replay_with_separate_clocks_is_identical; files: tests/test_workspace_store.py; est_loc: 100 (tests 100 / source 0)
  - Rejection table cases:
    - writes: `module_declared_reserved_path`, `engine_non_reserved_path`, `engine_bad_action`
      (`amend` on `ERROR_PATH`; R47), `engine_content_not_strict_json`;
    - registrations: `register_schema_error_path`, `register_schema_quarantine_path`,
      `register_schema_twice` (the first action set is kept), `register_module_engine_name`
      (`modules` unchanged).
  - Candidate immutability: mutate the content read from `candidates`; fresh `candidates` and
    `record` reads both return the original.
  - Replay: module writes, one engine write and one rejected write, run into two stores, each with
    its own counter clock. Assert equal `record` and equal `candidates`.
  - R41: read `candidates` twice and get equal single-candidate tuples. No public `Store` name
    contains remove/pop/discard/clear/delete.
- [x] T6 (R15, R22, R30, R38, R39, R41, R43, R44, R46, R47, R48, R49, R51) implement reserved paths, `engine_write`, `candidates`, and registration rejections — files: src/positronic_mind/workspace/store.py. Changes:
  - constructor pre-registration;
  - write check 4.1;
  - `engine_write`, which reuses `_check_action` and `_validate_payload`;
  - `candidates`, which reuses `_decode`;
  - `register_schema` rejection of reserved and duplicate paths;
  - `register_module` rejection of the engine name.

  est_loc: 50 (tests 0 / source 50). T5+T6 test:source = 100/50 = 2.0
- [x] T7 (R27, R28, R34) run the repo gates on the finished feature — tests: `python -m pytest -q` (full suite, `dev` extra only), `python -m mypy`, `python -m ruff check src tests`; files: none expected (fix any finding in src/positronic_mind/workspace/store.py only); est_loc: 0 (tests 0 / source ≤10)

R-id coverage: R1–R4, R15, R16, R22, R24, R27–R32, R34, R37–R44 and R46–R51 each appear in at
least one test task or in T7. R45 is removed (`prd.md:64`) and is not planned.

## Follow-ups (minors/nits from review, deferred defects)

From code review round 1 (`review-log.md`); full text there.

- R1-3 (minor, R50): the `RecursionError` catch at `store.py:154` is unexercised on 3.14.5; a
  case at a depth every interpreter rejects (e.g. dict 100,000 deep) would cover it.
- R1-4 (minor, R50): the tuple arm of `_check_str_keys` and the write-time `json.loads` are
  unguarded by tests; a `content_tuple_int_key` rejection case would cover the first.
- R1-5 (minor, R46): the reserved-path check in `register_schema` (`store.py:63-64`) is
  unobservable because the duplicate check rejects reserved paths anyway. Readability only.
- R1-6 (minor, R43): an unhashable `path` or `module` raises `TypeError`, not `RejectionError`.
  Arguments are typed `str`; operator's call whether R43 covers argument-type errors.
- R1-7 (minor): test:source lines 2.2:1, above the 2:1 guideline; mostly table rows.
- R1-8 (minor): `tasks/lessons.md` is outside the ticket; keep it out of this feature's PR or keep
  by operator choice.

## Test disputes

(No dispute.) Note, 2026-12-19, at T1: the test-writer reported that
`test_R40_R44_write_signatures_take_no_source_or_timestamp[engine_write]` needs `Store.engine_write`
to exist, which T2's file list did not include, so the full suite could not go green at T2. The
orchestrator added an `engine_write` stub (spec signature, raises `RejectionError` until T6) to T2
rather than leave a red test across tasks. T6 replaces the stub with the real entry point.

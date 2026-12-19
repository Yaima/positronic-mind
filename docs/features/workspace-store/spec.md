# Spec: workspace-store

PRD: `prd.md` (R-ids below). This spec was written against `prd.md` at blob
`fb47236b783038b75b9c4ce088cc1c5f5a6eae92`, which includes the task-list gate's superseding
answer (`decisions.md`, "## Gate: handoff, task list — superseding answer", 2026-12-19T18:40:43Z):
R24 accepts `int`, R47 rejects any action other than `post`, R50 gains the deep-nesting clause,
and R51 is new. Decisions: `decisions.md`.

Patterns followed (the repo has only these; the layers it lacks are named, not invented):

| layer | example followed | notes |
|---|---|---|
| package source | `src/positronic_mind/workspace/__init__.py:1` (module docstring on every package) | the new module file opens with a docstring too |
| public constant | `src/positronic_mind/__init__.py:3` (`__version__ = "0.0.1"`, module-level constant) | `ENGINE_SOURCE`, `ERROR_PATH`, `QUARANTINE_PATH`, `RESERVED_PATHS`, `POST` follow it |
| tests | `tests/test_package.py:1-5` (flat `tests/`, `import positronic_mind`, `def test_*() -> None`) | one new flat file, names carry the R-id (`docs/pipeline/rules/tdd.md`) |
| handlers / services / repositories / migrations | none exist (`grep -rn -E 'class \|dataclass\|Exception\|logging\|import ' src tests --include='*.py'` → only `tests/test_package.py:1`) | this feature sets the first class, exception and dataclass conventions (`docs/pipeline/CODEBASE.md`, "Error handling, logging, DI, validation, and auth patterns: none exist yet") |
| fixtures | none (`ls conftest.py tests/conftest.py` → not found) | tests build their own `Store` and counter clock inline; `conftest.py` is protected config (`pipeline.json` `protected_config_globs`) |

## Shape of the change

Two files under `src/`, one new test file:

- **create** `src/positronic_mind/workspace/store.py`: the whole store.
- **change** `src/positronic_mind/workspace/__init__.py`: keep the docstring, re-export the public
  names so the controller (feature 2) and future modules import from `positronic_mind.workspace`.
- **create** `tests/test_workspace_store.py`: every test in this feature.

Reuse, one line per created item. Every one shares the same search:
`Searched: grep -rn -iE 'salience|candidate|registry|register|schema|record|clock|timestamp|payload|store|message|json' src tests --include='*.py'`
→ exit 1; nothing reusable because the workspace package is one docstring
(`src/positronic_mind/workspace/__init__.py:1`) and the repo defines no class anywhere.

| created | reuse line |
|---|---|
| `store.py` (module) | Searched: pattern above; nothing reusable, the package has no module files. |
| `RejectionError` | Searched: pattern above plus `Exception` → no exception class in `src/`. |
| `Message` | Searched: pattern above; no message type exists. |
| `RecordEntry` | Searched: pattern above; no record type exists. |
| `_StoredEntry` (private) | Reused: nothing. `RecordEntry` holds decoded `content`, and R51 needs the stored form to hold the encoded string, so the two cannot be one type without typing `content` as a string for readers. |
| `ModuleRegistration` | Searched: pattern above plus `register` → none. |
| `Store` | Searched: pattern above plus `store` → none. |
| `_check_str_keys` (private helper) | Searched: `json` → none in `src`; stdlib `json` has no option that rejects non-`str` keys (verified: `json.dumps({1: 'a'})` → `{"1": "a"}`), so a walk is needed. It is iterative with an explicit stack, per the task-list gate. |
| `tests/test_workspace_store.py` | Searched: `ls tests/` → only `test_package.py`, which tests `__version__`; it has nothing to extend. |

No existing code is moved. `src/positronic_mind/workspace/__init__.py:1` keeps its docstring and
gains imports below it.

## Public interface (`positronic_mind.workspace`)

```python
# src/positronic_mind/workspace/store.py
Clock = Callable[[], float]

ERROR_PATH: Final = "workspace/error"
QUARANTINE_PATH: Final = "workspace/quarantine"
RESERVED_PATHS: Final = frozenset({ERROR_PATH, QUARANTINE_PATH})
ENGINE_SOURCE: Final = "engine"          # R49; confirmed at the task-list gate
POST: Final = "post"                     # R47; the only action a Phase 0 write may carry
PAYLOAD_FIELDS: Final = frozenset({"content", "confidence", "salience"})

class RejectionError(Exception): ...     # R43: the one rejection type

@dataclass(frozen=True, slots=True)
class Message:                           # R4: exactly these five fields
    source: str
    content: object                      # decoded strict-JSON value, fresh on every read (R51)
    confidence: float                    # always a float; an int input is converted (R24)
    salience: float
    timestamp: float

@dataclass(frozen=True, slots=True)
class RecordEntry:                       # one element of a record/candidate read
    path: str
    message: Message

@dataclass(frozen=True, slots=True)
class ModuleRegistration:                # R1
    writes: frozenset[str]
    subscribes: frozenset[str]

class Store:
    def __init__(self, clock: Clock = time.time) -> None: ...
    def register_schema(self, path: str, actions: Iterable[str]) -> None: ...        # R46, R47, R48
    def register_module(
        self, name: str, writes: Iterable[str], subscribes: Iterable[str]
    ) -> None: ...                                                                    # R1, R42, R49
    def write(
        self, module: str, path: str, action: str, payload: Mapping[str, object]
    ) -> None: ...                                                                    # R2, R3, R24, R37, R38, R47, R50
    def engine_write(
        self, path: str, action: str, payload: Mapping[str, object]
    ) -> None: ...                                                                    # R39, R47, R50
    @property
    def schemas(self) -> Mapping[str, frozenset[str]]: ...       # read-only proxy, path -> actions
    @property
    def modules(self) -> Mapping[str, ModuleRegistration]: ...   # read-only proxy, registration order
    @property
    def record(self) -> tuple[RecordEntry, ...]: ...             # R15, R16, R51: decodes fresh copies
    @property
    def candidates(self) -> tuple[RecordEntry, ...]: ...         # R22, R41, R51: decodes fresh copies
```

Private storage (not exported):

```python
@dataclass(frozen=True, slots=True)
class _StoredEntry:
    path: str
    source: str
    content_json: str                    # json.dumps(content, allow_nan=False), R51
    confidence: float
    salience: float
    timestamp: float
```

Neither write entry point takes `source` or `timestamp` (R40, R44). Both writes return `None`.
Success is signalled by not raising, and every rejection raises `RejectionError` (R43). Every
`RejectionError` message names the cause, for example `"undeclared path 'cognition/plan' for
module 'perception'"`. The text is for debugging and tests do not assert on it.

`__init__.py` re-exports: `Store`, `Message`, `RecordEntry`, `ModuleRegistration`,
`RejectionError`, `Clock`, `ENGINE_SOURCE`, `ERROR_PATH`, `QUARANTINE_PATH`, `RESERVED_PATHS`,
`POST`, with `__all__`.

## Data flow

Module write, end to end:

1. The holder constructs `Store(clock)`. The constructor pre-registers `ERROR_PATH` and
   `QUARANTINE_PATH` with actions `frozenset({POST})` (R38, R47). No clock call happens yet.
2. The holder calls `register_schema("perception/language", [POST])`. The store rejects a reserved
   path (R46) or an already-registered path (R48). Otherwise it stores `path -> frozenset(actions)`.
   The declared action set is not restricted to `{POST}` (see Risks).
3. The holder calls `register_module("perception", writes=[...], subscribes=[...])`. The store
   rejects `name == ENGINE_SOURCE` (R49). Otherwise it sets `modules[name] =
   ModuleRegistration(frozenset(writes), frozenset(subscribes))`, replacing any earlier entry
   (R1, R42).
4. A module calls `write("perception", path, action, payload)`. The store checks, in order, and
   raises `RejectionError` at the first failure:
   1. `path in RESERVED_PATHS` → reject (R38, whatever the module declared).
   2. `module` not registered, or `path not in modules[module].writes` → reject (R37).
   3. `path not in schemas` → reject (R3).
   4. The action check, shared with the engine path (`_check_action`): `action != POST` → reject
      (R47, Phase 0). Then `action not in schemas[path]` → reject (R47, R2).
   5. The payload check, shared with the engine path (`_validate_payload`). It returns
      `(content_json, confidence, salience)`:
      - `payload` is not a `Mapping`, or `set(payload) != PAYLOAD_FIELDS` → reject (R2, R50).
        This covers a `source`/`timestamp` key, an extra key, and a missing key.
      - For each of `confidence` and `salience`, checked in this order (R24):
        - `isinstance(x, bool)` → reject.
        - not `isinstance(x, (int, float))` → reject.
        - not `0 <= x <= 1` → reject. The check runs before conversion, so a huge `int` cannot
          overflow `float()`, and `nan` fails the comparison.
        - Otherwise the value is `float(x)`.
      - Content (R50, R51), all inside one `try` that turns `TypeError`, `ValueError` and
        `RecursionError` into `RejectionError` with `from`:
        - `content_json = json.dumps(content, allow_nan=False)` rejects unserializable objects,
          sets, `nan`, `inf`, circular references and over-deep nesting.
        - `_check_str_keys(content)` is an **iterative** walk with an explicit `list` stack, no
          recursion. It pushes `dict` values and `list`/`tuple` items, and rejects the first
          `dict` key that is not a `str` at any depth. It runs after `dumps` succeeds, so it
          cannot meet a cycle.
        - `json.loads(content_json)` runs once and its result is discarded. This proves the
          accepted string decodes, so every later read can decode it (see Risks for the one
          caveat).
5. Only after every check passes, the store calls `clock()` exactly once to get the `timestamp`
   (R40). It then appends `_StoredEntry(path, source=module, content_json, confidence, salience,
   timestamp)` to its internal list (R15, R44, R51).
6. Readers call `store.record`. It returns a new tuple, in write order, of
   `RecordEntry(path, Message(source, json.loads(content_json), confidence, salience,
   timestamp))`. Every read decodes a fresh `content`, so a reader mutating it changes nothing the
   store holds (R51), and tuples written by the caller come back as lists (R50). `store.candidates`
   does the same, restricted to entries whose `path not in RESERVED_PATHS` (R22, R41). Both use
   one private `_decode(entry) -> RecordEntry`.

The engine write uses the same steps 4.4–6. Steps 4.1–4.3 are replaced by: `path not in
RESERVED_PATHS` → reject (R39). The `action != POST` rejection therefore applies to both entry
points (R47). `source` is `ENGINE_SOURCE` (R44, R49). The engine write does not check module
declarations (R39).

A rejected write never calls the clock and never appends anything. The record is therefore
unchanged by any rejection (R43 acceptance, "no message enters the record").

## Per requirement

Line references are to `prd.md`. Test names are in `tests/test_workspace_store.py`.

### R1 (`prd.md:46`): module registration with retained declarations
- Approach: `register_module` stores a `ModuleRegistration` in an insertion-ordered dict. The
  `modules` property returns `types.MappingProxyType` over that dict, so callers can read it but
  not mutate it.
- Files: `store.py` (`Store.register_module`, `Store.modules`, `ModuleRegistration`).
- Interface: `register_module(name: str, writes: Iterable[str], subscribes: Iterable[str]) -> None`.
  Declared paths are not validated against schemas, because R46 allows a schema to be registered
  later.
- Tests: `test_R1_R2_R4_R15_R40_R44_R46_tracer_module_write_reaches_record`, which asserts
  `store.modules["perception"].writes == frozenset({"perception/language"})` and the same for
  `subscribes`.

### R2 (`prd.md:47`): `(path, action, payload)` validated against the path's schema
- Approach: data-flow steps 4.4 and 4.5.
- Files: `store.py` (`Store.write`, `_check_action`, `_validate_payload`).
- Tests: tracer (accept path); `test_R2_R3_R24_R37_R43_R47_R50_rejected_writes`, a table-driven
  test with cases `payload_has_source`, `payload_has_timestamp`, `payload_extra_key`,
  `payload_missing_salience`, `payload_not_mapping`, and `action_not_declared` (`amend` on a
  `{post}` path).

### R3 (`prd.md:48`): a write to a path with no schema is rejected
- Approach: step 4.3.
- Tests: rejection table case `no_schema_for_declared_path`; and
  `test_R46_register_schema_then_write_accepted`.

### R4 (`prd.md:49`): exactly five message fields
- Approach: `Message` is a frozen, slotted dataclass with the five fields. Slots mean no instance
  `__dict__`, so no sixth attribute can be attached. The private `_StoredEntry` is never handed to
  a reader.
- Tests: tracer asserts `[f.name for f in dataclasses.fields(Message)] == ["source", "content",
  "confidence", "salience", "timestamp"]`, that `"ticks_unread"` is absent, and that setting an
  attribute raises `dataclasses.FrozenInstanceError`.

### R15 (`prd.md:50`): every accepted message recorded, in order, reserved paths included
- Approach: a single `list[_StoredEntry]` appended on every accepted write from both entry points.
- Tests: tracer (one entry); `test_R15_R22_R41_reserved_writes_recorded_not_candidates`.

### R16 (`prd.md:51`): the record is in memory and queryable, nothing on disk
- Approach: the record is the list from R15. The store module has no file or OS imports and does
  not call `open`.
- Tests: `test_R16_R32_store_creates_no_files`;
  `test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io`.

### R22 (`prd.md:52`): reserved-path messages are record-only, never candidates
- Approach: `candidates` filters out entries whose `path in RESERVED_PATHS`.
- Tests: `test_R15_R22_R41_reserved_writes_recorded_not_candidates`.

### R24 (`prd.md:53`): numbers in `[0.0, 1.0]`; `int` converted to `float`; `bool` rejected
- Approach: data-flow step 4.5. A `bool` is rejected first, because `bool` is an `int` subclass.
  Any other type, including `str` and `None`, is rejected. The range check runs on the raw value,
  and conversion to `float` happens only after it passes. Recorded values are always `float`.
- Tests:
  - Rejection table cases `salience_1_4`, `confidence_neg_0_1`, `salience_nan`, `salience_true`,
    `confidence_false`, `salience_str` (`"0.5"`), `salience_int_out_of_range` (`2`).
  - `test_R24_boundaries_accepted` (`salience=0.0`, `confidence=1.0`; T1).
  - `test_R24_int_converted_to_float` (`salience=1`, `confidence=0` are recorded as `1.0` and
    `0.0` with `type(...) is float`; T3).

### R37 (`prd.md:54`): a write to an undeclared path is rejected
- Approach: step 4.2. An unregistered module has declared nothing, so its writes are rejected
  under the same cause.
- Tests: rejection table cases `undeclared_path_with_schema` (`cognition/plan`) and
  `unregistered_module`.

### R38 (`prd.md:55`): reserved paths pre-registered and closed to modules
- Approach: the constructor inserts `ERROR_PATH` and `QUARANTINE_PATH` with `frozenset({POST})`.
  They share the payload schema (R50), so nothing path-specific is registered. Step 4.1 rejects a
  module write to a reserved path before the declaration check.
- Tests: `test_R38_R47_reserved_paths_preregistered_with_post`; and
  `test_R38_R39_R43_R46_R48_R49_engine_and_registration_rejections`, case
  `module_declared_reserved_path`.

### R39 (`prd.md:56`): the engine-only entry point
- Approach: `engine_write`. It accepts only reserved paths and applies the action and payload
  checks but not the declaration check. "Engine-only" means "whoever holds the `Store` object".
- Tests: `test_R39_R44_R49_engine_write_recorded_with_engine_source`. Engine rejection cases:
  `engine_non_reserved_path`, `engine_bad_action` (`amend`), `engine_content_not_strict_json`.

### R40 (`prd.md:57`): store-set `timestamp` from an injected clock, default system clock
- Approach: the constructor parameter `clock: Clock = time.time`. The clock is called once per
  accepted write and never for a rejected one.
- Tests: tracer (counter clock, `timestamp == 1.0`); `test_R40_default_clock_is_system_time`;
  `test_R40_R44_write_signatures_take_no_source_or_timestamp`;
  `test_R30_R40_replay_with_separate_clocks_is_identical`. Every rejection table also asserts the
  clock was not advanced.

### R41 (`prd.md:58`): candidates are a derived, read-only view
- Approach: `candidates` is a property that rebuilds a tuple from the stored entries on every
  read. The store has no selection state and no removal method.
- Tests: `test_R15_R22_R41_reserved_writes_recorded_not_candidates` reads twice and gets equal
  single-candidate tuples. It also asserts that no public `Store` name contains
  remove/pop/discard/clear/delete.

### R42 (`prd.md:59`): re-registration replaces declarations
- Approach: assignment into the modules dict. The store holds no per-module state other than the
  `ModuleRegistration`, so replacing it is the whole of "clears any per-module state the store
  holds".
- Tests: `test_R42_reregistration_replaces_declarations`.

### R43 (`prd.md:66`): every rejection raises one exception type
- Approach: `RejectionError(Exception)` is the only type validation raises. `json` errors and
  `RecursionError` on the content path are re-raised as `RejectionError` with `from`.
- Tests: every rejection table uses `pytest.raises(RejectionError)` and asserts that `record` is
  unchanged and the clock was not advanced. The deep-nesting test asserts that no other exception
  type escapes.

### R44 (`prd.md:60`): store-set `source`
- Approach: `source=module` in `write`; `source=ENGINE_SOURCE` in `engine_write`.
- Tests: tracer; the engine-write test; the signature test.

### R46 (`prd.md:65`): schema registration by the holder, reserved paths not registrable
- Approach: `register_schema(path, actions)` rejects `path in RESERVED_PATHS` (R46), then
  `path in schemas` (R48).
- Tests: `test_R46_register_schema_then_write_accepted`; registration rejection cases
  `register_schema_error_path` and `register_schema_quarantine_path`.

### R47 (`prd.md:61`): declared action sets, and Phase 0 accepts only `post` on writes
- Approach: `schemas[path] = frozenset(actions)`. On writes, `_check_action` runs on both entry
  points and rejects `action != POST` before the membership check. As
  the gate interpretation states, registration is unchanged: `register_schema` accepts any declared
  action set, so a path may declare `{"post", "amend"}` but an `amend` write is still rejected.
- Tests:
  - Rejection table case `action_not_declared` (`amend` on `{post}`).
  - Rejection table case `action_declared_but_not_post`: the path is registered with
    `{"post", "amend"}` and an `amend` write is rejected.
  - Engine case `engine_bad_action`.
  - `test_R38_R47_reserved_paths_preregistered_with_post` asserts
    `schemas[ERROR_PATH] == schemas[QUARANTINE_PATH] == frozenset({"post"})`.

### R48 (`prd.md:62`): a path's schema is set once
- Approach: `register_schema` raises if `path in self._schemas`, and the existing entry is left
  unchanged.
- Tests: registration case `register_schema_twice`; module re-registration in the R42 test is
  still accepted.

### R49 (`prd.md:63`): reserved engine identifier
- Approach: `ENGINE_SOURCE = "engine"` (confirmed at the task-list gate). `register_module`
  rejects that name.
- Tests: the engine-write test; registration case `register_module_engine_name`.

### R50 (`prd.md:67`): shared payload schema, strict-JSON content, any depth → recorded or `RejectionError`
- Approach: data-flow step 4.5. The str-key walk is iterative with an explicit stack.
  `RecursionError` from `json.dumps`/`json.loads` becomes `RejectionError`. The write-time
  `json.loads` guarantees that whatever is accepted decodes.
  - Probe on the venv (Python 3.14.5, recursion limit 1000): lists and dicts nested 5,000 deep
    pass both `dumps` and `loads`. A dict nested 100,000 deep raises `RecursionError` in `dumps`.
  - CI pins 3.11 (`pyproject.toml:26`), where no interpreter was available to probe. The C
    encoder's depth limit may differ there, which is exactly why the test accepts either outcome.
- Files: `store.py` (`_validate_payload`, `_check_str_keys`).
- Tests:
  - Rejection table cases `content_object`, `content_set`, `content_nan`, `content_inf`,
    `content_int_key` (`{1: "a"}`), `content_nested_int_key` (`{"a": [{2: "b"}]}`),
    `content_bool_key` (`{True: 1}`).
  - `test_R50_R51_content_is_strict_json_copy`: a dict of str/numbers/lists is accepted and
    equal; `(1, 2)` is recorded as `[1, 2]`; a caller mutating its dict after the write leaves the
    record unchanged.
  - `test_R43_R50_deep_content_recorded_or_rejected`, parametrized over a 5,000-deep `list` and a
    5,000-deep `dict`, each built with a loop:
    - the write either succeeds or raises `RejectionError`, and any other exception fails the
      test;
    - on success, the record grows by one and its `content` is checked by an iterative depth
      count, not by `==`, which recurses and could itself raise `RecursionError`;
    - on rejection, the record is unchanged and the clock was not advanced.
  - Engine case `engine_content_not_strict_json`.

### R51 (`prd.md:68`): recorded content is immutable to readers
- Approach: `_StoredEntry.content_json` holds the encoded string. `record` and `candidates` decode
  a fresh `content` on every read (data-flow step 6). `Message` is frozen, so its other fields
  cannot be reassigned either.
- Files: `store.py` (`_StoredEntry`, `_decode`, `Store.record`, `Store.candidates`).
- Tests:
  - `test_R51_record_content_immutable_to_readers` (T3): write a dict, read it from `record`,
    mutate it (add a key, append to a nested list), and a fresh `record` read returns the original.
  - `test_R41_R51_candidate_content_immutable_to_readers` (T5): mutate the content read from
    `candidates`; fresh `candidates` and `record` reads both return the original.

### R27 (`prd.md:93`): mypy strict
- Approach: everything is annotated. `content: object` (not `Any`). `json.loads` returns `Any`,
  which is assigned to `object`.
- Tests: `python -m mypy` exits 0 (T7).

### R28 (`prd.md:94`): ruff
- Tests: `python -m ruff check src tests` exits 0 (T7).

### R29 (`prd.md:95`): no runtime dependency, stdlib only
- Approach: imports are `json`, `time`, `types`, `dataclasses`, `collections.abc`, `typing`.
- Tests: `test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io` parses `store.py` with `ast`
  and checks three things:
  - every imported top-level module is in `sys.stdlib_module_names`;
  - none of `random`, `uuid`, `threading`, `asyncio`, `concurrent`, `multiprocessing`, `os`,
    `pathlib`, `io`, `shutil`, `tempfile`, `sqlite3` is imported;
  - there is no call to `open` and no `async def`.

### R30 (`prd.md:96`): deterministic
- Approach: no randomness, no ambient time except the injected clock. Order comes from the list
  and the insertion-ordered dict. Frozensets are used only for membership tests. `json.dumps` with
  default arguments preserves dict insertion order, so equal input sequences give equal strings.
- Tests: `test_R30_R40_replay_with_separate_clocks_is_identical` (module writes, an engine write
  and a rejected write into two stores with their own counter clocks; equal `record` and
  `candidates`); the AST test.

### R31 (`prd.md:97`): synchronous and single-threaded
- Tests: the AST test.

### R32 (`prd.md:98`): no instance data
- Tests: `test_R16_R32_store_creates_no_files` and the AST test.

### R34 (`prd.md:99`): provable with fake modules only
- Tests: `python -m pytest -q` exits 0 with only the `dev` extra (T7).

### R45 (`prd.md:64`): removed; not planned.

## Failure modes

| failure | behavior | R-id |
|---|---|---|
| Module writes a reserved path | `RejectionError`; record unchanged; clock not called | R38, R43 |
| Module writes a path it did not declare, or module not registered | `RejectionError` | R37, R43 |
| Path has no schema | `RejectionError` | R3, R43 |
| Action is not `post` (either entry point), or not in the path's action set | `RejectionError` | R47, R2, R43 |
| Payload not a mapping, or key set ≠ `{content, confidence, salience}` | `RejectionError` | R2, R50, R43 |
| `confidence`/`salience` is a `bool`, a non-number, out of `[0, 1]`, or `nan` | `RejectionError` | R24, R43 |
| `confidence`/`salience` is an in-range `int` | accepted, recorded as `float` | R24 |
| `content` unserializable, a set, `nan`/`inf`, circular, or with a non-`str` key at any depth | `RejectionError`, chained from the `json` error where there is one | R50, R43 |
| `content` nested deeper than `json` can encode or decode on this interpreter | `RecursionError` caught → `RejectionError`; record unchanged | R50, R43 |
| Reader mutates `content` taken from `record` or `candidates` | the store is unaffected; the next read decodes a fresh copy | R51 |
| Caller mutates its own `content` object after a write | the record is unaffected; only the encoded string is held | R50, R51 |
| Engine writes a non-reserved path | `RejectionError` | R39, R43 |
| Schema registered for a reserved path, or twice for one path | `RejectionError`; existing schema kept | R46, R48, R43 |
| Module registered under `ENGINE_SOURCE` | `RejectionError`; `modules` unchanged | R49, R43 |
| Injected clock raises | the exception propagates unchanged and nothing is appended (accepted at the task-list gate) | R40 |
| Process exits | the record is lost (accepted consequence, PRD note on R16) | R16 |

## Security

- Authorization: none in code ("Data and permissions" in the PRD). The holder of the `Store` is
  the engine (R39). A module names itself when calling `write`, so it can pass another module's
  name. This is **recorded as a known gap** at the task-list gate, accepted for Phase 0, and
  deferred to a later authorization feature (`decisions.md`, "Known gap: module identity is
  caller-asserted"). R49 and R38 still block posting as the engine and writing reserved paths.
- Input validation: all of it happens in the four `Store` mutators, before any state changes.
  The store holds only strings and floats it produced itself, so no caller object reference
  enters or leaves the store (R50, R51). The str-key walk is iterative, so hostile nesting cannot
  overflow the stack through it, and `json`'s own depth limit is converted to `RejectionError`.

## Observability

- No logs, metrics or traces are added. The repo has no logging convention
  (`grep -rn logging src tests --include='*.py'` → none), and the record itself is the why-trace
  (`ticket.md:33-34`). Adding logging would be behavior with no R-id (`rules/scope.md:15`).
- Each `RejectionError` carries a message naming the cause, the path, and the module where there
  is one. On the content path it is chained (`from`) to the original `json` or `RecursionError`.

## Risks and rejected alternatives

| risk or alternative | decision | reason |
|---|---|---|
| R24's int handling, R47's post-only clause, R50's depth clause and R51 were added at the task-list gate, with no analyst pass (`decisions.md`, superseding answer) | spec follows `prd.md` blob `fb47236…` verbatim; the reviewer checks against it | operator's own words |
| 5,000-deep `content` behaves differently by interpreter: verified accepted on 3.14.5, unverified on the 3.11 CI pins | the test accepts either outcome and asserts only "recorded or `RejectionError`" | this is what R50 states; no 3.11 interpreter was available here to probe |
| A read at a much deeper call stack than the write could in principle hit a `RecursionError` in `json.loads` that the write-time decode did not | accepted; not converted on reads | every read is a `record`/`candidates` property, not a rejection, so R43 does not cover it; wrapping reads would be behavior no R-id states. Flagged for review |
| Every `record`/`candidates` read decodes every entry (O(total content size)) | accepted for Phase 0 | R51 prescribes decoding on every read; no performance target is stated |
| `register_schema` accepts action sets other than `{post}`, which no Phase 0 write can use | kept as R46/R47 describe | the gate interpretation leaves this to the operator; restricting it would be behavior no R-id states |
| Path is not a message field, but candidates (R41) and the controller's subscriptions need it | reads return `RecordEntry(path, message)`; `Message` stays at five fields | adding `path` to `Message` breaks R4 |
| Rejected: recursive str-key walk | iterative walk with an explicit stack | task-list gate directive; a recursive walk raises at about 1,000 levels |
| Rejected: storing a decoded copy and returning it as-is | store the encoded string and decode on read | R51; a stored decoded `dict` could be mutated by a reader |
| Rejected: `engine: bool` flag on `write` | separate `engine_write` | R39 says "second write entry point" |
| Rejected: `Payload` dataclass argument | `Mapping[str, object]` | a typed payload cannot carry a `source` key, so R2's rejection case would be untestable through `RejectionError` |
| Rejected: pydantic/attrs | stdlib only | R29 |
| `frozenset` declarations iterate in hash order | used for membership only | R30 |

## Evidence

Files read this run:
- `docs/features/workspace-store/state.json` (all) and `ticket.md:1-74`.
- `prd.md:1-195`, first at blob `e46dfb8…`. After the coordinator's messages: rows `:47`, `:49`,
  `:55`, `:58`, `:66`, `:67`, and then `:49`, `:50`, `:53`, `:58`, `:61`, `:67`, `:68` at blob
  `fb47236b783038b75b9c4ce088cc1c5f5a6eae92`.
- `decisions.md:1-140`, `:306-378`, `:440-475`, `:595-615`, and `:739-end` (both task-list gate
  sections).
- `review-log.md:1773-2055`.
- `docs/features/workspace-controller/prd.md` (grep, `:44-102`),
  `docs/features/workspace-controller/decisions.md:150-175`, and `docs/roadmaps/workspace.md:50-100`.
- `docs/pipeline/rules/{grounding,scope,tdd}.md`; `docs/pipeline/templates/{spec,tasks,data-model}.md`;
  `docs/pipeline/pipeline.json`; `docs/pipeline/CODEBASE.md`; `.claude/agents/architect.md`.
- `pyproject.toml:1-32`; `src/positronic_mind/__init__.py:1-3`; all seven
  `src/positronic_mind/*/__init__.py`; `tests/test_package.py:1-5`.

Commands:
- The reuse grep (pattern in "Shape of the change") over `src tests --include='*.py'` → exit 1.
- `grep -rn -E 'class |dataclass|Exception|logging|import ' src tests --include='*.py'` → exit 0,
  one hit at `tests/test_package.py:1`.
- `grep -rn -E 'async|threading|asyncio|Lock' src --include='*.py'` → exit 1.
- `ls conftest.py tests/conftest.py` → exit 1.
- The first `json` probe on `.venv/bin/python` → exit 0:
  - `{1:'a'}` → `{"1": "a"}` and `{True:1}` → `{"true": 1}`;
  - `nan`/`inf` → `ValueError` and set/object → `TypeError`;
  - a circular reference → `ValueError`, and `(1,2)` → `[1, 2]`;
  - `isinstance(1, float)` and `isinstance(True, float)` → `False`.
- The depth probe (`.venv/bin/python -I` on the scratchpad script `depth_probe.py`) → exit 0:
  - Python 3.14.5, recursion limit 1000;
  - lists at 900, 1000, 5000 and 100000 levels: `dumps` and `loads` OK;
  - dicts at 900, 1000 and 5000 levels: OK; dict at 100000: `dumps` raises `RecursionError`;
  - raw `"["*5000` text: `loads` OK;
  - `RecursionError` is a subclass of `RuntimeError`.
- `command -v python3.11` → not found, so 3.11 depth behavior is unverified.
- `git log -1 --format=%cI -- src` → 2026-11-02, older than `CODEBASE.md`'s rerun.

Not found: any existing class, exception, logging, JSON or registry code under `src/`; any
`conftest.py`; a Python 3.11 interpreter; any performance target. Related sources not reachable:
none.

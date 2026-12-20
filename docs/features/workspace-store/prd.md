# PRD: workspace-store

Status: draft
Owner: Yaima Valdivia
Decisions: see `decisions.md`
Roadmap: `docs/roadmaps/workspace.md` — feature 1 of 2. Feature 2 is `workspace-controller`.

## Summary

The author of a future faculty module has nothing to post to:
`src/positronic_mind/workspace/__init__.py:1` is a single docstring and no store, message,
controller, or tick exists anywhere under `src/`. This feature builds the **store half** of the
Phase 0 global workspace named in `docs/proposal.md:215`: a typed, path-partitioned store with
validated `(path, action, payload)` writes, a module registry whose declarations are enforced on
write, the frozen five-field message type, and an in-memory record of every message.

The tick — salience competition, delivery, capped execution, and the three guards — is
`workspace-controller` (feature 2), which depends on this one. Split per
`docs/roadmaps/workspace.md`, approved at the prd gate 2026-11-06.

Now, because it is pure Python against `dependencies = []` (`pyproject.toml:13`) and every
acceptance condition is provable today with no model, no hardware, and no modules implemented.

## Users and current behavior

- Affected users/roles: the **author of a future faculty module** (LLM core, working memory,
  execution — `docs/proposal.md:215`), and **`workspace-controller`**, which is this store's
  only other consumer. There is no end user: approval cards and every user-facing surface are
  out of scope (`decisions.md:131`).
- What they do today: nothing. `src/positronic_mind/workspace/__init__.py:1` is the whole
  package — `"""workspace package. See docs/proposal.md."""` — so there is **no current
  behavior to preserve**. `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition'
  src tests` matches only `src/positronic_mind.egg-info/PKG-INFO:27` (packaged README prose),
  no source symbol. The only importable symbol in the repo is `positronic_mind.__version__`
  (`tests/test_package.py:5`), and `tests/` holds one file.
- Terminology is fixed by the table in `decisions.md`: **partition**, **path**, **module**,
  **record**, **raw salience**, and — added at the handoff gate 2026-11-08 — **candidate** and
  **engine**. The tick vocabulary (**tick**, **inbox**, **delivery** vs **execution**, **aged
  salience**, **quarantined**) belongs to feature 2 but is listed there too, since both features
  share one vocabulary and neither may redefine a word.

## Functional requirements

| R-id | must/should | requirement | acceptance (Given / When / Then) | source |
|---|---|---|---|---|
| R1 | must | A module registers with the store declaring the paths it writes and the paths it subscribes to. Both declarations are retained for later use by the controller. | Given an unregistered module declaring write path `perception/language` and subscription `memory/working`; When it is registered; Then the store treats it as a registered participant and both declared path sets are readable back. | decision 2026-11-03: "Modules declare the paths they write and read, which is also what gives the controller something to rank" |
| R2 | must | A write is a `(path, action, payload)` triple validated against the schema registered for that path: the `action` against that path's declared action set (R47) and the `payload` against the payload schema, which is the same on every path (R50). A write failing either check is rejected. The **payload** carries the caller-supplied fields only — `content`, `confidence`, `salience` — and never `source` or `timestamp`, which the store sets (R44, R40). | Given a schema registered for path `perception/language`; When a write arrives for that path whose payload does not satisfy the schema; Then the write is rejected and no message enters the store. Given a payload containing a `source` or `timestamp` key; Then the write is rejected, since neither is a payload field. Given an `action` the path does not declare; Then the write is rejected. | ticket: "the BIGMAS path, action, payload schema" |
| R3 | must | A write to a path with no registered schema is rejected. | Given no schema registered for path `unknown/path`; When a write targets it; Then the write is rejected. | decision 2026-11-03: "an unknown path is rejected" |
| R4 | must | Every **message** carries exactly the fields `source`, `content`, `confidence`, `salience`, `timestamp`; the feature adds no message field, and `ticks_unread` is controller state rather than a message field. A message is composed by the store from the payload's three fields plus `source` (R44) and `timestamp` (R40); payload and message are not the same shape. | Given any accepted write; When the resulting message is read from the record; Then it exposes those five fields and no sixth, and `ticks_unread` is not among them. | ticket: "Workspace message fields: `source` (module), `content`, `confidence`, `salience`, `timestamp`" |
| R15 | must | Every accepted message is recorded in a single ordered sequence, with no sampling and no path exempted, including the reserved paths. | Given a module write accepted to `perception/language` and engine writes accepted to `workspace/error` and `workspace/quarantine` via R39; When the record is read; Then all three messages appear, in write order. | ticket: "Every workspace message is recorded, and that record is the why trace." |
| R16 | must | The record is in memory and queryable; nothing is written to disk. | Given a sequence of accepted writes; When the record is queried in-process; Then the full message sequence is returned, and no file or directory was created by the store. | decision 2026-11-03: "The record is in-memory and queryable; nothing is written to disk" |
| R22 | must | Messages on the reserved paths `workspace/error` and `workspace/quarantine` are record-only: they are recorded but never offered as competition candidates. | Given an engine write accepted to `workspace/error` via R39; When the candidate view of R41 is read; Then the error message is absent from it and present in the record. | decision 2026-11-03: "`workspace/error` and `workspace/quarantine` are record-only: written to the record, never entered as competition candidates and never delivered" |
| R24 | must | The payload's `salience` and `confidence` are numbers in `[0.0, 1.0]` inclusive: a `float`, or an `int` that the store converts to `float` before recording. A `bool` is rejected, as is any other type. An out-of-range value is rejected like an unknown path. | Given a write with `salience = 1.4`; When it is submitted; Then it is rejected. Given a write with `confidence = -0.1`; Then it is rejected. Given `salience = 0.0` and `confidence = 1.0`; Then both are accepted. Given `salience = 1` and `confidence = 0`; Then the write is accepted and the recorded message holds `1.0` and `0.0` as `float`. Given `salience = True` or `confidence = False`; Then the write is rejected. | decision 2026-11-03 (open question 2 default); int/bool handling set at the handoff gate 2026-12-19: "R24: accept int and convert it to float; still reject bool." |
| R37 | must | A write to a path the posting module did not declare at registration is rejected, the same way a write to a path with no registered schema is rejected (R3). Declarations are load-bearing, not advisory. | Given a module registered with `writes = ["perception/language"]` and a schema registered for `cognition/plan`; When that module writes to `cognition/plan`; Then the write is rejected and nothing enters the record. | decision 2026-11-03 (prd gate): "Reject an undeclared write" |
| R38 | must | The store registers schemas for the two reserved paths `workspace/error` and `workspace/quarantine` at construction, so R3 does not reject them. Each reserved path declares the action set `{"post"}` (R47) and uses the shared payload schema (R50); no reserved-path-specific field is introduced. A **module** write targeting a reserved path is rejected regardless of what that module declared. | Given a freshly constructed store; When the engine writes to `workspace/error`; Then R3 does not reject it for a missing schema. Given a module that declared `writes = ["workspace/error"]`; When it writes there; Then the write is rejected. | decision 2026-11-08 (handoff gate): "Store pre-registers them; separate engine-only write"; schema content set at the round-2 gate: "The same five-field message shape", recorded as the payload schema per the 2026-11-09 gate |
| R39 | must | The store exposes a second write entry point, usable only by the engine (whoever holds the store), that accepts the reserved paths and only those. It applies the schema check but not the module-declaration check of R37, because the engine is not a module. | Given the engine writes a payload to `workspace/error` that is valid in the sense of R38 (the ordinary three-field payload); When the record is read; Then the message is present. Given the engine writes to `perception/language` through that entry point; Then the write is rejected because the path is not reserved. | decision 2026-11-08 (handoff gate): "Store pre-registers them; separate engine-only write" |
| R40 | must | The store sets `timestamp` on every accepted message from a clock supplied at construction, defaulting to the system clock. A caller never supplies `timestamp`. | Given a store constructed with a deterministic counter clock; When the same sequence of writes is replayed into a second store constructed with a separate counter clock in the same initial state; Then the two records carry identical timestamps and are identical. Given the signature of either write entry point; Then neither accepts a `timestamp` argument, so there is nothing for a caller to supply and no rejection cause is added to R43. | decision 2026-11-08 (handoff gate): "Injected clock, defaults to real time"; acceptance narrowed at the round-2 gate: "Neither — no timestamp parameter exists" |
| R41 | must | The store exposes candidates as a derived read-only view — every recorded message whose path is not reserved — and holds no mutable selection state. It tracks no won-ness; which candidates have already won is controller state. | Given accepted writes to `perception/language` and, via R39, to `workspace/error`; When the candidate view is read twice with no intervening write; Then both reads return the same single candidate and the store exposes no operation that removes a message from the view. | decision 2026-11-08 (handoff gate): "Read-only view; won-tracking is controller state" |
| R42 | must | Registering a module name that is already registered replaces its declared write and subscription paths and clears any per-module state the store holds for it. | Given schemas registered for `a/b` and `c/d`, and a module registered with `writes = ["a/b"]`; When it re-registers with `writes = ["c/d"]`; Then a write to `a/b` is rejected and a write to `c/d` is accepted, and any per-module state the store held for it is cleared. | decision 2026-11-08 (handoff gate): "Replace declarations, reset per-module state" |
| R44 | must | The store sets `source` on every accepted message from the writer's identity: the registered module's name for a module write (R2), the engine for an engine write (R39). A caller never supplies `source`. | Given a module registered as `perception` writing to a path it declared; When the message is read from the record; Then `source` is `perception`. Given an engine write to `workspace/error`; Then `source` identifies the engine and not any module. | decision 2026-11-09 (handoff gate): "Payload = 3 fields; store adds source + timestamp" |
| R47 | must | A schema registration declares the set of actions legal for its path, and the store rejects a write whose `action` is not in that set. Phase 0 registers only `post`, including for the two reserved paths pre-registered by R38. In Phase 0 the store rejects any write whose `action` is not `"post"` with the R43 exception, on every path and through both write entry points. | Given a path registered with actions `{"post"}`; When a write uses action `post`; Then it is accepted. When a write uses action `amend`; Then it is rejected with the R43 exception. Given the reserved paths; Then their declared action set is `{"post"}`, and an engine write with action `amend` is rejected with the R43 exception. | decision 2026-11-09 (handoff gate): "Schema declares its path's legal actions; Phase 0 has only `post`"; tightened at the handoff gate 2026-12-19: "R47: in Phase 0 the store rejects any action other than \"post\" with RejectionError." |
| R48 | must | A path's schema is set once: registering a schema for a path that already has one is rejected, reserved or not. The record already holds messages validated against the existing schema, so replacing it would leave their validity undefined. This is deliberately asymmetric with R42, where a module re-registration replaces. | Given a schema registered for `perception/language`; When a second schema is registered for that path; Then it is rejected and the first remains in force. Given a module re-registering under R42; Then that is still accepted, since R42 governs modules and this governs schemas. | decision 2026-11-09 (handoff gate): "Reject — a path's schema is set once" |
| R49 | must | The engine's `source` is a single reserved identifier, and a module registration using that name is rejected. Without the reservation a module could post messages the record attributes to the engine. | Given an engine write; When the message is read; Then `source` is the reserved identifier. Given a module registration using that name; Then it is rejected. Given any other module name; Then registration proceeds under R1. | decision 2026-11-09 (handoff gate): "A reserved name modules cannot register" |
| ~~R45~~ | removed | **Removed at the handoff gate 2026-11-09** — "Delete R45 — the engine is just a writer". It had required an engine write to record `confidence = 1.0` and name the subject module in `content`. The `confidence` value was behavior no human asked for (`rules/scope.md:15`), and requiring `content` to name the subject left the failure detail of decision 6 with no home. The store now enforces no reserved-path field rules: an engine write supplies `content`, `confidence`, `salience` in its payload like any writer, validated by R2 and R24. What a failure or quarantine message says is the sibling's R17 and R19, at its own gate. | — | decision 2026-11-09 (handoff gate): "Delete R45 — the engine is just a writer" |
| R46 | must | The store exposes a schema-registration operation callable by its holder, for non-reserved paths, at construction or later. A registration differs from path to path only in its declared action set (R47); the payload schema is the same on every path (R50) and is not supplied per registration. A path has no schema until one is registered, which is the state R3 rejects. The two reserved paths are pre-registered by R38 and are not re-registrable, and no path's schema may be re-registered (R48). | Given a freshly constructed store; When a write targets `perception/language` before any schema is registered for it; Then R3 rejects it. When the holder registers a schema for that path and the write is retried; Then it is accepted. Given an attempt to register a schema for `workspace/error`; Then it is rejected. | decision 2026-11-09 (handoff gate): "Caller registers at construction or after, via the store" |
| R43 | must | **Every** rejection in this feature — of a write, a schema registration, or a module registration — raises one single exception type, whatever the cause. Rejection is never signalled by a return value a caller can ignore. The causes stated elsewhere in this PRD are R2 and R47 (schema or action mismatch), R3 (unknown path), R24 (value out of range), R37 (undeclared path), R38 (module writing a reserved path), R39 (engine writing a non-reserved path), R46 (reserved-path registration), R48 (re-registering a path's schema), R49 (registering under the reserved engine name), and R50 (`content` not strict JSON); the rule is general and covers any cause added later, so this list is illustrative and not closed. | Given each rejection cause stated in this PRD in turn; When each is attempted; Then the same exception type is raised every time and no message enters the record. | decision 2026-11-08 (handoff gate): "Raise an exception", extended to registration rejection at the 2026-11-09 gate as the orchestrator's reading rather than an operator answer, since verified by the requirements-analyst (`review-log.md`, invocation 3 rounds 1-2) |
| R50 | must | The payload schema is the same on every path: exactly `content`, `confidence`, `salience` (R2), with `confidence` and `salience` constrained by R24. `content` is strict JSON on every path: `json.dumps(content, allow_nan=False)` must succeed and every dict key, at any depth, must be a `str`; otherwise the write is rejected. The store keeps `content` as its strict-JSON encoding and readers receive its decoded form (R51), so the record holds its own copy (a caller mutating its object after the write does not change the record) and tuples become lists. However deeply `content` is nested, the write either succeeds or raises the R43 exception; no other exception escapes. A path's registration does not constrain `content`; per-path content schemas are deferred to a later phase. | Given a registered path declaring `post`; When a module writes `content` that is a dict of strings, numbers, and lists; Then it is accepted. Given `content` that is an arbitrary Python object, a set, `float("nan")`, `float("inf")`, or a dict with a non-`str` key (e.g. `{1: "a"}`); Then the write is rejected and nothing enters the record. Given `content = (1, 2)`; Then the recorded `content` is the list `[1, 2]`. Given a dict written as `content` and then mutated by the caller; Then the recorded `content` is unchanged. Given `content` nested 5,000 levels deep; When it is written; Then it is either recorded or rejected with the R43 exception, and no other exception is raised. Given the reserved paths; Then the same rule applies to engine writes via R39. | decision 2026-12-19 (handoff gate): "Every path uses the same three-field payload; a registration differs only in its action set (R47). Content is any JSON-serializable value on every path, and the store rejects writes whose content isn't."; tightened at the same gate after the analyst's round 2: "content is strict JSON: json.dumps(content, allow_nan=False) must succeed and every dict key must be a str. The store records json.loads(json.dumps(content, allow_nan=False)), so the record holds its own copy and tuples become lists."; storage form and depth behavior set at the task-list gate 2026-12-19: "add a test where content nested 5,000 levels deep is either recorded or rejected with RejectionError" and "the store keeps the encoded JSON string and each read of the record or candidate view decodes a fresh copy." |
| R51 | must | Recorded `content` is immutable to readers. The store keeps each message's `content` as its encoded strict-JSON string, and every read of the record or of the candidate view (R41) decodes a fresh copy, so no reader can change what the store holds. | Given an accepted write whose `content` is a dict; When a reader takes that message from the record and mutates its `content`; Then a fresh read of the record returns the original `content`. Given the same through the candidate view; Then a fresh read of the candidate view and of the record both return the original `content`. | decision 2026-12-19 (handoff gate, operator-marked [ADDS SCOPE]): "Recorded content is immutable to readers: the store keeps the encoded JSON string and each read of the record or candidate view decodes a fresh copy. Add a test that changing content read from the record leaves the record unchanged." |

### Note on R16

It follows from R16 that the record does not survive process exit. That sentence was requirement
text until the handoff gate 2026-11-08; it is a note here because no acceptance criterion
exercises it and none can inside one process without a subprocess that R31 and R34 argue
against. `decisions.md:49-50` calls it an "Accepted consequence" of decision 5, not a requirement.

### Obligation carried into feature 2

R22's second clause — reserved-path messages are **never delivered to any inbox** — cannot be
tested here, because delivery does not exist in this feature. `workspace-controller` carries it
as an inherited constraint rather than as a second R-id, so no requirement appears in both PRDs.

The reserved paths are written by the **engine** — whoever holds the store, which is the
controller in feature 2 (`workspace/error` by its R17, `workspace/quarantine` by its R19). This
was prose instructing the architect to invent a write path, which `rules/scope.md:15` forbids;
the handoff gate on 2026-11-08 turned it into **R38, R39, and R43** in the table above, and fixed the word to
**engine** in both features. "engine" and "candidate" are now in the binding terminology table
(`decisions.md`, Terminology).

## Non-functional requirements

| R-id | must/should | requirement | acceptance | source |
|---|---|---|---|---|
| R27 | must | `python -m mypy` passes under strict mode; every public symbol carries annotations. | `python -m mypy` exits 0 after the feature lands (config `pyproject.toml:25-29`, `strict = true` at `:27`). | decision 2026-11-03 constraint: "mypy strict must pass (`pyproject.toml:27`); every public symbol carries annotations" |
| R28 | must | `python -m ruff check src tests` passes at line-length 100, target `py311`. | `python -m ruff check src tests` exits 0 (`pyproject.toml:21-23`). | decision 2026-11-03 (prd gate): raised at the gate and not disputed rather than answered verbatim (`decisions.md`, `## Gate: prd`); repo convention at `pyproject.toml:21-23` |
| R29 | must | The feature adds no runtime dependency; validation uses the standard library only — no pydantic, no attrs. | `pyproject.toml:13` still reads `dependencies = []` and no third-party import appears in the feature's source. | decision 2026-11-03 constraint: "`dependencies = []` holds. Validation is stdlib only — no pydantic, no attrs" |
| R30 | must | The store contains no randomness: an identical sequence of writes through an identical clock always produces an identical record and an identical candidate view. | Replaying the same write sequence into two stores, each constructed with its own clock in the same initial state (R40) — not one stateful clock instance shared between them — yields identical records; no ambient clock, `random`, `uuid4`, or set/dict-iteration-order-dependent ordering affects the record or candidacy. | decision 2026-11-03 constraint: "Determinism: no randomness in store or controller", narrowed at the handoff gate 2026-11-08 per `roles.md:48-50`: "Narrow R30 to 'same clock injected'" |
| R31 | must | Store operations are synchronous and single-threaded: no async, no locking, no parallelism. | A write returns on the calling thread; the feature introduces no thread, task, loop, or lock. | decision 2026-11-03 out of scope: "Concurrency: ticks are sequential and single-threaded. No async, no locking, no parallel module execution" |
| R32 | must | The feature creates no instance data: no file, directory, or database is written anywhere. | After a full test run, `git status --short` shows no untracked instance data and no file was created outside the repo's tracked source and tests. | decision 2026-11-03 constraint: "Instance data stays out of the repo (`AGENTS.md`); decision 5 writes no files, so this feature creates no instance data at all" |
| R34 | must | Every acceptance condition above is provable with fake modules alone: no model, no hardware, no dependency, nothing running. | `python -m pytest -q` exits 0 from the repo root with only the `dev` extra installed. | decision 2026-11-03: "All seven are provable with fake modules: no model, no hardware, no dependencies." |

R33 (pre-guard behavior reachable by parameter, so the Phase 6 ablation stays possible) moves to
`workspace-controller`: all four guards live there. This feature's own constructor surface is the
clock of R40 and the schema registration of R46 — neither is a guard and neither has a disabling
value.

## Data and permissions

- Data created/changed/deleted: **none persisted**. The record is in-memory only (R16,
  decision 5) and does not survive process exit. No file format, no output-path config key, no
  disk-failure behavior, no table, no migration. `pyproject.toml:13` stays `dependencies = []`
  and nothing under `.gitignore:9-14` (`memory/episodes/`, `memory/graph/`, `reader/notes/`, `/trace/`, `*.db`,
  `*.sqlite`) is touched; the durable decision-event trace is Phase 1.
- Who may do what: the in-process caller constructs the store, registers modules (R1), and
  registers schemas for non-reserved paths (R46); the store — never a caller — sets `source`
  from the writer's identity (R44) and `timestamp` from the clock (R40);
  registered modules write only through the validated `(path, action, payload)` path and only to
  paths they declared (R2, R3, R37); the reserved paths are written by the engine through
  R39's entry point, with schemas pre-registered by R38, and are record-only (R22). There is no authentication, authorization, user, or network surface in this
  feature.

## Rollout and migration

- Flag / phased / big-bang: **none of these apply.** This is a new in-repo Python library in a
  package that is today a lone docstring (`src/positronic_mind/workspace/__init__.py:1`). There
  is no deployment, no service, no entry point (`docs/pipeline/CODEBASE.md:64-68`: no
  `[project.scripts]`, no `__main__.py`), and therefore no feature flag and no phased rollout to
  design. It ships when the branch merges.
- Backward compatibility: nothing imports the workspace package, so nothing can break. No data
  exists, so there is nothing to migrate. The one forward obligation is that the message field
  set is frozen (R4), because feature 2 and every later faculty module depend on it.

## Out of scope

- **The entire tick**: salience competition, delivery, capped execution, aging, quarantine, and
  the inbox bound. That is `workspace-controller` (R5–R14, R17–R21, R23, R25, R26, R35, R36).
- **`docs/proposal.md:239`'s prescribed module test** — "the highest-salience message wins each
  cycle and reaches every module" — is about ticks and is therefore feature 2's acceptance.
  Phase 0's module test is not green until both features ship. Accepted deliberately at the prd
  gate, 2026-11-06.
- **Per-path content schemas.** Every path shares one payload schema and `content` is
  constrained only to be strict JSON (R50); typing `content` per path is deferred to a
  later phase (handoff gate 2026-12-19).

Verbatim from `decisions.md:125-134`:

- The OLMo-3-7B GGUF substrate and llama.cpp integration (Phase 0, separate feature).
- LLM core, working memory, and execution modules — this feature defines the interface they
  will implement and implements none of them.
- The 50-task owner-written baseline suite and token-cost-per-task recording.
- The veto check, conscience LLM, and AgentTrust ID rules (Phase 1).
- Durable trace / decision-event schema and any file or database persistence (Phase 1).
- Approval cards and any user-facing surface.
- Concurrency: ticks are sequential and single-threaded. No async, no locking, no parallel
  module execution.
- Auto re-entry from quarantine, cooldowns, and retry/backoff policy (decision 9).

## Open questions (with default)

| question | default | answered? |
|---|---|---|
| 2. Valid range for `salience` and `confidence` | `float` in `[0.0, 1.0]` inclusive; out-of-range writes rejected like an unknown path | no — default stands, stated as R24 and promoted to `must` at the prd gate because feature 2's R13 bound depends on it |
| 3. Salience assigned to a recorded failure | — | **resolved by decision 10**: failures are recorded with salience `0.0` and excluded from candidacy, so the value affects nothing |
| 6. Determinism | no randomness anywhere | no — default stands, stated as R30 |

Open questions 1, 4, 5 concern tick behavior and move to `workspace-controller`. Questions 7 and
8 were answered individually at the prd gate 2026-11-03 and became R35/R36 (feature 2) and R37
(this feature); the verbatim answers are in `decisions.md` under `## Gate: prd`.

## Evidence

- `docs/features/workspace-store/ticket.md:1-74` — scope authority; all requirement text quoted
  verbatim from `docs/proposal.md`.
- `docs/features/workspace-store/decisions.md` — the completed grill: 10 decisions, the terminology
  table, constraints, out of scope, acceptance signal, and its `## Gate:` sections holding the
  operator's verbatim answers.
- `docs/roadmaps/workspace.md` — the approved split; R-id allocation verified disjoint and
  complete at the time of the split (29 functional in, 29 allocated, 0 overlap, 0 dropped). The
  store has since grown across the handoff gates recorded under the `## Gate:` headings in
  `decisions.md`, and R45 was removed at one of them; the
  Functional requirements table above is the current count, not this line.
- `docs/proposal.md:88-96, 213-217, 236-241` — architecture, message fields, the Phase 0
  build-plan row, the Evaluation module table.
- `pyproject.toml:1-32` — `dependencies = []` at `:13`, ruff at `:21-23`, mypy strict at
  `:25-29`.
- `src/positronic_mind/workspace/__init__.py:1` — the entire existing package: one docstring.
- `tests/test_package.py:1-5` — the only test; sets no pattern beyond `def test_*() -> None`.
- `docs/pipeline/CODEBASE.md:64-68` — no entry point, no `[project.scripts]`, no `__main__.py`.

Commands: `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition' src tests` → exit
0, no source symbol, nothing reusable. Allocation check across both PRDs at the time of the split → 29 functional R-ids,
disjoint, none dropped, none invented.

Looked for and not found: any existing store, message, registry, or record symbol under `src/`
(not found); any `conftest.py` or fixture (not found); any latency, throughput, or memory budget
in the ticket or decisions (not found — so no performance target is stated).

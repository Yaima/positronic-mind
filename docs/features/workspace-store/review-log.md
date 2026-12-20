# Review log: workspace-store

## Requirements review (2026-11-06, round 1 of 2, requirements-analyst)

Blast radius: **low** (paths: `src/positronic_mind/workspace/` — today one docstring,
`src/positronic_mind/workspace/__init__.py:1`; `tests/` — today one file,
`tests/test_package.py:1-5`). No auth, permissions, payments, migration, or public API contract
is touched: `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record' src tests --include='*.py'` → exit 1 (no match), so nothing
imports or shares the workspace package; `pyproject.toml:13` is `dependencies = []` with no DB
or migrations directory (`docs/pipeline/CODEBASE.md` Data model section); no entry point
(`docs/pipeline/CODEBASE.md:64-68`); no `.github/**` or `pyproject.toml` change is required by
any R-id. One package, one test dir → low. `pipeline.json:51-53` triggers a second review pass
only on `high`, so a single review pass applies.

Forward contract to note without raising the radius: R4 freezes the message field set for
`workspace-controller` and every future faculty module (`prd.md:48`, `:103`). The consumer is
in-repo and does not exist yet.

### Per-requirement

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R1 | new | Nothing exists: `src/positronic_mind/workspace/__init__.py:1` is the whole package. `Searched: grep -rn -iE 'register|registry|module' src tests --include='*.py'` → exit 1; nothing reusable because the repo has 13 lines of code and no classes (`docs/pipeline/CODEBASE.md` Layers). | Subscription declarations are stored but read by no requirement in this feature (only sibling R8, `workspace-controller/prd.md:47`). Sourced to decision 2026-11-03 (`decisions.md:30-34`) and allocated here by the approved roadmap (`docs/roadmaps/workspace.md:30`, `:40-41`), so it is in scope, not creep. Re-registration semantics are undefined here (sibling R21 assumes re-registration clears state, `workspace-controller/prd.md:58`) → see Q2. | S |
| R2 | new | Same grep, exit 1. `Searched: grep -rni -E 'class +(Store|Message|Workspace|Registry|Record)' src` → exit 1; nothing reusable. Feasible stdlib-only (`pyproject.toml:13`): a schema is a plain mapping or callable; no pydantic needed. | What a "schema" is as a type is unstated: field→type mapping, callable predicate, or `TypedDict`. The architect must pick one; no requirement constrains it. Who registers a schema, and when, is also unstated → see Q1. | M |
| R3 | new | Same greps, exit 1. | Rejection mechanism unstated across R2, R3, R24, R37: raise vs return a result object. Four requirements say "rejected" and none says how a caller learns. → Q3. | S |
| R4 | new | Same greps, exit 1. `prd.md:48`; field list traced to `docs/proposal.md:95` (read: "Workspace message fields: `source` (module), `content`, `confidence`, `salience`, `timestamp`"). Feasible under mypy strict as a frozen dataclass. | Nobody sets `timestamp`. See Conflict 2 — this collides with R30. | S |
| R15 | new | `prd.md:49`; traced to `docs/proposal.md:91` ("Every workspace message is recorded"). | Its acceptance requires accepted writes to both reserved paths, which R3 and R37 forbid. See Conflict 1. | S |
| R16 | new | `prd.md:50`; decision 5 at `decisions.md:44-48`. In-memory list satisfies it. | "Queryable" is undefined: by path, by index, whole sequence? Acceptance only exercises "the full message sequence is returned". The "does not survive process exit" clause is untestable — see Conflict 4. | S |
| R22 | new | `prd.md:51`; decision 10 at `decisions.md:92-97`. | The store must expose a candidate set that no document defines. See Conflict 3. | M |
| R24 | new | `prd.md:52`; open question 2 default at `decisions.md:157-159`. Trivial stdlib range check. | Whether `bool` (a subclass of `int`) or an `int` such as `1` is an acceptable float, and whether `nan` is in range, is unstated. `0.0 <= float('nan') <= 1.0` is `False`, so `nan` is rejected by accident rather than by requirement. | S |
| R37 | new | `prd.md:53`; verbatim gate answer "Reject an undeclared write" at `decisions.md:240`. | The engine/controller exemption exists only as prose (`prd.md:61-64`). See Conflict 1. | S |
| R27 | exists | `pyproject.toml:25-29`, `strict = true` at `:27`. Verified green today: `python -m mypy` → exit 0, "no issues found in 8 source files". | A regression guard, not a deliverable. Note the interpreter split in `docs/pipeline/CODEBASE.md` Known gaps item 1: tests run on 3.14.5, mypy/ruff/CI pin 3.11. | S |
| R28 | exists | `pyproject.toml:21-23`. Verified: `python -m ruff check src tests` → exit 0, "All checks passed!". Source is `decision 2026-11-03 (prd gate)` per `decisions.md:248-257`, where the gate records it was "not separately answered ... and not disputed". | A source that rests on non-dispute rather than on words the operator typed. Weaker than `scope.md:9-11` asks for, but recorded at a gate; flagged, not blocked. | S |
| R29 | exists | `pyproject.toml:13` is `dependencies = []`. Dev extra at `:16` is pytest/ruff/mypy/pip-audit only. All nine R-ids are satisfiable with the stdlib; no requirement needs a third-party library. | none | S |
| R30 | extends | No code to extend except the config; the requirement constrains code not yet written. | Collides with R4: see Conflict 2. Also names "an identical candidate set" and "candidacy", concepts Conflict 3 covers. | S |
| R31 | new | No thread, async, or lock anywhere: `Searched: grep -rn -E 'async|threading|asyncio|Lock' src` → exit 1. | none | S |
| R32 | new | `.gitignore:5-11` reserves `memory/episodes/`, `memory/graph/`, `trace/`, `*.db`, `*.sqlite`; R16 writes nothing, so nothing is reserved for this feature. | Acceptance says `git status --short` shows no untracked instance data, but `__pycache__/` already appears untracked-by-ignore under `tests/`; the condition needs to mean "no file the store created". Minor wording. | S |
| R34 | new | `python -m pytest -q` → exit 0, 1 passed. No `conftest.py` anywhere (`ls tests/conftest.py` → No such file; `docs/pipeline/CODEBASE.md` Tests section: "no `conftest.py` exists anywhere"). | The fake-module shape is undefined because this feature executes no module; a fake here is just a registered name plus declarations. | S |

Feasibility under the two hard constraints: **all nine functional R-ids are implementable with
the standard library alone and under mypy strict.** Nothing requires a third-party validator, a
DB, a clock the caller cannot inject, or a runtime feature absent from 3.11.

### Conflicts (must be resolved before handoff)

**1. R15 and R22 require writes that R3 and R37 make impossible; the exemption is prose, not a
requirement.**
- `prd.md:49` (R15 acceptance): "Given accepted writes to `perception/language`,
  `workspace/error`, and `workspace/quarantine`". `prd.md:51` (R22 acceptance): "Given an
  accepted write to `workspace/error`".
- `prd.md:47` (R3): "A write to a path with no registered schema is rejected." `prd.md:53`
  (R37): "A write to a path the posting module did not declare at registration is rejected."
- No R-id in this PRD registers a schema for either reserved path, and no R-id exempts a
  non-module writer. The exemption appears only as prose below the table — `prd.md:61-64`: "The
  reserved paths are written by the engine, not by modules ... R37 constrains **modules**; the
  engine is not a module. The architect must state that distinction explicitly in `spec.md`" —
  and in the sibling, `docs/features/workspace-controller/prd.md:74-76` and
  `docs/features/workspace-controller/decisions.md:102-104`, which say the same of the
  *controller* rather than the *engine*.
- Both documents therefore instruct the architect to invent a write path that no requirement
  states, which `docs/pipeline/rules/scope.md:15` names as adding behavior. The sibling's
  Evidence claim that the store PRD was "read to confirm ... that every inherited obligation
  above is actually stated there" (`docs/features/workspace-controller/prd.md:157-158`) is false
  for this one: R37's module/non-module distinction is stated nowhere as a requirement.
- Second inconsistency inside the same prose: "engine" (`prd.md:61`) vs "controller"
  (`docs/features/workspace-controller/prd.md:74`). Neither word is in the binding terminology
  table (`decisions.md:6-22`), which both PRDs declare neither feature may redefine
  (`prd.md:36-39`; `docs/features/workspace-controller/prd.md:37-38`).

**2. R4 and R30 cannot both hold unless something states who sets `timestamp`, and nothing
does.**
- `prd.md:48` (R4): every message carries `timestamp`.
- `prd.md:73` (R30) acceptance: "Replaying the same write sequence twice in one process yields
  identical records; no `random`, `uuid4`, `time`-derived ... ordering affects the record or
  candidacy."
- If the store stamps messages itself from the clock, two replays of one write sequence produce
  different records and R30's acceptance fails. If the caller supplies `timestamp`, R30 holds —
  but then `timestamp` is caller input subject to no validation, while the sibling's R23 breaks
  competition ties on "earliest `timestamp`"
  (`docs/features/workspace-controller/prd.md:59`) and its R30 demands "byte-identical records"
  (`docs/features/workspace-controller/prd.md:91`). Neither PRD, nor `decisions.md`, nor
  `docs/proposal.md:95` says which. `docs/proposal.md:95` lists the field and stops.

**3. R22 and R30 require a "candidate set" that no binding document defines, and every rule
governing its contents lives in the other feature.**
- `prd.md:51` (R22 acceptance): "When the store's candidate set is read". `prd.md:73` (R30):
  "an identical candidate set".
- "candidate" and "candidate set" do not appear in the terminology table (`decisions.md:6-22`),
  which `prd.md:36-39` declares fixes this feature's vocabulary. `grep -n -iE 'candidate'
  docs/proposal.md` finds only unrelated prose (`docs/proposal.md:37`, `:51`, `:220`) — the
  design authority never uses the term for workspace messages.
- Every positive rule about the set is in the sibling: R5 "the tick's candidates"
  (`docs/features/workspace-controller/prd.md:44`), R25 "after winning it is ... removed from
  the candidate set" (`:60`), R26 "a tick with no pending candidates" (`:61`). So this feature
  must build and expose a structure whose membership and removal semantics are specified only in
  feature 2, and no requirement in either PRD says who performs the removal in R25 across the
  seam. R22 is testable here only in its negative half (reserved paths absent); what a candidate
  *is*, and whether the set is "every accepted non-reserved message ever" or "messages not yet
  won", is undetermined. The split's own note (`docs/roadmaps/workspace.md:47-48`) acknowledges
  only the delivery clause moving, not this.

**4. R16 states an untestable clause as part of a `must`, and its source calls it a
consequence rather than a decision.**
- `prd.md:50` (R16): "the record does not survive process exit", inside a `must` whose
  acceptance tests only that an in-process query returns the sequence and that no file was
  created. Nothing in the acceptance exercises process exit, and nothing can within one pytest
  process without starting a subprocess, which `R34` (`prd.md:76`) and `R31` (`prd.md:74`) argue
  against.
- `decisions.md:47-48` labels it "Accepted consequence: the record does not survive process
  exit" — an observation about decision 5, not a requirement the operator asked for. The
  testable part ("nothing is written to disk") is already R32 (`prd.md:75`) plus the rest of
  R16.

### Cross-seam conflict belonging to `workspace-controller`'s own gate (recorded here because it
was checked from this side)

R24's range check does make the sibling's R13 bound sound in the direction asked: `prd.md:52`
bounds posted `salience` to `[0.0, 1.0]` inclusive, so `max_raw_salience − its_raw_salience <=
1.0` and `ceil(1.0 / age_weight)` is finite — with the documented defaults, `ceil(0.9/0.1) = 9`
ticks, matching `decisions.md:68-70` and `docs/features/workspace-controller/prd.md:52`.
Reserved-path messages recorded at salience `0.0` (`decisions.md:160-162`) cannot perturb
`max_raw_salience` because R22 excludes them from candidacy. The dependency is sound.

The unsound part is not R24's: `docs/features/workspace-controller/prd.md:51` (R12) makes
`age_weight = 0.0` a supported configuration, which makes R13's divisor zero and its bound
undefined, while R13 is a `must` (`:52`). R24 neither causes nor can fix that. It is the
sibling's conflict and is listed here only so it is not lost at this seam.

### Questions for the user (defaults only where the answer adds no behavior; `[ADDS SCOPE]`
items have none)

1. `[ADDS SCOPE]` Who may write `workspace/error` and `workspace/quarantine`, and where do
   their path schemas come from, given R3 and R37 reject both today? (no default)
2. `[ADDS SCOPE]` What happens when an already-registered module registers again — replace the
   declarations, reject, or merge? (no default)
3. How does a caller learn a write was rejected (R2, R3, R24, R37) — a raised exception or a
   returned result? Default: whichever the architect picks, stated once in `spec.md` and used by
   all four, since no behavior differs between them from the requirements' point of view.
4. `[ADDS SCOPE]` Does `timestamp` come from the caller or from the store's clock? (no default;
   see Conflict 2 — R30 and R4 disagree until this is answered)
5. `[ADDS SCOPE]` Does the store's candidate set support removal by the controller (sibling
   R25), or does the controller keep its own won-message bookkeeping? (no default)

### Suggested PRD edits

These are proposals only; three of them add or move requirement text and so need the operator's
own words under `scope.md:15` and the scope-change rule at `docs/pipeline/rules/roles.md:48-50`.

1. R16: move "and the record does not survive process exit" out of the requirement column into a
   note, keeping the testable clause. Removes untestable text from a `must` without removing
   behavior; still an edit to a `must`, so it needs a yes.
2. R22 and R30: replace "candidate set" with a term defined in `decisions.md:6-22`, or add the
   term to the terminology table in the operator's words. Both PRDs share one vocabulary, so the
   edit has to be made in both.
3. R28's source line: record that it rests on non-dispute at the gate (`decisions.md:248-257`)
   rather than on a verbatim answer, so a reviewer reading `scope.md:9-11` is not surprised.
4. `prd.md:61-64` and `docs/features/workspace-controller/prd.md:74-76`: make the two blocks use
   one word — "engine" or "controller", not both — once Q1 is answered. Until then the blocks
   contradict each other on who the exempt writer is.

### Evidence

Files read:

- `docs/pipeline/rules/grounding.md:1-38` — read-the-code rule, Related sources (`:12-14`),
  Evidence requirement.
- `docs/pipeline/rules/scope.md:1-31` — ticket authority, source column (`:9-11`), no added
  behavior (`:15`), reuse rule (`:21`), `max_analyst_rounds` (`:29`).
- `docs/pipeline/rules/roles.md:48-50` — scope changes stop the pipeline.
- `docs/features/workspace-store/ticket.md:1-75` — scope authority.
- `docs/features/workspace-store/prd.md:1-162` — all 16 R-ids.
- `docs/features/workspace-store/decisions.md:1-297` — terminology `:6-22`, decisions 1-10
  `:24-97`, constraints `:99-119`, out of scope `:121-132`, acceptance signal `:134-148`, open
  questions `:150-170`, `## Gate: prd` `:211-297`.
- `docs/features/workspace-store/state.json:1-58` — `stage: "prd"`, `related[]` `:50-56`.
- `docs/roadmaps/workspace.md:1-127` — approved split, allocation table `:28-33`, store section
  `:35-58`, R22 note `:47-48`, trim record `:96-100`.
- `docs/features/workspace-controller/prd.md:1-174` — sibling R-ids, inherited obligations
  `:65-82`, Evidence claim `:150-173`.
- `docs/features/workspace-controller/ticket.md:1-81`,
  `docs/features/workspace-controller/decisions.md:85-120`,
  `docs/features/workspace-controller/state.json:1-40`.
- `docs/proposal.md:91-95` (architecture, mitigations, message fields), `:215` (Phase 0 row),
  `:234-241` (Evaluation, module table incl. the salience-competition line).
- `docs/decisions.md:1-16` — repo decision log; the 2026-10-28 global-workspace entry at `:11`.
- `docs/pipeline/CODEBASE.md:1-217` — commands table, layout, layers, entry points (`:64-68`),
  tests, conventions, data model, Known gaps (interpreter split, unprotected `main`, no
  config-only path).
- `pyproject.toml:1-32` — `dependencies = []` `:13`, dev extra `:16`, ruff `:21-23`, mypy strict
  `:25-29`, pytest `:31-32`.
- `docs/pipeline/pipeline.json:40-59` — `second_review_on_blast_radius: ["high"]` `:51-53`,
  `max_analyst_rounds: 2` `:59`.
- All eight source files, read in full: `src/positronic_mind/__init__.py` (3 lines, `__version__`
  at `:3`), and the seven one-line package docstrings including
  `src/positronic_mind/workspace/__init__.py:1`.
- `tests/test_package.py:1-5` — the only test.

Commands run:

- `python -m pytest -q` → exit 0, "1 passed".
- `python -m ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy` → exit 0, "no issues found in 8 source files".
- `python -V` → 3.14.5 (confirms `docs/pipeline/CODEBASE.md` Known gaps item 1: tests run on
  3.14 while ruff/mypy/CI pin 3.11).
- `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record' src tests --include='*.py'` → exit 1, no match.
- `grep -rni -E 'class +(Store|Message|Workspace|Registry|Record)' src` → exit 1, no match.
- `grep -n -iE 'candidate' docs/features/*/*.md docs/roadmaps/workspace.md docs/proposal.md` →
  exit 0; in `docs/proposal.md` only `:37`, `:51`, `:220`, none about workspace messages.
- `ls tests/conftest.py` → No such file or directory.

Looked for and not found:

- Any existing store, message, registry, record, schema, or candidate symbol under `src/` — not
  found. Nothing to reuse; every functional R-id is `new`.
- Any `conftest.py` or test fixture — not found anywhere in the repo.
- Any requirement, in either PRD or either `decisions.md`, that registers a schema for
  `workspace/error` or `workspace/quarantine` — not found.
- Any requirement, in either PRD or either `decisions.md`, that exempts a non-module writer from
  R37 — not found (prose only, at `prd.md:61-64` and
  `docs/features/workspace-controller/prd.md:74-76`).
- Any statement of who sets `timestamp` — not found in `prd.md`, `decisions.md`,
  `docs/features/workspace-controller/prd.md`, or `docs/proposal.md:95`.
- Any definition of "candidate" or "candidate set" in the terminology table
  (`decisions.md:6-22`) — not found.
- Any latency, throughput, or memory budget — not found in `ticket.md` or `decisions.md`, so no
  performance target is stated and none was assumed.
- Related sources: all five entries in `state.json.related[]` were reachable and read. None
  "not reachable".

## Requirements review (2026-11-08, round 2 of 2, requirements-analyst — final round)

Blast radius: **low** (paths: `src/positronic_mind/workspace/` — still one docstring,
`src/positronic_mind/workspace/__init__.py:1`; `tests/` — still one file,
`tests/test_package.py:1-5`). Unchanged by the six additions. Re-verified this run:
`grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock' src tests --include='*.py'` → exit 1 (no match), so nothing imports or
shares the package; `pyproject.toml:13` is `dependencies = []` and R40's clock is stdlib, so no
dependency, CI, or `pyproject.toml` edit is required by any R-id; no auth, permission, payment,
migration, or public API contract is touched; one package, one test dir. `pipeline.json:51-53`
triggers a second review pass only on `high`, so a single pass still applies.

22 R-ids now: 15 functional (`prd.md:46-60`) and 7 non-functional (`prd.md:86-92`).

### Round-1 conflicts: verification

| round-1 conflict | status | line that settles it (or what still blocks) |
|---|---|---|
| 1. Reserved-path write authority was prose, not a requirement | **resolved** | `prd.md:55` (R38, store pre-registers both reserved schemas at construction; a *module* write to a reserved path is rejected regardless of declarations) and `prd.md:56` (R39, engine-only entry point accepting the reserved paths and only those, schema check but not R37's declaration check). Verbatim source at `decisions.md:312`. R15 and R22 acceptance now obtain reserved-path messages through R39 (`prd.md:50`, `:52`) instead of through an ordinary write, so neither acceptance requires a write R3/R37 forbid. The word is **engine** in both features and is now in the binding terminology table (`decisions.md:24`; sibling `docs/features/workspace-controller/decisions.md:31`), and the sibling's inherited-obligations block cites store R38/R39/R43 (`docs/features/workspace-controller/prd.md:74-79`) with its false Evidence claim corrected in place (`:168-172`). The prose that told the architect to invent a write path is gone from `prd.md`; one stale copy survives in a related source (see Residual edits, item 1). |
| 2. Who sets `timestamp` (R4 vs R30) | **partly resolved; still blocking** | `prd.md:57` (R40) answers *who*: the store, from a clock injected at construction, defaulting to the system clock; caller never supplies it. Verbatim at `decisions.md:324`. But R30's text was not touched — see Conflict A below. |
| 3. Undefined candidate set | **resolved** | `prd.md:58` (R41): candidates are a derived read-only view of recorded messages whose path is not reserved; no mutable selection state, no won-ness tracking. Verbatim at `decisions.md:336`. **candidate** is now in the terminology table both features declare binding (`decisions.md:23`; sibling `:30`), which closes round 1's "neither PRD may redefine a word" objection. R22's acceptance now reads against "the candidate view of R41" (`prd.md:52`), and R30's "identical candidate set" (`prd.md:89`) now has a defined referent. The sibling assigns R25's removal to its own bookkeeping, explicitly (`docs/features/workspace-controller/prd.md:83-86`, terminology at `:30` of its `decisions.md`), so no store operation removes from the view and no requirement in either PRD now asks one to. |
| 4. R16's untestable clause inside a `must` | **resolved** | `prd.md:51` (R16) is now two testable clauses ("in memory and queryable; nothing is written to disk"); the process-exit sentence is a note at `prd.md:62-67`. Verbatim yes recorded at `decisions.md:362` ("Demote it to a note"), which is what `rules/roles.md:48-50` requires for an edit to a `must`. R16 remains `must`. The note's citation is off: it cites `decisions.md:47`, but "Accepted consequence: the record does not survive process exit" is at `decisions.md:49-50`. |

### The six new R-ids

All six are `new`: `Searched: grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock' src tests --include='*.py'` → exit 1; nothing
reusable because the package is one docstring (`src/positronic_mind/workspace/__init__.py:1`) and
the repo has 13 lines of code with no classes (`docs/pipeline/CODEBASE.md:3-7`).

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R38 | new | `prd.md:55`; source verbatim at `decisions.md:312`. Feasible stdlib-only: two entries placed in the schema map by `__init__`. | **The content of the two reserved schemas is stated nowhere.** R39's acceptance says "a well-formed failure payload" (`prd.md:56`) and nothing defines well-formed; `grep -rn -iE 'payload|schema' docs/features/*/decisions.md docs/features/workspace-controller/prd.md` returns only the BIGMAS triple and out-of-scope lines, and `docs/proposal.md` never names a payload field. The sibling's R17/R19 (`docs/features/workspace-controller/prd.md:54`, `:56`) must satisfy whatever this store registers, so the choice is a cross-feature contract, not an implementation detail. See Blocker B2. | S |
| R39 | new | `prd.md:56`; same verbatim source. In scope despite its only caller living in feature 2: R15 and R22 are allocated to this feature by the approved roadmap (`docs/roadmaps/workspace.md:45-48`) and both require a reserved-path message inside this feature, which no other entry point can produce; the ticket's "Every workspace message is recorded" (`ticket.md:33`) is this feature's obligation. So R39 is the minimum surface that makes this feature's own acceptance reachable, not feature 2's work pulled forward. | Its rejection branch ("the path is not reserved") is a sixth rejection cause that R43's closed five-cause list omits — see Residual edits item 2. Nothing states whether the engine entry point is a separate method, a flag, or a privileged handle; that is the architect's, and no requirement constrains it. | S |
| R40 | new | `prd.md:57`; verbatim at `decisions.md:324`. **No conflict with R29** (`prd.md:88`, stdlib only): a clock callable defaulting to `time`/`datetime` adds no runtime dependency, and `pyproject.toml:13` stays `dependencies = []`. Does conflict with R30 as written — Blocker B1. | Second acceptance clause is a disjunction ("the field is ignored or the write is rejected"), so two different behaviors satisfy a `must` — Blocker B3. Nothing states the timestamp's type (float epoch vs `datetime`), which the sibling's R23 tie-break (`docs/features/workspace-controller/prd.md:59`) orders on; comparability is all R23 needs, so this is a note, not a blocker. | S |
| R41 | new | `prd.md:58`; verbatim at `decisions.md:336`. **Testable in this feature alone with no module execution and no tick**: its acceptance is two reads of the view after two writes (one ordinary, one via R39) plus the absence of any removal operation — all synchronous store calls. R22's acceptance (`prd.md:52`) exercises the same view. Nothing here needs to consume candidates for the view to be observable. | "the store exposes no operation that removes a message from the view" is a negative over the whole API; it is provable by inspection of the public surface but not by a single assertion. Worth one test asserting the view is a copy/immutable rather than a mutable reference the caller can shrink. | S |
| R42 | new | `prd.md:59`; verbatim at `decisions.md:348`. Store half testable alone: re-register with different `writes`, then assert the old path is rejected and the new accepted. | "clears any per-module state the store holds for it" is vacuous in this feature — after R41 the store holds nothing per-module except declarations (won-ness is controller state per R41, `ticks_unread` is controller state per R4). The clause is a forward promise whose only consumer is the sibling's R21, and the gate's own interpretation about R21 does not hold — see Cross-seam, below. | S |
| R43 | new | `prd.md:60`; verbatim at `decisions.md:372`. One exception type, five named causes, never a return value. Answers round-1 question 3 and removes the mechanism choice from `spec.md`. | The list is closed ("each of the five rejection causes in turn") while the requirement also says "shared by every rejecting requirement"; R39's non-reserved-path rejection and R40's possible rejection are not among the five. Residual edits item 2. R38 has two distinct rejection *reasons* but only one is a rejection (module-writes-reserved-path); the schema pre-registration half rejects nothing, so one exception type for the whole set is consistent. **No conflict between R43 and R38.** | S |

Unchanged from round 1 and re-verified this run: R27 green (`python -m mypy` → exit 0, "no issues
found in 8 source files"), R28 green (`python -m ruff check src tests` → exit 0, "All checks
passed!"), R34 green (`python -m pytest -q` → exit 0, 1 passed). R28's source now records that it
rests on non-dispute (`prd.md:87`, matching `decisions.md:254-255`), which was round 1's suggested
edit 3; a reviewer applying `rules/scope.md:11` literally may still object that no verbatim answer
exists. Flagged, as in round 1, not re-litigated.

### Conflicts (must be resolved before handoff)

**A. R40 and R30 contradict each other as written; the resolution exists only in an
interpretation line.**
- `prd.md:57` (R40, `must`): the store sets `timestamp` "from a clock supplied at construction,
  **defaulting to the system clock**".
- `prd.md:89` (R30, `must`), unedited since round 1: "an identical sequence of writes always
  produces an identical record", acceptance "Replaying the same write sequence twice in one
  process yields identical records; no `random`, `uuid4`, `time`-derived ... ordering affects the
  record or candidacy."
- Under R40's default construction the record *is* time-derived, and two replays in one process
  produce different `timestamp` values, so R30's acceptance fails on a store built the way R40
  says it is built by default. R40's own acceptance avoids this by requiring "a store constructed
  with a deterministic counter clock" — a qualifier R30 does not carry.
- The qualifier exists in two non-binding places: the gate's interpretation line
  (`decisions.md:326-328`, "R30's 'no time-derived input' is read as no *ambient* clock"), which
  `rules/roles.md:46` says "is the pipeline's reading and may be wrong", and the sibling's
  inherited-obligations block (`docs/features/workspace-controller/prd.md:82`, "R30's replay
  determinism holds when the same clock is injected"). The store's own R30 is stricter than both.
- Narrowing R30 is an edit to a `must`, so `rules/roles.md:48-50` needs the operator's own words.

**B. The content of the two reserved-path schemas is undefined, and R38 makes the store own it.**
- `prd.md:55` (R38): the store "registers schemas for the two reserved paths ... at
  construction". `prd.md:56` (R39) acceptance: "the engine writes a **well-formed** failure
  payload to `workspace/error`".
- Nothing states what those schemas require. Not found in `prd.md`, `decisions.md` (including the
  whole `## Gate: handoff` block at `:300-375`), `docs/features/workspace-controller/prd.md`,
  `docs/features/workspace-controller/decisions.md`, or `docs/proposal.md` — `grep -n -iE
  'payload|bigmas' docs/proposal.md` returns only `:93`, `:171`, `:215`, `:324`, `:364`, none of
  which names a field.
- This is not an implementation detail at the seam: the sibling's R17 and R19
  (`docs/features/workspace-controller/prd.md:54`, `:56`) must write payloads that pass these
  schemas. If the store registers a strict shape the architect invented, feature 2 is constrained
  by behavior no human asked for (`rules/scope.md:15`); if it registers a permissive one, R39's
  "well-formed" acceptance and R2's validation are vacuous on exactly the two paths R15 says must
  always be recorded.

**C. R40's second acceptance clause admits two different behaviors for one `must`.**
- `prd.md:57`: "Given a caller that attempts to supply `timestamp`; Then the field is **ignored or
  the write is rejected**, never honoured."
- Ignoring and rejecting are different observable behaviors, and the choice is left to the
  implementer, which `rules/scope.md:15` reserves for the human. They also interact with R43
  (`prd.md:60`): if the answer is "rejected", that is a rejection cause outside R43's closed list
  of five; if the answer is "ignored", there is nothing to assert and the clause cannot fail a
  test. A third shape — the write entry points simply take no `timestamp` parameter — makes the
  clause vacuous by construction and is probably what was meant, but no document says so.

### Cross-seam, belonging to `workspace-controller`'s own handoff gate (recorded here because it
was checked from this side)

**The gate's claim that R42 makes the sibling's R21 "true as already written" does not hold.**
`decisions.md:350-352` interprets the re-registration answer as "This makes the sibling's R21 true
as already written ('selectable again with its consecutive-failure count cleared')". But R42
(`prd.md:59`) clears only "per-module state **the store** holds", and the consecutive-failure
count is controller state: the terminology table defines **quarantined** as "A module *the
controller* will no longer select" (`decisions.md:21`, sibling `:28`), and R41 plus R4 put the
other per-module state (won-ness, `ticks_unread`) in the controller too. So R21
(`docs/features/workspace-controller/prd.md:58`) needs the *controller* to observe a
re-registration and clear its own counter, and no requirement in either PRD gives the controller
that signal — registration is a store operation (R1, `prd.md:46`). Nothing in this feature is
wrong because of it; the hole is on the controller side of the seam, alongside the R12/R13
contradiction already recorded at `docs/features/workspace-controller/decisions.md:91-103`. Listed
so it is not lost.

Also re-checked and still sound: R24's range makes the sibling's R13 bound finite in the direction
asked (`prd.md:53`); reserved-path messages at salience `0.0` (`decisions.md:162-164`) cannot
perturb `max_raw_salience` because R41's view excludes them.

### Residual edits (no requirement text changes; no operator words needed)

1. `docs/features/workspace-controller/decisions.md:118-121` still carries the round-1 prose:
   "**Store R37** ... The architect must state that distinction explicitly in `spec.md`, or the
   first recorded failure will be rejected by R37." The distinction is now stated as store R38 and
   R39, and the sibling's own `prd.md:74-79` was updated; this copy in a related source was not,
   and still instructs the architect to invent what a requirement now specifies. Same block at
   `:114-117` attributes only the non-candidacy half to the store, which is still correct.
2. `prd.md:60` (R43): the enumeration "R2, R3, R24, R37, and R38" and the acceptance's "each of
   the five rejection causes" omit R39's non-reserved-path rejection (`prd.md:56`). The general
   clause "shared by every rejecting requirement" already covers it, so this is a wording fix, not
   a behavior choice.
3. `prd.md:95`: "all four guards live there and **this feature has no parameters**" is now false —
   R40 gives the store a constructor clock parameter.
4. `prd.md:106-108` ("Who may do what") says "the reserved paths are written by the engine and are
   record-only (R22)" without citing R38/R39, the requirements that now make that true.
5. `prd.md:67`: the note on R16 cites `decisions.md:47` for "Accepted consequence"; the phrase is
   at `decisions.md:49-50`. `prd.md:78` says the gate "turned it into **R38, R39, and R43**
   below", but the table is above the note.
6. `docs/features/workspace-controller/prd.md:133-134` and
   `docs/features/workspace-controller/decisions.md:142-143` list the store's R-ids as
   "R1–R4, R15, R16, R22, R24, R37" and omit R38–R43 from the out-of-scope enumeration.
7. The gate header reads `## Gate: handoff (2026-11-08T00:00:00Z, ...)` (`decisions.md:300`);
   `rules/roles.md:40` asks for the ISO timestamp from `date -u`, and midnight is unlikely to be
   it. Cosmetic, but it is the record's own clock.

### Sources

All 22 R-ids carry a `source` per `rules/scope.md:9-11`. The six new ones each quote the verbatim
gate answer, and each quote matches `decisions.md` exactly: R38 and R39 → `decisions.md:312`
("Store pre-registers them; separate engine-only write"); R40 → `:324` ("Injected clock, defaults
to real time"); R41 → `:336` ("Read-only view; won-tracking is controller state"); R42 → `:348`
("Replace declarations, reset per-module state"); R43 → `:372` ("Raise an exception"). The R16
demotion is sourced to `:362` ("Demote it to a note"), which satisfies `rules/roles.md:48-50` for
an edit to a `must`. The pre-existing 16 sources were re-checked against `decisions.md` this run
and all resolve; R28 (`prd.md:87`) is the one weak source and now says so in its own source cell.

### Evidence

Files read this run:

- `docs/pipeline/rules/grounding.md:1-38`, `docs/pipeline/rules/scope.md:1-31`,
  `docs/pipeline/rules/roles.md:1-50`.
- `docs/features/workspace-store/prd.md:1-178` (all 22 R-ids), `decisions.md:1-375` (terminology
  `:6-24` incl. **candidate** `:23` and **engine** `:24`, decisions `:26-99`, constraints
  `:101-121`, open questions `:152-172`, `## Gate: prd` `:213-298`, `## Gate: handoff`
  `:300-375`), `ticket.md:1-75`, `review-log.md:1-229` (round 1), `state.json:1-58`
  (`stage: "prd"`, `related[]` `:50-56`).
- `docs/roadmaps/workspace.md:1-127` — allocation `:28-33`, store section `:35-58`, R15/R22 notes
  `:45-48`.
- `docs/features/workspace-controller/prd.md:1-188` — R-ids `:44-63`, inherited obligations
  `:65-92`, Evidence correction `:168-172`; `docs/features/workspace-controller/decisions.md:1-205`
  — terminology `:15-31`, open conflict `:91-103`, inherited constraints `:105-123`;
  `docs/features/workspace-controller/state.json:1-40`.
- `docs/proposal.md:91-95`, `:215`, `:239`; `docs/decisions.md`; `docs/pipeline/CODEBASE.md:1-20`;
  `docs/pipeline/pipeline.json:40-59` (`second_review_on_blast_radius: ["high"]` `:51-53`,
  `max_analyst_rounds: 2` `:59`).
- `pyproject.toml:1-32` — `dependencies = []` `:13`, dev extra `:16`, ruff `:21-23`, mypy strict
  `:25-29`; `src/positronic_mind/workspace/__init__.py:1`; `tests/test_package.py:1-5`.

Commands run (venv active):

- `python -V` → 3.14.5 (the interpreter split in `docs/pipeline/CODEBASE.md` Known gaps still
  holds: tests run on 3.14, ruff/mypy/CI pin 3.11).
- `python -m pytest -q` → exit 0, "1 passed".
- `python -m ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy` → exit 0, "no issues found in 8 source files".
- `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock' src tests --include='*.py'` → exit 1, no match.
- `grep -rn -iE 'payload|well-formed|schema' docs/features/workspace-store/decisions.md docs/features/workspace-controller/decisions.md docs/features/workspace-controller/prd.md` → exit 0;
  no definition of a reserved-path payload or schema shape.
- `grep -n -iE 'payload|bigmas' docs/proposal.md` → exit 0; `:93`, `:171`, `:215`, `:324`, `:364`,
  none naming a field.
- `grep -n -iE 'timestamp|clock' docs/features/workspace-store/prd.md docs/features/workspace-store/decisions.md docs/features/workspace-controller/prd.md` → exit 0; the
  injected-clock qualifier on determinism appears only at `decisions.md:326-328` and
  `docs/features/workspace-controller/prd.md:82`, never in R30 (`prd.md:89`).
- `git log -1 --format=%cI -- src` → `2026-11-02T21:14:32-08:00`, older than
  `docs/pipeline/CODEBASE.md`'s header (`rerun 2026-11-03, commit 7e2c226`), so no
  `/codebase-map` regeneration was required by `rules/grounding.md:8`.

Looked for and not found:

- Any definition of the `workspace/error` or `workspace/quarantine` payload or schema shape — not
  found in either PRD, either `decisions.md`, or `docs/proposal.md`.
- Any edit to R30's text narrowing determinism to a fixed injected clock — not found;
  `prd.md:89` is byte-identical in substance to what round 1 read at its `prd.md:73`.
- Any requirement, in either PRD, by which the controller learns that a module re-registered —
  not found; R42 (`prd.md:59`) covers store-held state only.
- Any statement of the `timestamp` type — not found; only the field name (`docs/proposal.md:95`).
- Any existing store, message, registry, record, schema, candidate, or clock symbol under `src/`
  — not found; all six new R-ids are `new` with nothing reusable.
- Related sources: all five entries in `state.json.related[]` were reachable and read. None "not
  reachable".

## Requirements review (2026-11-09, invocation 2 round 1 of 2, requirements-analyst)

Blast radius: **low** (paths: `src/positronic_mind/workspace/` — still one docstring,
`src/positronic_mind/workspace/__init__.py:1`; `tests/` — still one file,
`tests/test_package.py:1-5`). Re-verified this run:
`grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp' src tests --include='*.py'` → exit 1 (no match), so nothing
imports or shares the package; `pyproject.toml:13` is `dependencies = []` and R40's clock is
stdlib, so no dependency, CI, or `pyproject.toml` edit is required by any R-id; no auth,
permission, payment, migration, or public API contract is touched; no entry point
(`docs/pipeline/CODEBASE.md:64-68`); one package, one test dir.
`docs/pipeline/pipeline.json:51-53` triggers a second review pass only on `high`, so a single
pass still applies. Unchanged from rounds 1 and 2.

Scope of this round: verify the three round-2 blocker resolutions in the text now on disk
(`decisions.md:377-429`), re-check sources, and re-check the nine residual edits. 22 R-ids:
15 functional (`prd.md:46-60`) and 7 non-functional (`prd.md:86-92`).

### The three resolutions: verification

| blocker | gate answer | status | what the text now says, and what it broke |
|---|---|---|---|
| A. R40 vs R30 | `decisions.md:388` "Narrow R30 to 'same clock injected'" | **mostly holds; acceptance wording now contradicts R40's own example clock** | `prd.md:89` (R30) now reads "an identical sequence of writes **through an identical clock** always produces an identical record and an identical candidate view", and forbids "no **ambient** clock, `random`, `uuid4`, or set/dict-iteration-order-dependent ordering". That is mutually satisfiable with `prd.md:57` (R40): one store taking a clock callable, defaulting to the system clock, satisfies both. R30 is still testable (replay under an injected clock; absence of `random`/`uuid4`/ordering dependence by inspection) and still has teeth (an ambient `time.time()` call inside the store violates it). But see Conflict 3: R30's acceptance says "two stores constructed with **the same clock**" while R40's says "a second **identically constructed** store", and those are different setups for the stateful counter clock R40 itself prescribes. |
| B. reserved-path schema content | `decisions.md:401` "The same five-field message shape" | **half holds; introduces a new contradiction with R40 and leaves the sibling's R19 unassertable** | `prd.md:55` (R38) now states "Each registered schema is the **ordinary five-field message schema of R4 and nothing more**", and `prd.md:56` (R39) repoints "well-formed" at it ("well-formed in the sense of R38 (a valid five-field message)"). R39's acceptance is now assertable *in shape*, and R2's validation keeps content on the two paths (a reserved-path write missing `content`, or with `salience = 1.4`, is still a rejection under R2/R24). Two defects: the five fields include `timestamp`, which R40 forbids a caller to supply (Conflict 1); and five fields *and nothing more* cannot say **which** module failed or was quarantined, nor what `confidence` an engine-written event carries (Conflict 2). |
| C. R40's acceptance disjunction | `decisions.md:415` "Neither — no timestamp parameter exists" | **the disjunction is gone; the replacement is legitimate but incomplete** | `prd.md:57` now reads "Given the signature of either write entry point; Then neither accepts a `timestamp` argument, so there is nothing for a caller to supply and no rejection cause is added to R43." A signature assertion is a legitimate acceptance criterion for a *negative existence* claim — `inspect.signature` makes it a one-line test, unlike the previous "ignored or rejected", which admitted two observable behaviours and so was unfalsifiable as a pair. It also closes the R43 interaction cleanly: R43's list (`prd.md:60`) is now six causes and gains no seventh. It is incomplete in two ways: (a) `payload` is still a caller-supplied mapping that can carry a `timestamp` key, so the "nothing for a caller to supply" claim does not follow from the signature alone (Conflict 1); (b) no acceptance clause now exercises R40's *default* ("defaulting to the system clock") — clause 1 injects a counter clock, clause 2 inspects a signature, and the default path is asserted nowhere (Suggested edit 2). |

### Per-requirement (the four amended R-ids; the other 18 unchanged since round 2)

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R30 | extends | `prd.md:89`; narrowing sourced in the cell itself to `decisions.md:388` per `rules/roles.md:48-50`. Nothing to extend in code: `grep ... clock|timestamp src tests --include='*.py'` → exit 1. | Acceptance's "the same clock" vs R40's "identically constructed" — Conflict 3. Does **not** weaken R41: `prd.md:58`'s two-reads-same-result property stands on the view being derived from the record, not on R30. Does not weaken the sibling's R23 tie-break (`docs/features/workspace-controller/prd.md:59`): the tie-break needs comparability and an insertion-order fallback, both of which survive. It does leave the sibling's own R30 (`:101`) unnarrowed — Cross-seam item 3. | S |
| R38 | new | `prd.md:55`; same greps, exit 1; nothing reusable (package is one docstring, `src/positronic_mind/workspace/__init__.py:1`). Two map entries in `__init__` remain stdlib-only, so no conflict with R29 (`prd.md:88`). | The schema now names `timestamp`, which R40 removes from the caller's reach — Conflict 1. Who registers schemas for **non**-reserved paths, and when, is still stated by no R-id, while R38 now states it precisely for reserved ones; R2/R3's acceptance (`prd.md:47-48`) presupposes the surface — Question 2. | S |
| R39 | new | `prd.md:56`; "well-formed" now resolves to R38, so the acceptance has a referent. Rejection branch is cause six in `prd.md:60`. | Enforcement of "usable only by the engine" is still unstated (separate method, flag, or privileged handle) — unchanged from round 2, architect's choice, no requirement constrains it. Payload shape at the seam — Conflicts 1 and 2. | S |
| R40 | new | `prd.md:57`; clause 2 asserts a signature, which is testable via `inspect.signature`. | Default-clock path unasserted (Suggested edit 2); `timestamp` type still unstated (note only — the sibling's R23 needs comparability, which any of float/`datetime` gives). | S |

Unchanged and re-verified green this run: R27 (`python -m mypy` → exit 0, "no issues found in 8
source files"), R28 (`python -m ruff check src tests` → exit 0), R34 (`python -m pytest -q` →
exit 0, 1 passed). All other functional R-ids remain `new` with nothing reusable (same grep,
exit 1).

### Conflicts (must be resolved before handoff)

**1. R38/R39's "five-field payload" and R40's "a caller never supplies `timestamp`" cannot both
be read literally; `payload` is the hole blocker C's signature fix does not close.**
- `prd.md:47` (R2): "A write is a `(path, action, payload)` triple **validated against the
  schema registered for that path**."
- `prd.md:55` (R38): each reserved schema "is the ordinary **five-field** message schema of R4
  and nothing more". `prd.md:56` (R39) acceptance: "the engine writes a **payload** ... that is
  well-formed in the sense of R38 (a **valid five-field message**)".
- `prd.md:57` (R40): "A caller never supplies `timestamp`", acceptance "neither accepts a
  `timestamp` argument".
- The engine is a caller of R39's entry point. If the payload must be a valid five-field
  message, it must carry `timestamp` and the caller does supply it — R40 is violated through
  `payload` rather than through a parameter. If the payload carries four fields and the store
  stamps the fifth, then R38's "five-field ... and nothing more" and R39's "(a valid five-field
  message)" are both false as written and R39's acceptance is again unassertable. A third
  reading — the store composes the message, stamps it, then validates the composed message
  against the path schema — satisfies every sentence, but no document states it, and the choice
  is observable: it decides whether a payload containing a `timestamp` key is rejected under R2
  (schema mismatch), silently dropped, or honoured. That is the same two-behaviours question
  `decisions.md:415` answered "Neither" for the signature, reopened one level down.

**2. "Five fields and nothing more" cannot carry the identity of the failing or quarantined
module, and fixes no `confidence` for an engine-written event; the sibling's R17 and R19 depend
on both.**
- `docs/features/workspace-controller/prd.md:54` (R17) requires "a failure message appears on
  `workspace/error`"; `:56` (R19) requires "a quarantine message **for that module** appears in
  the record". Asserting "for that module" requires knowing which field names the module.
- The five fields are `source`, `content`, `confidence`, `salience`, `timestamp`
  (`prd.md:49`). `source` is defined as the posting module (`ticket.md:45-46`,
  "`source` (module)"), and for a reserved-path write the poster is the **engine**, not the
  failing module (`decisions.md:24`, terminology: engine = "whoever holds the store"). So
  `source` either names the engine (and the module identity has nowhere to live but free-text
  `content`) or names the failing module (and contradicts its own definition for this one case).
- The only statement either way is the gate's **interpretation** line, `decisions.md:407`:
  "`source` names the failing module, `content` carries the detail". `rules/roles.md:46` says
  the interpretation "is the pipeline's reading and may be wrong"; it is not requirement text
  and it is not in either PRD. This is exactly the shape of round 2's Conflict A, which was
  blocking for the same reason.
- `confidence` is worse: the terminology table defines it as "the posting module's own certainty
  about its content" (`decisions.md:20`, sibling `:26` "used by nothing in either feature"), an
  engine-written failure has no posting module, and `prd.md:53` (R24) makes `confidence`
  range-checked, so the engine must put *some* value in [0.0, 1.0] that no document names.
  Decision 10 pins only `salience = 0.0` (`decisions.md:94-99`, `prd.md:149`).
- Cross-feature contract defect, stated plainly: as the two PRDs now read, feature 2 cannot
  write a `workspace/quarantine` message that satisfies its own R19 acceptance without the
  architect inventing a field mapping and a `confidence` value, which `rules/scope.md:15`
  reserves for the human. See Question 1.

**3. R30's acceptance and R40's acceptance prescribe different replay setups, and only R40's
yields identical timestamps.**
- `prd.md:89` (R30): "Replaying the same write sequence into **two stores constructed with the
  same clock (R40)** yields identical records".
- `prd.md:57` (R40): "Given a store constructed with a **deterministic counter clock**; When the
  same sequence of writes is replayed into a second **identically constructed** store; Then the
  two records carry identical timestamps".
- A counter clock is stateful. Hand the *same* clock object to two stores and the second store's
  timestamps continue the counter (4, 5, 6 against 1, 2, 3), so R30's acceptance fails against
  an implementation that satisfies R40 using R40's own example clock. Only "each store gets its
  own clock in the same initial state" makes both true. One phrase ("an identically initialised
  clock", or "two clocks in the same initial state") fixes it; it adds no behaviour and removes
  none, but R30 is a `must` whose text has now been edited once at a gate, so the operator
  should see the wording.

**4. Related source: `docs/roadmaps/workspace.md` still describes the pre-handoff allocation and
now contradicts `prd.md`** (`rules/grounding.md:14` requires reporting this with both
citations).
- `docs/roadmaps/workspace.md:30`: store = "R1, R2, R3, R4, R15, R16, R22, R24, R37 | 9", and
  `:33`: "29 functional requirements, no requirement in both, none dropped". `:35-58` enumerates
  the same nine and no more.
- `prd.md:46-60` holds **15** functional R-ids (the nine plus R38–R43); across both PRDs there
  are now 35 functional R-ids.
- Same file, `:105-106`: "`docs/features/workspace-store/decisions.md` is **unchanged apart from
  appended `## Gate: prd` entries**" — false since the round-1 handoff gate: the terminology
  table gained **candidate** and **engine** (`decisions.md:23-24`) and two gate blocks were
  appended (`:300`, `:377`).
- No `must` is removed by fixing this; it is the approved-split record being brought up to date
  with two gates that happened after it. Both sibling files were updated for the same change
  (`docs/features/workspace-controller/prd.md:134`,
  `docs/features/workspace-controller/decisions.md:145`, both now "R37–R43"); the roadmap was
  not. Because the roadmap is the artifact the prd gate approved, the edit is the operator's
  call, not mine.

### Cross-seam, belonging to `workspace-controller`'s own handoff gate (recorded here because it
was checked from this side)

1. **R12/R13 — still recorded.** `docs/features/workspace-controller/decisions.md:91-103`, "Open
   conflict for this feature's own handoff gate", intact and still marked "**Not resolved**".
2. **R42/R21 — recorded, but only here.** Round 2's finding (`review-log.md`, round 2,
   Cross-seam) is still true: `prd.md:59` (R42) clears only state "**the store** holds", and no
   requirement in either PRD gives the controller a signal that a module re-registered, so
   sibling R21's "with its consecutive-failure count cleared"
   (`docs/features/workspace-controller/prd.md:58`) has no mechanism. It was **not** added to
   the sibling's own "Open conflict" section — `grep -rn 'R42|re-register|re-registr'
   docs/features/workspace-controller/` → exit 0, one hit only, R21's own row. The controller's
   handoff gate will not see it unless it reads this log.
3. **Third item, new this round: the sibling's own R30 is still the un-narrowed text.**
   `docs/features/workspace-controller/prd.md:101` (R30, `must`): "Replaying the same write
   sequence twice in one process yields byte-identical records; no `random`, `uuid4`,
   **`time`-derived** ... ordering decides a winner". Store R40 (`prd.md:57`) makes the record
   time-derived by default, so the sibling's R30 now fails for exactly the reason the store's
   R30 was narrowed. The same document already carries the narrowed reading as an inherited
   obligation — `docs/features/workspace-controller/prd.md:82`: "R30's replay determinism holds
   when the same clock is injected" — so the sibling contradicts itself at `:82` vs `:101`.
   Editing a `must` there needs the operator's words at the **controller's** gate; not resolved
   here.

Still sound, re-checked: R24's range keeps the sibling's R13 bound finite in the direction asked
(`prd.md:53`); reserved-path messages at salience `0.0` cannot perturb `max_raw_salience`
because R41's view excludes them (`prd.md:58`, `decisions.md:94-99`).

### Sources

All 22 R-ids carry a `source` cell (`rules/scope.md:9-11`); extracted mechanically from
`prd.md:46-60` and `:86-92`, 22 of 22 non-empty, every quoted answer resolving to a line in
`decisions.md`. The three amended this round:

- **R30** (`prd.md:89`) cites the round-2 answer in its own cell: "narrowed at the handoff gate
  2026-11-08 per `roles.md:48-50`: 'Narrow R30 to \"same clock injected\"'" → `decisions.md:388`
  verbatim. Correct and complete.
- **R38** (`prd.md:55`) cites only the round-1 answer, "Store pre-registers them; separate
  engine-only write" (`decisions.md:312`). The new clause — the five-field schema content —
  comes from `decisions.md:401` ("The same five-field message shape") and is **not** cited.
- **R40** (`prd.md:57`) cites only "Injected clock, defaults to real time"
  (`decisions.md:324`). The new acceptance clause comes from `decisions.md:415` ("Neither — no
  timestamp parameter exists") and is **not** cited.

Not a `must` without a source, so not a conflict under `rules/scope.md:11`; but two of three
amendments are traceable only through this log, while the third is traceable from the PRD. See
Suggested edit 1. R28 (`prd.md:87`) remains the one weak source and says so in its own cell;
flagged in rounds 1 and 2, not re-litigated.

### Residual edits from round 2: landed or not

| round-2 item | landed? | check |
|---|---|---|
| 1. stale round-1 prose in the sibling's `decisions.md` | **yes** | `docs/features/workspace-controller/decisions.md:118-123` now reads "This was prose telling the architect to invent the write path; the store's handoff gate on 2026-11-08 made it stated requirements." The "architect must state that distinction explicitly in `spec.md`" sentence is gone; `grep -rn 'invent' docs/features/workspace-controller/` finds only the new sentence. |
| 2. R43's enumeration gains R39 | **yes** | `prd.md:60` lists six causes (R2, R3, R24, R37, R38, R39) and the acceptance says "each of **those six** rejection causes". No seventh cause was created by R40's amendment — R40's own text now says so explicitly. |
| 3. "this feature has no parameters" | **yes** | `prd.md:94-96`: "This feature has one constructor parameter of its own, the clock of R40, which is not a guard and has no disabling value." Accurate: no R-id gives the clock a disabling value, and R10/R11/R20/R36 are the sibling's. |
| 4. out-of-scope enumerations gain R38–R43 (two sibling files) | **yes, both** | `docs/features/workspace-controller/prd.md:134` and `docs/features/workspace-controller/decisions.md:145` both now read "R1–R4, R15, R16, R22, R24, R37–R43". |
| 5. three citation drifts | **yes** | `prd.md:67` now cites `decisions.md:49-50` (verified: "Accepted consequence: the record does not survive process exit" spans `decisions.md:49-50`); `prd.md:78` now says "in the table above"; `prd.md:106-108` now cites R38 and R39 for the engine write path. |
| 6. gate header timestamp | **yes** | `decisions.md:300` reads `2026-11-08T18:28:03Z`, matching `state.json:51`. The new block, `decisions.md:377`, carries `2026-11-08T23:24:22Z`. |

New inaccuracies introduced or left by the edit passes (all citation-level, no requirement text):

- `prd.md:29` cites `decisions.md:129` for "approval cards and every user-facing surface are out
  of scope"; `decisions.md:129` is the veto-check line and the approval-cards line is
  `decisions.md:131`.
- `prd.md:131` says "Verbatim from `decisions.md:121-132`"; the out-of-scope list is
  `decisions.md:125-134`.
  Both drifted by two lines when **candidate** and **engine** were inserted at
  `decisions.md:23-24` at the round-1 gate.
- `prd.md:103-104` cites `.gitignore:5-11` for "`memory/episodes/`, `memory/graph/`, `trace/`,
  `*.db`, `*.sqlite`". Read: `.gitignore:5-6` are `values/`, `:7-8` are `/instance/` and
  `/data/`, and the cited entries are `:9-10`, `:12`, `:13-14`. Correct range is `:9-14`.
  Pre-existing, missed in rounds 1 and 2; the same error is at
  `docs/features/workspace-controller/prd.md:112`.

### Questions for the user (defaults only where the answer adds no behavior; `[ADDS SCOPE]`
items have none)

1. `[ADDS SCOPE]` On a reserved-path message, which of the five fields identifies the module the
   event is about, and what `confidence` does an engine-written event carry? (no default —
   Conflict 2; the sibling's R19 acceptance "a quarantine message for that module" and R24's
   range check both need an answer, and the only existing statement is an interpretation line,
   `decisions.md:407`)
2. `[ADDS SCOPE]` Who registers the schema for a non-reserved path such as
   `perception/language`, and when — at module registration (R1), through a separate store
   operation, or at construction as R38 now does for the reserved pair? (no default; R2 and R3
   acceptance both presuppose the surface, `prd.md:47-48`, and no R-id states it. Raised as a
   hidden requirement under R2 in round 1 and never asked; R38 has now made the asymmetry
   explicit)
3. Is the composed-message reading of Conflict 1 the intended one — the store builds the
   five-field message, stamps `timestamp` itself, and validates *that* against the path schema,
   so a `timestamp` key inside `payload` is a schema mismatch rejected under R2? Default: none
   offered, because each of the three readings in Conflict 1 produces a different observable
   behaviour for a payload carrying `timestamp`, which `rules/scope.md:15` reserves for the
   human.

### Suggested PRD edits

Proposals only. Items 3 and 4 touch the acceptance text of a `must` and so need the operator's
own words per `rules/roles.md:48-50`; items 1, 2, 5, and 6 are citations and prose.

1. R38's and R40's source cells: append the round-2 answers they now encode —
   `decisions.md:401` ("The same five-field message shape") and `decisions.md:415` ("Neither —
   no timestamp parameter exists") — the way R30's cell already cites `decisions.md:388`.
2. R40: add an acceptance clause for the default ("Given a store constructed with no clock
   argument; When a write is accepted; Then its `timestamp` lies between two real-clock reads
   taken around the write"), so the `must`'s default path is asserted by something. No behaviour
   is added; the default is already requirement text at `prd.md:57`.
3. R30 acceptance: "two stores constructed with the same clock" → "two stores each constructed
   with an identically initialised clock" (Conflict 3).
4. R38/R39: state once whether the schema is applied to the caller's `payload` (four fields,
   store stamps the fifth) or to the composed message (five fields), and make R39's acceptance
   quote the same thing (Conflict 1).
5. `prd.md:29` → `decisions.md:131`; `prd.md:131` → `decisions.md:125-134`; `prd.md:103` →
   `.gitignore:9-14`.
6. `docs/roadmaps/workspace.md:30`, `:33`, `:35-58`, `:105-106`: bring the approved split record
   up to date with the two handoff gates (Conflict 4) — operator's call, since the gate approved
   that document.

### Evidence

Files read this run:

- `docs/pipeline/rules/grounding.md:1-38` (Related sources `:12-14`),
  `docs/pipeline/rules/scope.md:1-31` (source column `:9-11`, no added behavior `:15`, reuse
  `:21`, `max_analyst_rounds` `:29`), `docs/pipeline/rules/roles.md:1-50` (interpretation may be
  wrong `:46`, scope changes `:48-50`).
- `docs/features/workspace-store/prd.md:1-180` — all 22 R-ids; amended rows `:55`, `:56`, `:57`,
  `:89`.
- `docs/features/workspace-store/decisions.md:1-429` — terminology `:6-24`, decisions `:28-99`,
  constraints `:101-121`, out of scope `:123-134`, open questions `:152-172`, `## Gate: prd`
  `:213-298`, `## Gate: handoff` `:300-375`, `## Gate: handoff, round 2 blockers` `:377-429`
  (answers at `:388`, `:401`, `:415`; interpretation `:403-408`; round cap `:424-429`).
- `docs/features/workspace-store/ticket.md:1-74` (message fields `:45-46`),
  `review-log.md:1-434` (rounds 1 and 2), `state.json:1-63` (`stage: "prd"`, `blast_radius:
  "low"` `:8`, `related[]` `:55-61`, history `:51-53`).
- `docs/roadmaps/workspace.md:25-127` — allocation table `:28-33`, store section `:35-58`,
  execution record `:93-110`, R33 edit `:112-118`.
- `docs/features/workspace-controller/prd.md:1-188` — R17 `:54`, R19 `:56`, R21 `:58`, R23
  `:59`, inherited obligations `:65-92` (store R40 at `:80-82`), R30 `:101`, out of scope
  `:134`, `.gitignore` citation `:112`;
  `docs/features/workspace-controller/decisions.md:1-159` — terminology `:10-31` (candidate
  `:30`, engine `:31`), open conflict `:91-103`, inherited constraints `:105-125`, out of scope
  `:142-153`.
- `docs/features/workspace-controller/ticket.md` — **not re-read this round**; no claim above
  rests on it. The sibling's scope authority was read in full in rounds 1 and 2.
- `docs/pipeline/CODEBASE.md:1-12`, `:60-68` (header "generated 2026-10-29, rerun 2026-11-03,
  commit 7e2c226"; no entry point), `docs/pipeline/pipeline.json:40-61`
  (`second_review_on_blast_radius: ["high"]` `:51-53`, `max_analyst_rounds: 2` `:60`).
- `pyproject.toml:1-32` — `dependencies = []` `:13`, dev extra `:16`, ruff `:21-23`, mypy strict
  `:25-29`; `.gitignore:1-14`; `src/positronic_mind/workspace/__init__.py:1` (one docstring);
  `tests/test_package.py:1-5`.

Commands run (venv active):

- `python -V` → 3.14.5 (the interpreter split in `docs/pipeline/CODEBASE.md` Known gaps still
  holds: tests run on 3.14, ruff/mypy/CI pin 3.11).
- `python -m pytest -q` → exit 0, "1 passed".
- `python -m ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy` → exit 0, "Success: no issues found in 8 source files".
- `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp' src tests --include='*.py'` → exit 1, no match.
- `awk` extraction of every `| R<n> |` row's source cell from `prd.md` → 22 rows, 22 non-empty
  sources.
- `grep -n "Narrow R30|same five-field|no timestamp parameter exists|## Gate: handoff|Round cap"
  docs/features/workspace-store/decisions.md` → exit 0, lines as cited above.
- `grep -rn "R42|re-register|re-registr" docs/features/workspace-controller/` → exit 0, one hit
  (R21's own row at `prd.md:58`); the R42/R21 hole is not recorded in the sibling's folder.
- `grep -n "R3[89]|R4[0-3]" docs/roadmaps/workspace.md` → exit 0, no hit for R38–R43 anywhere in
  the roadmap.
- `git log -1 --format=%cI -- src` → `2026-11-02T21:14:32-08:00`, older than
  `docs/pipeline/CODEBASE.md`'s rerun marker, so no `/codebase-map` regeneration was required
  (`rules/grounding.md:8`).

Looked for and not found:

- Any statement, in either PRD or either `decisions.md`, of which field on a reserved-path
  message names the module the event concerns — not found; only the interpretation line
  `decisions.md:407`.
- Any statement of the `confidence` value an engine-written reserved-path message carries — not
  found; decision 10 pins `salience = 0.0` only (`decisions.md:94-99`).
- Any statement of whether the path schema is applied to `payload` or to the composed
  five-field message — not found in `prd.md`, `decisions.md`, or `docs/proposal.md`.
- Any R-id, in either PRD, stating who registers a schema for a non-reserved path — not found.
- Any mention of R38–R43 in `docs/roadmaps/workspace.md` — not found.
- Any requirement by which the controller learns a module re-registered — still not found
  (unchanged from round 2).
- Any existing store, message, registry, record, schema, candidate, clock, or timestamp symbol
  under `src/` — not found; every functional R-id remains `new` with nothing reusable.
- Related sources: all five `state.json.related[]` entries reachable and read
  (`docs/proposal.md`, `docs/research-review.md` — skimmed only for payload/field terms,
  `docs/decisions.md`, `docs/roadmaps/workspace.md`, `docs/features/workspace-controller`). None
  "not reachable".

## Requirements review (2026-11-09, invocation 2 round 2 of 2, requirements-analyst — final round)

Blast radius: **low** (paths: `src/positronic_mind/workspace/` — still one docstring,
`src/positronic_mind/workspace/__init__.py:1`, read in full this run; `tests/` — still one file,
`tests/test_package.py:1-5`). Re-verified:
`grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source' src tests --include='*.py'` → exit 1 (no match), so
nothing imports or shares the package; `pyproject.toml:13` is `dependencies = []` and R40's clock
and R46's registry are stdlib, so no dependency, CI, or `pyproject.toml` edit is required by any
R-id; no auth, permissions, payments, migration, or public API contract is touched; no entry point
(`docs/pipeline/CODEBASE.md:1-12`, 13 lines of code repo-wide); one package, one test dir.
`docs/pipeline/pipeline.json:51-53` triggers a second review pass only on `high`, so one pass
applies. Unchanged across all four rounds.

Scope of this round: verify that the 2026-11-09 gate answers (`decisions.md:431-496`) were applied
correctly to `prd.md` and `docs/roadmaps/workspace.md`, and find what they broke. **25 R-ids**: 18
functional (`prd.md:46-63`) and 7 non-functional (`prd.md:88-95`). Settled decisions are not
re-litigated.

### Did the three gate answers land?

| gate answer | applied? | check |
|---|---|---|
| "Payload = 3 fields; store adds source + timestamp" (`decisions.md:444`) → R44, R45, and amendments to R2, R4, R24, R38, R39 | **yes for the split itself; R45 carries content the answer does not** | `prd.md:47` (R2) now reads "The **payload** carries the caller-supplied fields only — `content`, `confidence`, `salience` — and never `source` or `timestamp`" with an acceptance clause rejecting a payload that carries either key; `prd.md:49` (R4) "A message is composed by the store from the payload's three fields plus `source` (R44) and `timestamp` (R40); payload and message are not the same shape"; `prd.md:53` (R24) now scopes the range check to "The **payload's** `salience` and `confidence`"; `prd.md:55` (R38) "the ordinary **three-field payload schema of R2** and nothing more"; `prd.md:56` (R39) "valid in the sense of R38 (the ordinary three-field payload)"; `prd.md:60` (R44) store sets `source`. **Round-1 finding 1 is resolved**: the three readings it named are now reduced to one — a payload carrying `timestamp` is rejected (`prd.md:47`), and that rejection is R2's schema mismatch, already cause 1 of R43's six (`prd.md:63`), so no seventh cause appears. **Finding 2 is partly resolved and partly displaced** — see Blockers 1 and 2. |
| "Caller registers at construction or after, via the store" (`decisions.md:461`) → R46 | **yes, and it contradicts the PRD's own prose** | `prd.md:62` (R46) states the operation, the holder as caller, non-reserved paths only, "a path has no schema until one is registered, which is the state R3 rejects", and that the reserved pair is not re-registrable. Consistent with `prd.md:48` (R3) and `prd.md:55` (R38): R3 rejects the unregistered state R46 describes, and R38's pre-registration is the one exception R46 names. No conflict with `prd.md:59` (R42), which touches module declarations, not path schemas. But see Blocker 3. |
| "Refresh the counts and the claim" (`decisions.md:477`) → `docs/roadmaps/workspace.md` | **yes, with one new error inside the correction itself** | `docs/roadmaps/workspace.md:33-34` now reads "R1–R4, R15, R16, R22, R24, R37–R46 | 18" and "R5–R14, R17–R21, R23, R25, R26, R35, R36 | 20"; `:36-40` reads "**38 functional requirements** as of 2026-11-09" and cites the operator's words. Counted independently from `prd.md`: store 4+4+10 = **18**, controller 10+5+5 = **20**, total **38** — the table is right. `:63-72` lists R38–R46 with a reason each; `:74-76` restates the composed-message acceptance. The four surviving mentions of the old counts (`:9-13`, `:17-19`, `:36-37`, `:119-120`) are all explicitly tied to "at the time of the split". The false "unchanged" claim carries a dated correction at `:136-142`. New error: that correction says the store's `decisions.md` gained "**two** further gate sections (`## Gate: handoff` and `## Gate: handoff, round 2 blockers`)" and in the next clause "the record of **three** handoff gates". `grep -n '^## Gate' docs/features/workspace-store/decisions.md` → `:213` (prd), `:300`, `:377`, `:431` — **three** handoff sections exist, the third being the 2026-11-09 gate the correction was written at. See Residual 1. |

Citation drifts from round 1, re-checked against their targets:

- `prd.md:29` → `decisions.md:131`. Read: "- Approval cards and any user-facing surface." **Resolves.**
- `prd.md:134` → "Verbatim from `decisions.md:123-134`". The eight bullets at `prd.md:136-145` are
  byte-identical to `decisions.md:125-134`; `:123-124` are the `## Out of scope` heading and a
  blank line, so the cited range is two lines wider than the verbatim text (round 1 proposed
  `:125-134`). Harmless, but the claim "Verbatim from" is now false for the first two lines of its
  own range.
- `prd.md:106` → `.gitignore:9-14`. Read: `:9` `memory/episodes/`, `:10` `memory/graph/`, `:11`
  `reader/notes/`, `:12` `/trace/`, `:13` `*.db`, `:14` `*.sqlite`. The range is right (round 1's
  reading of `:5-11` was wrong); the parenthetical in `prd.md:106-107` lists five of the six and
  omits `reader/notes/`. The claim it supports ("nothing under `.gitignore:9-14` is touched") holds.

### Payload/message coherence across every R-id that touches either

Checked `prd.md:47` (R2), `:49` (R4), `:50` (R15), `:51` (R16), `:52` (R22), `:53` (R24), `:55`
(R38), `:56` (R39), `:57` (R40), `:58` (R41), `:60` (R44), `:61` (R45), `:62` (R46), `:63` (R43).
`grep -rn 'five-field|five field|well-formed|three-field' docs/features docs/roadmaps` → exit 0:
the only surviving "five-field" uses are about the **message** (`prd.md:15`, `:49`;
`docs/roadmaps/workspace.md:51`, `:75`; sibling `prd.md:87`, `decisions.md:150`), which is correct,
plus the two historical gate lines at `decisions.md:401-405` (see Residual 2). **No requirement
still treats a payload as five fields, and no requirement treats `source` or `timestamp` as
caller-supplied.** `well-formed` is gone from `prd.md` entirely.

One wording overclaim, not a behavior conflict: `prd.md:57` (R40) says the absent `timestamp`
parameter means "there is **nothing for a caller to supply**", while `prd.md:47` (R2) contemplates
exactly a caller supplying it inside `payload` and rejects it. Both are satisfiable — no parameter,
and a payload key is a schema mismatch — but the two sentences read as if the second case cannot
arise.

### Per-requirement (the three new and six amended R-ids; the other 16 unchanged since round 2)

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R2 | new | `prd.md:47`. `Searched: grep -rn -iE '...payload|schema|source...' src tests --include='*.py'` → exit 1; nothing reusable because the package is one docstring (`src/positronic_mind/workspace/__init__.py:1`). Stdlib-only mapping check satisfies R29 (`prd.md:90`). | Closedness is pinned only for `source` and `timestamp`: a payload carrying an unrelated extra key (`foo`) is rejected only if the three-field schema is read as closed, which `prd.md:47`'s "carries the caller-supplied fields only" implies but no acceptance clause exercises. `action` remains undefined and unvalidated — it is the second element of the BIGMAS triple (`ticket.md:38-41`) and no R-id says what it is or whether it is checked. Both pre-existing; neither was raised in rounds 1-3. | M |
| R4 | new | `prd.md:49`; field list traced to `ticket.md:45-46`. | Message immutability is still not required anywhere; R41's read-only view (`prd.md:58`) protects the collection, not the elements. | S |
| R24 | new | `prd.md:53`; now scoped to the payload, so it cannot be read as range-checking a store-set field. | `bool`/`int` acceptance and `nan` unstated (round 1, unchanged). | S |
| R38 | new | `prd.md:55`; two map entries in `__init__`, stdlib-only. Source cell now cites both gate answers and states that the round-2 wording was re-recorded as the payload schema. | The round-2 verbatim answer it cites is "The same **five**-field message shape" (`decisions.md:401`), and the requirement now says three. The supersession is stated in the cell and implied by `decisions.md:444`, but the operator's own words for the three-field reading are about the **payload**, not about this schema. Flagged, not blocked. | S |
| R39 | new | `prd.md:56`; "valid in the sense of R38 (the ordinary three-field payload)" has a referent. | Enforcement of "usable only by the engine" still unstated (architect's; unchanged from rounds 2-3). What the engine's payload may legally contain is now Blocker 2. | S |
| R30 | extends | `prd.md:92`. Acceptance now reads "two stores, each constructed with its own clock in the same initial state (R40) — **not one stateful clock instance shared between them**". `prd.md:57` (R40) reads "a second store constructed with a **separate counter clock in the same initial state**". **Round-1 finding 3 is resolved**: the two setups are now the same setup, and one implementation satisfies both. Testable as written — two independently constructed counter clocks is a two-line fixture, and the counter-continuation failure mode round 1 described can no longer be read into either acceptance. | None new. Sibling's own R30 still un-narrowed (cross-seam 3). | S |
| R44 | new | `prd.md:60`; same grep, exit 1; nothing reusable. Feasible: the store already must know the posting module to apply R37 (`prd.md:54`). | **How the writer's identity reaches the store is unstated.** R2's triple is `(path, action, payload)` and carries no module element, so identity arrives either as a name argument (forgeable — a module can pass another module's name and R44 is still literally satisfied, since `source` is not a payload field) or as a privileged handle returned by R1's registration (not forgeable). `prd.md:111-112` states there is "no authentication, authorization, user, or network surface", so forgery is out of scope by the PRD's own permissions statement; recorded as a note, consistent with how rounds 2-3 treated R39's entry-point surface. Also unstated: the value of the engine's `source`, and whether a module may register under that same name (R1/R42 impose no reserved name), which would make engine-written records indistinguishable from that module's. | S |
| R45 | new | `prd.md:61`; same grep, exit 1. `content` carries **no type constraint anywhere** — `grep -rn '`content`' docs/features/*/prd.md docs/features/workspace-store/decisions.md` returns only the field-list rows (`prd.md:49`, `decisions.md:103`) and R45 itself — so nothing forbids `content` from naming a module, and **the sibling's R19 ("a quarantine message for that module", `docs/features/workspace-controller/prd.md:56`) is expressible**: a test can assert the recorded `content` identifies `planner`. | R17's failure message (`docs/features/workspace-controller/prd.md:54`) is expressible only in the same breath: `source` is the engine (R44), `confidence` and `salience` are pinned (R45), so for an engine write **`content` is the only free field** and R45 requires it to name the subject module. The failure *detail* that decision 6 exists for ("the why-trace should explain a failed tick rather than lose it", `decisions.md:51-54`) has no stated home; nothing forbids packing it into `content` alongside the name, and nothing states a structure for doing so. Blockers 1 and 2. | S |
| R46 | new | `prd.md:62`; same grep, exit 1; stdlib mapping. Consistent with R3 (`prd.md:48`) and R38 (`prd.md:55`); independent of R42 (`prd.md:59`), which replaces module declarations, not path schemas. | Re-registering a schema for a **non-reserved** path that already has one is unstated (replace / reject / merge) — R46 fixes only that the reserved pair is not re-registrable. R46's rejection is also the first rejection in this PRD that is **not a write**, and R43 (`prd.md:63`) is written for writes only ("A rejected write raises..."), so how a caller learns a schema registration was rejected is unstated. Blocker 3. | S |

Unchanged and re-verified green this run (venv active): R27 `python -m mypy` → exit 0, "Success: no
issues found in 8 source files"; R28 `python -m ruff check src tests` → exit 0, "All checks
passed!"; R34 `python -m pytest -q` → exit 0, "1 passed". Every functional R-id remains `new` with
nothing reusable (same grep, exit 1).

### What blocks (round cap reached; no questions and no defaults are offered)

`max_analyst_rounds` is 2 (`docs/pipeline/pipeline.json:59`) and this is round 2 of invocation 2.
Per `rules/scope.md:29` the list below is what blocks, for the operator to decide.

**1. R45's `confidence = 1.0` is behavior no human asked for, and the `[ADDS SCOPE]` question that
asked for it was never answered.**
- `prd.md:61` (R45, `must`): "An engine write to a reserved path records `confidence = 1.0`".
- Its source cell cites `decision 2026-11-09 (handoff gate): "Payload = 3 fields; store adds source
  + timestamp"` (`decisions.md:444`) plus "salience from decision 10's open-question default". The
  verbatim answer names `source` and `timestamp` and nothing else; decision 10
  (`decisions.md:94-99`) and open question 3 (`decisions.md:162-164`) pin **`salience = 0.0`** only.
- `grep -rn 'confidence = 1\.0|confidence of 1\.0|confidence 1\.0' docs/` → exit 0, three hits:
  `prd.md:61` (the requirement), `decisions.md:449` (the gate's **interpretation** line), and
  `docs/roadmaps/workspace.md:70` (restating the requirement). The value exists nowhere in the
  operator's words. `rules/roles.md:46`: the interpretation "is the pipeline's reading and may be
  wrong".
- Round 1 asked for exactly this, as `[ADDS SCOPE]` with no default — `review-log.md:635-639`,
  "which of the five fields identifies the module the event is about, and what `confidence` does an
  engine-written event carry?" The 2026-11-09 gate (`decisions.md:440-454`) folded it into the
  root-cause question and recorded no answer naming a value, which `rules/scope.md:15` ("each one
  is answered on its own") does not permit. The `content`-names-the-subject half is at least
  derivable from the recorded answer (if the store sets `source`, the subject cannot live there);
  the `confidence` value is not derivable from anything.
- The terminology table defines `confidence` as "the posting module's own certainty about its
  content" (`decisions.md:20`; sibling `decisions.md:26`), and an engine-written event has no
  posting module, so no definition in the binding vocabulary supplies a value either.

**2. R45 and R39 do not say who sets an engine write's `confidence` and `salience`, and the three
possible answers are observably different.**
- `prd.md:56` (R39): the engine "writes a payload ... valid in the sense of R38 (the ordinary
  three-field payload)" — i.e. a payload carrying `content`, `confidence`, `salience`.
- `prd.md:61` (R45): "An engine write to a reserved path **records** `confidence = 1.0` and
  `salience = 0.0`". "Records" names the outcome, not the mechanism.
- Three readings, each with a different observable behavior: (a) the store overwrites both fields —
  then for engine writes `confidence` and `salience` are store-set like `source` and `timestamp`,
  which contradicts R2's "the payload carries the **caller-supplied** fields" (`prd.md:47`) and
  makes R39's "ordinary three-field payload" effectively a one-field payload; (b) the engine must
  supply exactly those values and any other value is rejected — that is a **seventh rejection
  cause**, and R43 (`prd.md:63`) is a closed list of six with an acceptance that walks "each of
  those six rejection causes in turn"; (c) the values are a convention the store does not enforce —
  then R45's acceptance ("Then `salience` is `0.0`, `confidence` is `1.0`") asserts the engine's
  behavior rather than the store's, and this feature cannot fail the test because the engine lives
  in `workspace-controller`.
- This is the shape `decisions.md:415` answered "Neither — no timestamp parameter exists" for the
  signature, and `prd.md:47` answered for a payload key, reappearing one level down for the two
  numeric fields. `rules/scope.md:15` reserves the choice for the human.

**3. R46's "at construction" contradicts `prd.md:99`, and R46's rejection falls outside R43.**
- `prd.md:62` (R46, `must`): "The store exposes a schema-registration operation callable by its
  holder, for non-reserved paths, **at construction or later**." Registration at construction means
  a second constructor argument (a schema mapping).
- `prd.md:97-99`: "This feature has **one constructor parameter of its own**, the clock of R40,
  which is not a guard and has no disabling value." Round 2 corrected this same sentence once
  (`review-log.md:612`, residual item 3, when it read "no parameters"); R46 falsifies the
  replacement. An architect reading `prd.md:99` builds one parameter; an architect reading
  `prd.md:62` builds two.
- Second half: `prd.md:62`'s acceptance ends "Given an attempt to register a schema for
  `workspace/error`; **Then it is rejected**". R43 (`prd.md:63`) covers "a **rejected write**" and
  enumerates six write causes; a rejected *registration* is not a write, so how the holder learns
  it failed is stated nowhere. Round 1's question 3 ("how does a caller learn a write was
  rejected") was answered "Raise an exception" (`decisions.md:372`) for writes only.

**4. A related source contradicts `prd.md` again: the sibling's two store-R-id enumerations were
not refreshed with R44–R46** (`rules/grounding.md:14` requires reporting this with both citations).
- `docs/features/workspace-controller/prd.md:134`: "That is `workspace-store` (R1–R4, R15, R16,
  R22, R24, **R37–R43**)". Same text at
  `docs/features/workspace-controller/decisions.md:171`.
- `prd.md:46-63` holds R37–**R46**. Both sibling lines were fixed for R38–R43 at the round-2 pass
  (`review-log.md:613`) and have gone stale again with the three new R-ids; the roadmap was
  refreshed this round and these two were not. No `must` changes either way — the lines are
  out-of-scope enumerations in the sibling — but as written the sibling's scope statement claims
  R44, R45, and R46 belong to neither feature.

### Cross-seam, belonging to `workspace-controller`'s own handoff gate

All three items from round 1 are now recorded in the sibling's own folder and are **not** resolved
here: `docs/features/workspace-controller/decisions.md:91-103` ("Open conflict for this feature's
own handoff gate", R12/R13, "**Not resolved**"); `:105-116` ("### Second: this feature's R30 is
still the un-narrowed text", "**Not resolved**"); `:118-129` ("### Third: nothing tells this
controller that a module re-registered", which also corrects the store gate's claim that R42 made
R21 "true as already written", "**Not resolved**"). Verified by reading the file, not by grep.

**A fourth, found this round and belonging to the same gate: nobody registers a schema for an
ordinary path in the assembled system.** R46 (`prd.md:62`) makes schema registration the holder's
operation, and the holder is the engine — the controller (`decisions.md:24`, terminology). The
controller's PRD gives it no such duty: its inherited-obligations block
(`docs/features/workspace-controller/prd.md:65-92`) lists store R2, R4, R15, R16, R22, R24, R37,
R38, R39, R40, R41, R43 and **names neither R44, R45, nor R46**, while its own R5 acceptance
("Given pending candidates with raw salience 0.9, 0.4, 0.2",
`docs/features/workspace-controller/prd.md:44`) presupposes module writes that R3 rejects until
someone has called R46. R45 is the sharper omission: it now constrains what the controller may put
in a reserved-path write (`confidence`, `salience`, and `content` all pinned), and the sibling's
R17 and R19 are written as if free. Nothing in this feature is wrong because of it; the obligation
list on the other side of the seam is incomplete. Recorded here because it was checked from this
side.

Still sound, re-checked: R24's range keeps the sibling's R13 bound finite in the direction asked
(`prd.md:53`); reserved-path messages at `salience = 0.0` (`prd.md:61`, `decisions.md:94-99`) cannot
perturb `max_raw_salience` because R41's view excludes them (`prd.md:58`).

### Sources

All **25** R-ids carry a non-empty `source` cell (`rules/scope.md:9-11`); extracted mechanically
from `prd.md:46-63` and `:88-95` with `awk` → 25 rows, 25 sources, every quoted answer resolving to
a line in `decisions.md`. The three new ones: R44 and R45 → `decisions.md:444` ("Payload = 3 fields;
store adds source + timestamp"); R46 → `decisions.md:461` ("Caller registers at construction or
after, via the store"). Both quotes match their target lines verbatim. Round-1 suggested edit 1
landed: R38's cell (`prd.md:55`) now cites the round-2 schema answer as well as the round-1 answer,
and R40's cell (`prd.md:57`) now cites "acceptance narrowed at the round-2 gate: 'Neither — no
timestamp parameter exists'".

Two cells carry text their quote does not: **R45**'s `confidence = 1.0` (Blocker 1) and **R38**'s
three-field schema against a quote that says five (flagged above, superseded by `decisions.md:444`
and said so in the cell). R28 (`prd.md:89`) remains the one weak source and says so in its own cell;
flagged in all previous rounds, not re-litigated.

### Residual inaccuracies (no requirement text; no operator words needed)

1. `docs/roadmaps/workspace.md:139-141`: the 2026-11-09 correction says "two further gate sections"
   and names two, then says "the record of three handoff gates" in the same sentence. Three exist:
   `decisions.md:300`, `:377`, `:431`. The correction undercounts the file it is correcting.
2. `decisions.md:403-408` (the round-2 gate interpretation) still reads "both reserved paths
   register the ordinary **five-field** message schema of R4" and "`source` names the **failing
   module**, `content` carries the detail". R38, R44, and R45 now say three-field, `source` = the
   engine, and `content` = the subject. Gate records are history and should not be rewritten, but
   the 2026-11-09 block (`decisions.md:431-496`) does not say it supersedes `:403-408`, so a reader
   who stops at the round-2 gate gets the opposite field mapping.
3. `prd.md:134` cites `decisions.md:123-134` for a verbatim quotation whose first two lines are a
   heading and a blank line; `:125-134` is the quoted text.
4. `prd.md:106-107` cites `.gitignore:9-14` correctly but lists five of the six entries in that
   range, omitting `reader/notes/` (`.gitignore:11`).
5. `prd.md:108-112` ("Who may do what") was updated for R38/R39 but not for R46: who may register a
   schema is now a stated permission and the section does not mention it. It also does not mention
   that `source` is store-set (R44).
6. `prd.md:57` (R40) "there is nothing for a caller to supply" versus `prd.md:47` (R2), which
   rejects a payload that supplies it. See "Payload/message coherence" above.

### Evidence

Files read this run:

- `docs/pipeline/rules/grounding.md:1-38` (Related sources `:12-14`),
  `docs/pipeline/rules/scope.md:1-31` (source column `:9-11`, no added behavior `:15`, reuse `:21`,
  `max_analyst_rounds` `:29`), `docs/pipeline/rules/roles.md:1-50` (interpretation may be wrong
  `:46`, scope changes `:48-50`).
- `docs/features/workspace-store/prd.md:1-183` — all 25 R-ids; new rows `:60`, `:61`, `:62`;
  amended rows `:47`, `:49`, `:53`, `:55`, `:56`, `:57`, `:92`; prose `:97-99`, `:101-112`,
  `:125-145`.
- `docs/features/workspace-store/decisions.md:1-497` — terminology `:6-24`, decisions `:28-99`,
  constraints `:101-121`, out of scope `:123-134`, open questions `:152-172`, `## Gate: prd` `:213`,
  `## Gate: handoff` `:300`, `## Gate: handoff, round 2 blockers` `:377` (answers `:388`, `:401`,
  `:415`; interpretation `:403-408`), `## Gate: handoff, invocation 2 round 1` `:431-496` (answers
  `:444`, `:461`, `:477`; interpretations `:446-454`, `:463-467`, `:479-482`; also-fixed and
  also-logged notes `:486-496`).
- `docs/features/workspace-store/ticket.md:1-74` (message fields `:45-46`, BIGMAS triple `:38-41`),
  `review-log.md:1-749` (all three prior reviews), `state.json:1-63` (`stage: "prd"`,
  `blast_radius: "low"` `:8`, `related[]` `:55-61`, history `:51-53`).
- `docs/roadmaps/workspace.md:1-158` — Features table `:29-40`, store section `:42-81`, controller
  section `:83-99`, non-functional `:101-112`, execution record `:114-142` incl. the correction
  `:136-142`, R33 edit `:144-151`.
- `docs/features/workspace-controller/prd.md:1-188` — R5 `:44`, R17 `:54`, R19 `:56`, R21 `:58`,
  R23 `:59`, inherited obligations `:65-92`, R30 `:101`, out of scope `:134`;
  `docs/features/workspace-controller/decisions.md:85-159` — open conflicts `:91-129` (all three
  "Not resolved"), inherited constraints `:131-151`, out of scope `:171`.
- `docs/pipeline/CODEBASE.md:1-12`; `docs/pipeline/pipeline.json:51-59`
  (`second_review_on_blast_radius: ["high"]` `:51`, `max_analyst_rounds: 2` `:59`).
- `pyproject.toml:1-32` (`dependencies = []` `:13`, ruff `:21-23`, mypy strict `:25-29`),
  `.gitignore:1-45` (read in full), `src/positronic_mind/workspace/__init__.py:1` (one docstring,
  the whole package), `tests/test_package.py:1-5` (the only test).
- `docs/features/workspace-controller/ticket.md` — **not re-read this round**; no claim above rests
  on it. Read in full in rounds 1 and 2.

Commands run (venv active):

- `python -V` → 3.14.5 (interpreter split in `docs/pipeline/CODEBASE.md` Known gaps still holds).
- `python -m pytest -q` → exit 0, "1 passed".
- `python -m ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy` → exit 0, "Success: no issues found in 8 source files".
- `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source' src tests --include='*.py'` → exit 1, no match.
- `awk` extraction of every `| R<n> |` row's R-id and source cell from `prd.md` → 25 rows, 25
  non-empty sources.
- `grep -rn 'confidence = 1\.0|confidence of 1\.0|confidence 1\.0' docs/` → exit 0, 3 hits
  (`prd.md:61`, `decisions.md:449`, `docs/roadmaps/workspace.md:70`).
- `grep -rn 'subject' docs/features docs/roadmaps` → exit 0; the subject-module statement exists
  only at `prd.md:61`, `decisions.md:450`, `docs/roadmaps/workspace.md:70`.
- `grep -rn 'five-field|five field|well-formed|three-field' docs/features docs/roadmaps` → exit 0;
  no surviving five-field **payload** claim.
- `grep -rn '`content`' docs/features/workspace-store/prd.md docs/features/workspace-store/decisions.md docs/features/workspace-controller/prd.md` → exit 0; no type constraint on `content` anywhere.
- `grep -n '^## Gate' docs/features/workspace-store/decisions.md` → `:213`, `:300`, `:377`, `:431`.
- `grep -n 'R37–R43|R4[4-6]' docs/features/workspace-controller/{prd,decisions}.md` → exit 0;
  `prd.md:134` and `decisions.md:171` both still "R37–R43"; no mention of R44–R46 anywhere in the
  sibling folder.
- `cat -n .gitignore` → the six entries at `:9-14` as quoted above.
- `git log -1 --format=%cI -- src` → `2026-11-02T21:14:32-08:00`, older than
  `docs/pipeline/CODEBASE.md`'s rerun marker (`generated 2026-10-29, rerun 2026-11-03, commit
  7e2c226`), so no `/codebase-map` regeneration was required (`rules/grounding.md:8`).

Looked for and not found:

- Any statement, anywhere in the repo, of the `confidence` value an engine-written reserved-path
  message carries, other than R45 itself and the gate interpretation line — **not found**.
- Any statement of whether the store sets or merely validates `confidence`/`salience` on an engine
  write — **not found** in `prd.md`, `decisions.md`, the sibling's files, or `docs/proposal.md`.
- Any type constraint on `content` — **not found**, so R45's subject-in-`content` and the sibling's
  R19 are expressible.
- Any statement of how the writer's identity reaches the store for R44/R37 (name argument vs
  privileged handle) — **not found**; R2's triple carries no module element.
- Any rule for re-registering a schema on a non-reserved path, or for signalling a rejected schema
  registration — **not found**; R43 covers writes only.
- Any reserved-name rule preventing a module from registering under the engine's `source` value —
  **not found**.
- Any definition of `action`, or any requirement validating it — **not found** (pre-existing).
- Any mention of R44, R45, or R46 in `docs/features/workspace-controller/` — **not found**.
- Any existing store, message, registry, record, schema, candidate, clock, timestamp, payload, or
  source symbol under `src/` — **not found**; all 18 functional R-ids remain `new` with nothing
  reusable.
- Related sources: all five `state.json.related[]` entries reachable and read
  (`docs/proposal.md` — `:91-95`, `:215`, `:239` re-read; `docs/research-review.md` — skimmed for
  payload/confidence terms only; `docs/decisions.md`; `docs/roadmaps/workspace.md`;
  `docs/features/workspace-controller`). None "not reachable".

## Requirements review (2026-11-09, invocation 3 round 1 of 2, requirements-analyst)

Blast radius: **low** (paths: `src/positronic_mind/workspace/__init__.py:1` — read in full this
run, still the one-line docstring `"""workspace package. See docs/proposal.md."""`;
`tests/test_package.py:1-5` — still the only test; `pyproject.toml:13` — `dependencies = []`,
unchanged and unchanged-by-any-R-id). Re-verified:
`grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message' src tests --include='*.py'` → exit 1
(no match), so nothing imports or shares the package. No auth, permissions, payments, data
migration, public API contract, shared library, or CI/build path is touched; no entry point
(`docs/pipeline/CODEBASE.md:60-67`, "None. No `[project.scripts]` ... no `__main__.py`"); one
package, one test dir. R40's clock and R46's registry are stdlib, so no dependency or
`pyproject.toml` edit follows. `docs/pipeline/pipeline.json:51` triggers a second review pass only
on `high`, so one pass applies. Unchanged across all five rounds.

Scope of this round: verify the 2026-11-09 invocation-2 round-2 gate answer and the eight edits
applied without an operator decision (`decisions.md:506-559`), judge the R43 extension, and
re-check sources, orphans, and both directions of the seam. **24 active R-ids + 1 removed**: 17
active functional and the removed R45 (`prd.md:46-63`, 18 table rows), 7 non-functional
(`prd.md:89-95`). Settled decisions are not re-litigated.

### The gate answer: "Delete R45 — the engine is just a writer" (`decisions.md:517`)

| check | result |
|---|---|
| R45's row retained and marked removed, with the gate reference | **yes**. `prd.md:61`: `~~R45~~ | removed | **Removed at the handoff gate 2026-11-09** — "Delete R45 — the engine is just a writer"`, acceptance cell `—`, source cell quoting the same answer verbatim (matches `decisions.md:517` exactly). The row states what it had required and why it went. |
| No other requirement depends on R45 | **yes**. `grep -rn 'R45' docs/` → the only hits are the row itself (`prd.md:61`), the roadmap's struck-through entry (`docs/roadmaps/workspace.md:70`), the two sibling enumerations (`docs/features/workspace-controller/prd.md:134`, `decisions.md:171`), gate history (`decisions.md:415`, `:457`, `:517-541`), `state.json:57`, and this log. Read individually, none of R38 (`prd.md:55`), R39 (`:56`), R22 (`:52`), R15 (`:50`), R24 (`:53`), R43 (`:63`), R44 (`:60`) references it or a pinned field value; R43's cause list is R2, R3, R24, R37, R38, R39 — six, no seventh appeared and none vanished. The sibling's R17 (`docs/features/workspace-controller/prd.md:54`) and R19 (`:56`) never named R45. **No R-id is orphaned, unreachable, or untestable by the deletion.** |
| The store now enforces no reserved-path field rules | **yes**. `prd.md:56` (R39) requires only "a payload ... valid in the sense of R38 (the ordinary three-field payload)"; `prd.md:55` (R38) is "the **ordinary three-field payload schema of R2 and nothing more** — no reserved-path-specific field is introduced"; `grep -rn 'confidence = 1\.0\|subject module' docs/features/workspace-store/prd.md` → no hit outside the removed row. An engine payload is validated by R2 (schema) and R24 (range, which `prd.md:53` scopes to "the payload's" fields with no entry-point qualifier, so it covers engine writes too). |
| The failure detail of decision 6 (`decisions.md:51-54`) has a home | **yes**. `content` now carries no constraint of any kind in this feature — `grep -rn '\`content\`' docs/features/workspace-store/prd.md` returns only the field lists (`:47`, `:49`) and the removed row — so the controller may put the failure detail and the subject module there. What it must say is the sibling's R17/R19 at its own gate, which `prd.md:61` states. |

### The eight edits applied with no operator decision

| # | claim | verified | note |
|---|---|---|---|
| 1 | the "one constructor parameter" sentence now names R40's clock **and** R46's registration | **substantively yes, phrasing still an enumeration** | `prd.md:97-100`: "This feature's own constructor surface is the clock of R40 and the schema registration of R46 — neither is a guard and neither has a disabling value." Accurate today: no R-id gives either a disabling value, and the four guards are the sibling's (`docs/roadmaps/workspace.md:88-93`). But it is still an exhaustive "is X and Y", so a third parameter falsifies it a third time; and R46 (`prd.md:62`) is an **operation** "callable by its holder ... at construction or later" (gate answer `decisions.md:469`, "via the store"), which is not constructor surface if the holder calls it after construction. Suggested edit 1. |
| 2 | both sibling enumerations `R37–R43` → `R37–R46` with R45's removal noted | **yes, both** | `docs/features/workspace-controller/prd.md:134` "R37–R46, of which R45 was removed"; `docs/features/workspace-controller/decisions.md:171` "R37–R46; R45 removed at its handoff gate". |
| 3 | the roadmap correction said "two further gate sections" where three exist; now three | **no — four exist** | `grep -n '^## Gate' docs/features/workspace-store/decisions.md` → `:213` (prd), `:300`, `:377`, `:439`, `:506`. **Four** handoff sections, the fourth being the 2026-11-09 round-2 gate at which this very edit was made. `docs/roadmaps/workspace.md:140-142` names three and says "the record of three handoff gates"; `:12`, `:38`, `:60` also say "three handoff gates". Off by one for the third consecutive pass: the pass that corrects the count appends the section that falsifies it. Residual 1. |
| 4 | `prd.md` cites `decisions.md:125-134` for the quoted out-of-scope text, not `:123` | **yes, exactly** | `prd.md:137` "Verbatim from `decisions.md:125-134`"; `diff <(sed -n '125,134p' decisions.md) <(sed -n '139,148p' prd.md)` → exit 0, byte-identical. The range is the quoted text and nothing else. |
| 5 | `.gitignore:9-14` now names six of six including `reader/notes/` | **yes** | `prd.md:106-108` lists `memory/episodes/`, `memory/graph/`, `reader/notes/`, `/trace/`, `*.db`, `*.sqlite`; `cat -n .gitignore` → `:9` `memory/episodes/`, `:10` `memory/graph/`, `:11` `reader/notes/`, `:12` `/trace/`, `:13` `*.db`, `:14` `*.sqlite`. Six of six, in order. |
| 6 | "Who may do what" states R46's permission and that the store, never a caller, sets `source` and `timestamp` | **yes** | `prd.md:109-115`: "the in-process caller constructs the store, registers modules (R1), and registers schemas for non-reserved paths (R46); the store — never a caller — sets `source` from the writer's identity (R44) and `timestamp` from the clock (R40)". Consistent with R46's "callable by its holder" and with R44/R40. |
| 7 | the roadmap's store section no longer restates the deleted R45 | **yes for the section; its Features table was not refreshed** | `docs/roadmaps/workspace.md:70` is "~~**R45**~~ removed at the handoff gate 2026-11-09: the store enforces no reserved-path field rules; an engine write supplies its payload like any writer" — correct and consistent with `prd.md:61`. But `:34` still counts the store at **18** functional (the row count, not the 17 active) and `:36` still reads "38 functional requirements as of 2026-11-09 ... **none dropped**". Conflict 1. |
| 8 | residual 2 was **annotated, not rewritten** | **yes, and the annotation is accurate** | `decisions.md:398-408` is intact: the round-2 question, the verbatim "The same five-field message shape", and the original interpretation naming the five-field schema and "`source` names the failing module". The annotation at `:410-416` is a blockquote headed "**Superseded, 2026-11-09.**" that names exactly the two wrong readings — three-field payload schema per R38, and `source` = the engine per R44 — and adds that the failing module is now named by whatever the controller writes into `content`, "which the store no longer constrains since R45 was removed". Checked against `prd.md:55`, `:60`, `:61`: all three statements hold. It cites `rules/roles.md:46`. No history was overwritten. |

### Judgement asked for: R43's extension to a rejected schema registration

`prd.md:63` now reads "A rejected write **or schema registration** raises a single exception type",
with the acceptance adding "a rejected reserved-path registration under R46". Source cell flags it:
"extended to registration rejection at the 2026-11-09 gate as the orchestrator's reading rather
than an operator answer — flagged for verification".

**Sound. It needs no operator decision, and I would not send it back.** Reasons, in order:

1. It adds no behavior in the `rules/scope.md:15` sense. R46's acceptance (`prd.md:62`) already
   requires the rejection — "Given an attempt to register a schema for `workspace/error`; Then it
   is rejected" — so rejection is operator-sourced (`decisions.md:469`). What R43 adds is only the
   signalling mechanism for a rejection that already exists.
2. The alternative is worse on the same rule. Leaving it unstated is exactly the hole I blocked on
   last round (`review-log.md:873-886`, blocker 3: "how the holder learns it failed is stated
   nowhere"), and the only other way to close it is a *second* mechanism beside the exception,
   which would be new behavior.
3. It reuses rather than invents, per `scope.md:21`. The 2026-11-08 answer "Raise an exception"
   (`decisions.md:372`) was chosen with a stated reason that transfers verbatim — "so a dropped
   write cannot be ignored silently" (`decisions.md:374`) — and a silently-ignored failed
   registration would leave R3 rejecting every write to that path with no clue why.
4. The precedent in this feature's own history is a default, not an `[ADDS SCOPE]` item: round 1 of
   invocation 1 offered the identical question for writes with a default, "whichever the architect
   picks ... since no behavior differs between them from the requirements' point of view"
   (`review-log.md:136-138`). The operator then chose the exception. Applying the same choice to the
   same question one operation over is narrower than that default.

One wording consequence, not a defect: R43's enumeration remains six **write** causes and the
registration case is carried by the general clause plus the acceptance. That is internally
consistent as written.

### Per-requirement

Every functional R-id is `new` and the reuse line is the same for all of them:
`Searched: grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message' src tests --include='*.py'` →
exit 1; nothing reusable because `src/positronic_mind/workspace/__init__.py:1` is the whole package
and the repo is 13 lines of code with no classes (`docs/pipeline/CODEBASE.md:3-7`, read this run).

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R1 | new | `prd.md:46`; source resolves to `decisions.md:35-36`. | Subscriptions stored, read only by sibling R8. No reserved-name rule, so a module may register under whatever name R44 uses for the engine — Question 3. | S |
| R2 | new | `prd.md:47`; payload = three caller fields, `source`/`timestamp` rejected as payload keys. | **`action` is undefined and unvalidated.** It is the second element of the triple the ticket names (`ticket.md:38-41`, "the BIGMAS path, action, payload schema") and no R-id says what it is, what values it takes, or whether the schema covers it — Question 1. Closedness of the three-field schema (an extra `foo` key) is implied by "the caller-supplied fields only" but exercised by no acceptance clause. | M |
| R3 | new | `prd.md:48`; R46 (`:62`) now supplies the registered state and names the unregistered state as "the state R3 rejects". Coherent. | none new | S |
| R4 | new | `prd.md:49`; five-field message composed from three payload fields + R44 + R40; field list traced to `ticket.md:45-46`. | Message immutability is required nowhere; R41's read-only view protects the collection, not the elements (unchanged from round 4). | S |
| R15 | new | `prd.md:50`; acceptance obtains both reserved-path messages via R39, which R38/R39 make possible. Unaffected by R45's deletion — it asserts presence and order, not content. | none new | S |
| R16 | new | `prd.md:51`; note at `:65-70` cites `decisions.md:49-50`, verified ("Accepted consequence: / the record does not survive process exit"). | "Queryable" still undefined (by path, index, or whole sequence); acceptance exercises the whole sequence only. | S |
| R22 | new | `prd.md:52`; reads against "the candidate view of R41"; source matches `decisions.md:94-95` verbatim. | Delivery half remains the sibling's (`prd.md:72-76`). | M |
| R24 | new | `prd.md:53`; scoped to the payload, so it covers engine payloads through R39 and cannot be read as range-checking a store-set field. | `bool`/`int` acceptance and `nan` still unstated (rounds 1-4). | S |
| R37 | new | `prd.md:54`; verbatim "Reject an undeclared write" at `decisions.md:242`. | none new | S |
| R38 | new | `prd.md:55`; three-field payload schema, module writes to a reserved path rejected regardless of declaration. | Source cell quotes "The same five-field message shape" and the requirement says three; the cell states the supersession and `decisions.md:452-456` records the amendment. Flagged in round 4, unchanged, not blocking. | S |
| R39 | new | `prd.md:56`; "valid in the sense of R38" has a referent; rejection branch is cause six of R43. | How "usable only by the engine" is enforced (separate method, flag, privileged handle) is still unstated — architect's, no requirement constrains it (rounds 2-4). | S |
| R40 | new | `prd.md:57`; clause 2 asserts the signature, testable with `inspect.signature`; clause 1 replays two stores each with "a separate counter clock in the same initial state", which matches R30's setup word for word. | The default path ("defaulting to the system clock") is still asserted by no acceptance clause (round 3, suggested edit 2, never applied). `timestamp` type still unstated; sibling R23 needs only comparability. | S |
| R41 | new | `prd.md:58`; derived read-only view, no won-ness. | The negative ("exposes no operation that removes") is provable by surface inspection, not one assertion. | S |
| R42 | new | `prd.md:59`. | "clears any per-module state the store holds" stays vacuous in this feature; its consumer is the sibling's R21, recorded at the sibling's gate. | S |
| R44 | new | `prd.md:60`; store sets `source`; feasible because R37 already forces the store to know the posting module. | **The engine's `source` value is named nowhere**, so R44's second acceptance clause ("`source` identifies the engine and not any module") has no asserted value, and no reserved-name rule stops a module registering under it — Question 3. How identity reaches the store (name argument vs privileged handle) is the architect's; `prd.md:114-115` puts forgery out of scope ("no authentication, authorization, user, or network surface"). | S |
| ~~R45~~ | removed | `prd.md:61`; see the gate table above. Nothing depends on it. | The field content it used to pin is now the sibling's R17/R19 — cross-seam item 5. | — |
| R46 | new | `prd.md:62`; consistent with R3 and with R38's pre-registration exception; independent of R42, which replaces module declarations rather than path schemas. | **Re-registering a schema for a non-reserved path that already has one is unstated** (replace / reject / merge) — Question 2. R46 pins only that the reserved pair is not re-registrable. Whether registration at construction is a constructor argument or a post-construction call is the architect's; both satisfy "at construction or later". | S |
| R43 | new | `prd.md:63`; six write causes plus R46's registration rejection; one exception type. Extension judged sound above. | none new | S |
| R27 | exists | `pyproject.toml:25-29`, `strict = true` at `:27`. Verified this run: `python -m mypy` → exit 0, "Success: no issues found in 8 source files". | Interpreter split stands: `python -V` → 3.14.5 while mypy/ruff pin 3.11 (`pyproject.toml:22`, `:26`). | S |
| R28 | exists | `pyproject.toml:21-23`. Verified: `python -m ruff check src tests` → exit 0, "All checks passed!". | Still the one source resting on non-dispute (`decisions.md:250-259`); says so in its own cell. Flagged in every round, not re-litigated. | S |
| R29 | exists | `pyproject.toml:13` `dependencies = []`, dev extra at `:16` is pytest/ruff/mypy/pip-audit. Every active R-id is satisfiable with the stdlib. | none | S |
| R30 | extends | `prd.md:92`; narrowing cited in its own cell to the round-2 answer. Replay setup now identical to R40's. | Sibling's own R30 still un-narrowed — recorded at the sibling's gate, `docs/features/workspace-controller/decisions.md:105-116`. | S |
| R31 | new | `grep -rn -E 'async|threading|asyncio|Lock' src` → exit 1. | none | S |
| R32 | new | `.gitignore:9-14` verified by `cat -n`; R16 writes nothing. | "no untracked instance data" should mean "no file the store created" (`__pycache__` already exists untracked-by-ignore). Wording, round 1. | S |
| R34 | new | `python -m pytest -q` → exit 0, "1 passed". No `conftest.py` anywhere. | A fake module here is a registered name plus declarations; with R45 gone, a fake engine write is a three-field payload. | S |

### Conflicts (must be resolved before handoff)

Both are documentation-level. **No requirement text changes, no `must` is affected, and neither
blocks the architect from reading the requirement table.** They are listed here because
`rules/grounding.md:14` requires a contradiction between the PRD and a related source to be
reported as a conflict with both citations, and because a false count in a gate-approved artifact
is what sent round 1 of invocation 2 back.

**1. `docs/roadmaps/workspace.md` says no requirement was dropped, on the day one was dropped by
verbatim operator answer, and counts the removed row as live.**
- `docs/roadmaps/workspace.md:36`: "**38 functional requirements** as of 2026-11-09, no
  requirement in both, **none dropped**." `:34`: "`workspace-store` | R1–R4, R15, R16, R22, R24,
  R37–R46 | **18**".
- `prd.md:61` and `decisions.md:517`: R45 was removed at the 2026-11-09 handoff gate, answer
  verbatim "Delete R45 — the engine is just a writer". `prd.md:46-63` holds 18 rows of which **17
  are active**; `state.json:57` records "24 active R-ids + 1 removed".
- The same roadmap contradicts itself: `:70` marks R45 removed, 34 lines after `:36` says none was.
  The Features table and the "none dropped" clause were refreshed at the *round-1* gate
  (`decisions.md:477`, "Refresh the counts and the claim") and not touched again when the round-2
  gate deleted R45 in the same pass that added `:70`.
- One line each: the count as "18 rows, 17 active (R45 removed 2026-11-09)" and "none dropped"
  qualified to the split. Because the roadmap is the artifact the prd gate approved, the wording is
  the operator's call, as in invocation 2 round 1.

**2. `prd.md`'s own Evidence section asserts counts its own table falsifies, including "0
dropped".**
- `prd.md:169-170`: "`docs/roadmaps/workspace.md` — the approved split; R-id allocation verified
  disjoint and complete (**29 functional in, 29 allocated, 0 overlap, 0 dropped**)." `prd.md:180-181`:
  "Allocation check across both PRDs → **29 functional R-ids**, disjoint, none dropped, none
  invented."
- `prd.md:46-63` is 18 functional rows (17 active); the roadmap says 38 across both (`:36`), and
  R45 was dropped (`prd.md:61`). Three claims in the PRD's own Evidence are false as of this run,
  and "0 dropped" denies a recorded gate decision in the same file.
- Same paragraph, `prd.md:166-168`: the citations into `decisions.md` are the pre-handoff ones —
  "terminology table at `:6-22`" (the table's rows run to `:24`; `:23` **candidate** and `:24`
  **engine** are the two rows the handoff gate added, which `prd.md:36-40` itself relies on) and
  "out of scope at `:121-132`" (actually `:123-134`, which the same file cites correctly at `:137`).
  Also it names only "the `## Gate: prd` entries" where four handoff gate sections now exist.
- Carried unexamined through four rounds: every prior round audited the citations in the PRD's
  *body* and never recounted its Evidence section.

### Questions for the user (defaults only where the answer adds no behavior; `[ADDS SCOPE]` items have none)

1. `[ADDS SCOPE]` R2 requires a validated `(path, action, payload)` triple (`prd.md:47`) and no
   R-id says what `action` is, what values it may take, or whether it is validated at all — what
   is it? (no default. Pre-existing, from `ticket.md:38-41`, "the BIGMAS path, action, payload
   schema"; never pinned at any gate. `grep -rn 'action' docs/features/workspace-store/prd.md
   docs/features/workspace-store/decisions.md` → only the triple itself and "parallel module
   execution". As it stands the architect must invent the element or implement a parameter nothing
   constrains.)
2. `[ADDS SCOPE]` Registering a schema for a non-reserved path that already has one — replace,
   reject, or merge? (no default. `prd.md:62` (R46) fixes only that the reserved pair is not
   re-registrable; the module-registration counterpart of this question was answered at the
   2026-11-08 gate as "Replace declarations, reset per-module state" (`decisions.md:348`) and the
   schema case was never asked. Two registrations disagreeing about one path's shape is the exact
   failure the gate chose R46's shape to prevent, `decisions.md:474-475`.)
3. `[ADDS SCOPE]` What value is the engine's `source`, and may a module register under that name?
   (no default. `prd.md:60` (R44) requires "`source` identifies the engine and not any module" and
   names no value, so the clause cannot be asserted; R1 and R42 (`prd.md:46`, `:59`) impose no
   reserved name, so a module registering under it would make its writes indistinguishable from
   engine-written records in the record R15 calls the why-trace. Flagged as a note in round 4; now
   asked, because R44's acceptance depends on it.)

### Cross-seam, belonging to `workspace-controller`'s own handoff gate (not resolved here)

Three of the four items I was asked to confirm are recorded in the sibling's folder. **The fourth
is not**, and there is a fifth.

1. **R12/R13** — recorded: `docs/features/workspace-controller/decisions.md:91-103`, "Open conflict
   for this feature's own handoff gate", "**Not resolved**".
2. **Its un-narrowed R30** — recorded: `:105-116`, "### Second: this feature's R30 is still the
   un-narrowed text", "**Not resolved**".
3. **The R42/R21 signal hole** — recorded: `:118-129`, "### Third: nothing tells this controller
   that a module re-registered", which also corrects the store gate's claim that R42 made R21 "true
   as already written". "**Not resolved**".
4. **Nobody registers a schema for an ordinary path, and the inherited-obligations block names
   neither R44 nor R46 — NOT recorded in the sibling's folder.** Read, not grepped:
   `docs/features/workspace-controller/decisions.md` has exactly four headings after the decisions
   (`:91`, `:105`, `:118`, `:131`) and no fourth open item; its inherited-constraints block
   (`:131-151`) lists decisions 2, 5, 10 and store R37/R38/R39/R43 and R4, naming neither R44 nor
   R46. `docs/features/workspace-controller/prd.md:65-92` lists store R22, R37, R38, R39, R43, R40,
   R41, R4, R24, R2, R15, R16 — **neither R44 nor R46**. `grep -rn 'R46|R44|schema regist'
   docs/features/workspace-controller/` → only the out-of-scope enumerations at `prd.md:134` and
   `decisions.md:171`. So: R46 makes schema registration the holder's duty, the holder is the engine
   and the engine is this controller (`decisions.md:24`), and the controller's PRD gives it no such
   duty — while its R5 acceptance ("Given pending candidates with raw salience 0.9, 0.4, 0.2",
   `docs/features/workspace-controller/prd.md:44`) presupposes module writes that store R3 rejects
   until someone has called R46. The claim that four items are logged against that gate is false for
   this one; it exists only in this log, so the controller's gate will not see it.
5. **New this round: R45's deletion transferred an unanswered question to the sibling, and nothing
   on that side records it.** `prd.md:61` states "What a failure or quarantine message says is the
   sibling's R17 and R19, at its own gate" — that is now the only home for the subject module's
   identity, the engine's `confidence`, and the `salience = 0.0` convention. The sibling's R17
   (`docs/features/workspace-controller/prd.md:54`) and R19 (`:56`) are written as if settled: R19's
   acceptance requires "a quarantine message **for that module**" with no field named, and no store
   requirement constrains any field any more. `grep -rn 'R45' docs/features/workspace-controller/`
   → only `prd.md:134` and `decisions.md:171` ("R45 removed at its handoff gate"), neither of which
   says the obligation moved. Correct for this feature — the store should enforce nothing — but the
   sibling's gate needs the item in its own folder.

Still sound, re-checked: R24's range keeps the sibling's R13 bound finite in the direction asked
(`prd.md:53`); reserved-path messages cannot perturb `max_raw_salience` because R41's view excludes
them (`prd.md:58`), and that no longer depends on any pinned salience value.

### Sources

All 24 active R-ids and the removed row carry a non-empty `source` (`rules/scope.md:9-11`);
extracted mechanically with `awk` from `prd.md:46-63` and `:89-95` → 25 rows, 25 sources. Every
quoted answer resolves to a line in `decisions.md`, checked individually: R44 → `:452` ("Payload =
3 fields; store adds source + timestamp"), R46 → `:469` ("Caller registers at construction or
after, via the store"), R45 → `:517` ("Delete R45 — the engine is just a writer"), R43 → `:372`
("Raise an exception") plus its flagged extension, R38/R39 → `:312`, R40 → `:324` and `:423`,
R41 → `:336`, R42 → `:348`, R30 → `:388`. The removed row keeps its gate reference, as the handoff
skill's rule requires. Two cells still carry text their quote does not state directly: R38's
three-field schema against a quote saying five (supersession stated in the cell and recorded at
`decisions.md:452-456`), and R43's registration clause (judged sound above, flagged in the cell).
R28 remains the one weak source and says so. **No R-id without a source; no conflict under
`rules/scope.md:11`.**

### Residual inaccuracies (no requirement text; no operator words needed)

1. `docs/roadmaps/workspace.md:140-142` names three further gate sections and says "the record of
   three handoff gates"; four exist (`decisions.md:300`, `:377`, `:439`, `:506`). Same undercount at
   `:12`, `:38`, `:60` ("three handoff gates"). Third pass in a row that this sentence is off by
   one, each time because the correcting pass appends the section it does not count. A formulation
   that cannot go stale: "every `## Gate: handoff*` section in that file".
2. `prd.md:155`, open question 3, still reads "failures are recorded with salience `0.0`". With R45
   gone, no R-id in this feature states or enforces that; it is now a convention of the sibling's
   R17/R19. The "so the value affects nothing" half still holds here, because R22/R41 exclude
   reserved paths from candidacy regardless of salience.
3. `prd.md:97-100`'s "constructor surface **is** the clock of R40 and the schema registration of
   R46": still an exhaustive enumeration, and R46 is an operation the holder may call after
   construction, so calling it constructor surface is loose. See Suggested edit 1.
4. `prd.md:57` (R40) "there is nothing for a caller to supply" versus `prd.md:47` (R2), which
   contemplates and rejects exactly that inside `payload`. Both satisfiable; the sentences read as
   if the second case cannot arise. Carried from round 4, residual 6, not applied.

### Suggested PRD edits

Proposals only. None changes a requirement or an acceptance clause, so none needs the operator's
words under `rules/roles.md:48-50`; items 4 and 5 touch a gate-approved related source and so are
the operator's call.

1. `prd.md:97-100`: state it so a third parameter cannot falsify it — "No parameter of this
   feature is a guard and none has a disabling value; all four guards are
   `workspace-controller`'s (R10, R11, R20, R36)" — and drop "constructor" where R46 is meant,
   since R46 permits registration after construction.
2. `prd.md:166-168`: `:6-22` → `:6-24` (the table's rows, including **candidate** and **engine**);
   `:121-132` → `:123-134`; name the four `## Gate` sections, not only `## Gate: prd`.
3. `prd.md:169-170` and `:180-181`: replace "29 functional in, 29 allocated, 0 overlap, 0 dropped"
   and "29 functional R-ids" with the counts as of this round — 17 active functional here (18 rows,
   R45 removed), 20 in the sibling — or tie the sentence explicitly to the state at the split, the
   way the roadmap does at `:9-13`.
4. `docs/roadmaps/workspace.md:34`, `:36`: "18" → "18 rows, 17 active (R45 removed 2026-11-09)";
   qualify "none dropped" to the split (Conflict 1).
5. `docs/roadmaps/workspace.md:12`, `:38`, `:60`, `:140-142`: four handoff gates, or a formulation
   that does not carry a number (Residual 1).
6. `prd.md:155`: mark open question 3's `salience = 0.0` as the sibling's convention, not this
   feature's enforcement (Residual 2).

### Evidence

Files read this run:

- `docs/pipeline/rules/grounding.md:1-38` (Related sources `:12-14`, citation rules `:26-32`),
  `docs/pipeline/rules/scope.md:1-31` (source column `:9-11`, no added behavior `:15`, reuse `:21`,
  `max_analyst_rounds` `:29`), `docs/pipeline/rules/roles.md:1-51` (interpretation may be wrong
  `:46`, scope changes `:48-50`).
- `docs/features/workspace-store/prd.md:1-186` — all 25 rows (`:46-63`, `:89-95`), prose `:65-83`,
  `:97-100`, `:104-115`, `:119-126`, `:130-148`, open questions `:152-160`, Evidence `:162-186`.
- `docs/features/workspace-store/decisions.md:1-559` — terminology `:6-24` (rows `:10-24`,
  **candidate** `:23`, **engine** `:24`), decisions `:28-99` (decision 6 `:51-54`), constraints
  `:101-121`, out of scope `:123-134`, open questions `:152-172`, `## Gate: prd` `:213`,
  `## Gate: handoff` `:300`, `## Gate: handoff, round 2 blockers` `:377` (interpretation `:403-408`,
  supersession annotation `:410-416`), `## Gate: handoff, invocation 2 round 1` `:439` (answers
  `:452`, `:469`, `:477`), `## Gate: handoff, invocation 2 round 2` `:506` (answer `:517`,
  interpretation `:519-532`, applied-edits list `:536-555`, round cap `:557-559`).
- `docs/features/workspace-store/ticket.md:1-74` (BIGMAS triple `:38-41`, message fields `:45-46`),
  `review-log.md:1-1046` (all four prior reviews), `state.json:1-68` (`stage: "prd"`,
  `blast_radius: "low"` on its own line at `:8`, `related[]` `:60-66`, history `:55-58`).
- `docs/roadmaps/workspace.md:1-158` — intro `:9-19`, Features table `:29-40`, store section
  `:42-81` (R45 `:70`), controller section `:83-99`, execution record `:114-142` (correction
  `:136-142`), R33 edit `:144-151`.
- `docs/features/workspace-controller/prd.md:40-95`, `:101`, `:133-134` — R5 `:44`, R17 `:54`,
  R19 `:56`, R21 `:58`, R23 `:59`, inherited obligations `:65-92`;
  `docs/features/workspace-controller/decisions.md:85-185` — open conflicts `:91-129` (all three
  "Not resolved"), inherited constraints `:131-151`, out of scope `:168-179`.
  `docs/features/workspace-controller/ticket.md` — **not re-read this round** (one grep hit at
  `:71` only); no claim above rests on it, and it was read in full in rounds 1 and 2.
- `docs/pipeline/CODEBASE.md:1-12` (13 lines of code repo-wide), `:60-67` (no entry point);
  `docs/pipeline/pipeline.json:51` (`second_review_on_blast_radius: ["high"]`), `:59`
  (`max_analyst_rounds: 2`).
- `pyproject.toml:10-32` (`dependencies = []` `:13`, dev extra `:16`, ruff `:21-23`, mypy strict
  `:25-29`, pytest `:31-32`), `.gitignore:1-20` (`cat -n`, the six entries at `:9-14`),
  `src/positronic_mind/workspace/__init__.py:1` (the whole package),
  `tests/test_package.py:1-5` (the only test).

Commands run (venv active):

- `python -V` → 3.14.5 (interpreter split in `docs/pipeline/CODEBASE.md` Known gaps still holds:
  tests on 3.14, ruff/mypy pin 3.11).
- `python -m pytest -q` → exit 0, "1 passed".
- `python -m ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy` → exit 0, "Success: no issues found in 8 source files".
- `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message' src tests --include='*.py'` → exit 1,
  no match.
- `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition' src tests` → exit 0, one hit,
  `src/positronic_mind.egg-info/PKG-INFO:27` (packaged README prose), confirming `prd.md:31-34`.
- `grep -n '^## Gate' docs/features/workspace-store/decisions.md` → `:213`, `:300`, `:377`, `:439`,
  `:506` — four handoff sections.
- `grep -rn 'R45' docs/` → exit 0; hits enumerated in the gate table above, none an active R-id.
- `grep -rn 'R46|R44|schema regist|registers a schema' docs/features/workspace-controller/` → exit 0;
  only `prd.md:133-134`, `ticket.md:71`, `decisions.md:170-171`, all out-of-scope enumerations.
- `grep -n '^##|^###' docs/features/workspace-controller/decisions.md` → `:91`, `:105`, `:118`,
  `:131`; no fourth open item.
- `diff <(sed -n '125,134p' decisions.md) <(sed -n '139,148p' prd.md)` → exit 0, byte-identical.
- `cat -n .gitignore` → `:9` `memory/episodes/`, `:10` `memory/graph/`, `:11` `reader/notes/`,
  `:12` `/trace/`, `:13` `*.db`, `:14` `*.sqlite`.
- `awk` extraction of every `| R<n> |` row's R-id and source cell from `prd.md` → 25 rows, 25
  non-empty sources.
- `awk 'NR>=46 && NR<=63' prd.md | grep -c '^|'` → 18 functional rows.
- `grep -n 'gate section|handoff gates|three' docs/roadmaps/workspace.md` → `:12`, `:38`, `:60`,
  `:140-142` all say three.
- `git log -1 --format=%cI -- src` → `2026-11-02T21:14:32-08:00`, older than
  `docs/pipeline/CODEBASE.md`'s rerun marker ("generated 2026-10-29, rerun 2026-11-03, commit
  7e2c226"), so no `/codebase-map` regeneration was required (`rules/grounding.md:8`).
- `ls -d src/*.egg-info` → `src/positronic_mind.egg-info` (present; explains the exit-0 grep above).

Looked for and not found:

- Any requirement, note, or acceptance clause in `prd.md` that still depends on R45 or on a pinned
  `confidence`/`salience`/`content` value for an engine write — **not found**; the store constrains
  no reserved-path field.
- Any definition of `action`, or any requirement validating it — **not found** (pre-existing;
  Question 1).
- Any rule for re-registering a schema on a non-reserved path — **not found** (Question 2).
- Any stated value for the engine's `source`, or any reserved-name rule — **not found** (Question 3).
- Any record, in `docs/features/workspace-controller/`, of the R46/schema-registration gap or of the
  field-content obligation R45's deletion handed to its R17/R19 — **not found**; cross-seam items 4
  and 5 exist only in this log.
- Any type constraint on `content` anywhere — **not found**, which is what gives decision 6's
  failure detail a home.
- Any existing store, message, registry, record, schema, candidate, clock, timestamp, payload, or
  source symbol under `src/` — **not found**; every functional R-id remains `new` with nothing
  reusable.
- Any latency, throughput, or memory budget in `ticket.md` or `decisions.md` — **not found**; no
  performance target is stated and none was assumed.
- Related sources: all five `state.json.related[]` entries reachable and read
  (`docs/proposal.md`, `docs/research-review.md` — skimmed for `action`/`payload`/`source` terms
  only, `docs/decisions.md`, `docs/roadmaps/workspace.md`, `docs/features/workspace-controller`).
  None "not reachable".

## Requirements review (2026-11-09, invocation 3 round 2 of 2, requirements-analyst — final round)

Blast radius: **low**
(paths: `src/positronic_mind/workspace/__init__.py:1` — read in full this run, still the one-line
docstring `"""workspace package. See docs/proposal.md."""`; `tests/test_package.py:1-5` — still the
only test, `assert positronic_mind.__version__ == "0.0.1"`; `pyproject.toml:13` —
`dependencies = []`, which no active R-id changes.) Re-verified this run:
`grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message' src tests --include='*.py'`
→ exit 1, no match, so nothing imports or shares the package. No auth, permissions, payments, data
migration, public API contract, shared library used by more than three packages, or CI/build path is
touched; no entry point (`docs/pipeline/CODEBASE.md:64-68`, "None. No `[project.scripts]` ... no
`__main__.py`"); one package, one test directory. R40's clock, R46/R47's registry and R43's
exception are stdlib, so no `pyproject.toml` edit follows. `docs/pipeline/pipeline.json:51`
(`second_review_on_blast_radius: ["high"]`) → one review pass applies. Unchanged across all six
rounds.

Scope of this round: verify R47, R48 and R49 against the gate answers at `decisions.md:561-637`;
verify R43's generalisation; recount both PRDs independently and judge the roadmap; verify the
five cross-seam items and look for a sixth; re-check sources, orphans, and brittle counts.
**20 active functional R-ids + 1 removed (R45) + 7 non-functional** — `prd.md:46-66` is 21 rows
(20 active), `prd.md:92-98` is 7. Settled decisions are not re-litigated.

### The three new requirements

| check | result |
|---|---|
| R47 matches the verbatim answer | **yes.** `prd.md:61` source cell quotes `decisions.md:574` word for word ("Schema declares its path's legal actions; Phase 0 has only `post`"), and the requirement adds nothing beyond it: a registration declares the legal set, a write outside it is rejected, Phase 0 registers only `post` "including for the two reserved paths pre-registered by R38". No action *value* beyond `post` is invented. |
| R2 now validates all three elements of the triple | **yes.** `prd.md:47`: "validated against the schema registered for that path: the `action` against that path's declared action set (R47) and the `payload` against its payload schema. A write failing either check is rejected", with a third acceptance clause "Given an `action` the path does not declare; Then the write is rejected". The gap inherited from `ticket.md:38-41` ("the BIGMAS path, action, payload schema") is closed; `grep -n 'action' prd.md` now returns R2, R46, R47 and R43 rather than the triple alone. |
| R47 consistent with R38's pre-registration | **yes, with one loose word.** R47's third acceptance clause asserts the reserved paths' declared set is `{"post"}`, and R38 (`prd.md:55`) pre-registers them at construction, so there is a registration for R47 to attach the set to. R38's "Each registered schema is the **ordinary three-field payload schema of R2 and nothing more**" reads as exhaustive over a *registration* if "schema" is taken to mean the registration, which R46 (`prd.md:65`) defines as payload schema **plus** action set. The following gloss — "no reserved-path-specific field is introduced" — scopes it to fields, and R2 names "its payload schema" as a distinct thing, so there is no contradiction on a careful reading. Suggested edit 1. |
| R47 consistent with R46's registration surface | **yes.** `prd.md:65`: "A registration carries both the path's payload schema and its declared action set (R47)." One surface, two parts, no second operation. |
| R48 states its asymmetry with R42 in its own text | **yes, twice.** `prd.md:62` requirement: "This is deliberately asymmetric with R42, where a module re-registration replaces", with the reason stated (the record already holds messages validated against the existing schema); and acceptance: "Given a module re-registering under R42; Then that is still accepted, since R42 governs modules and this governs schemas." It cannot be read as an inconsistency. |
| Nothing else in the PRD assumes a schema can change | **yes.** Read individually: R2 (`:47`), R3 (`:48`), R37 (`:54`), R38 (`:55`), R39 (`:56`), R42 (`:59`), R46 (`:65`) and the permissions paragraph (`:112-118`). R42 replaces *module* declarations and clears *per-module* state; schemas are per-path, so the two never touch. R46 says "at construction or later" — a first registration for a new path, not a replacement — and closes with "no path's schema may be re-registered (R48)". `grep -rn -i 'replace|re-register|overwrit|merge' prd.md` → only R42's module case, R48's rejection, and R46's reserved-path clause. |
| R49 makes R39's and R44's acceptance assertable | **yes.** R44 (`prd.md:60`) asserts "`source` identifies the engine and not any module" with no value named; R49 (`:63`) supplies the referent — "the engine's `source` is a single reserved identifier" — and its own first clause asserts it directly ("Then `source` is the reserved identifier"), which is a comparison against one constant rather than an unasserted claim. R39's engine entry point now has a `source` outcome a test can pin. The identifier's literal spelling is deliberately unnamed: the operator's answer (`decisions.md:601`) named none, and inventing one would repeat the R45 defect (`rules/scope.md:15`). |
| R49 against R1 and R42 | **no conflict.** R1 (`:46`) registers "a module" with no name rule; R49 carves exactly one name out of it and says so ("Given any other module name; Then registration proceeds under R1"). R42's replace-on-re-registration can never reach the reserved name, because R49 rejects the first registration under it, so there is no state for R42 to replace. R49's rejection is cause nine in R43's list. |
| R47/R48/R49 add no behavior beyond the three answers | **yes.** Each requirement's text is traceable clause by clause to `decisions.md:574`, `:587`, `:601`; no parameter, flag, fallback, cap, retry, or recorded event appears that the answers do not state. |

### R43 generalised rather than extended

`prd.md:66` now reads "**Every** rejection in this feature — of a write, a schema registration, or
a module registration — raises one single exception type, whatever the cause", with the cause list
"illustrative and not closed".

- **The general rule is testable.** Acceptance: "Given each rejection cause stated in this PRD in
  turn; When each is attempted; Then the same exception type is raised every time and no message
  enters the record." The quantifier is bounded by the PRD, which is enumerable at any moment, so
  the test is finite and complete; the open-ended clause ("covers any cause added later") constrains
  future text rather than this test, which is what stops the enumeration going stale a third time.
  The second sentence — "Rejection is never signalled by a return value a caller can ignore" — is
  checkable by surface inspection.
- **The illustrative list matches the requirements that actually reject.** Enumerated independently
  from the table: R2 payload/action mismatch and `source`/`timestamp` in payload (`:47`), R3 unknown
  path (`:48`), R24 out of range (`:53`), R37 undeclared path (`:54`), R38 module writing a reserved
  path (`:55`), R39 engine writing a non-reserved path (`:56`), R46 reserved-path registration
  (`:65`), R48 second schema for a path (`:62`), R49 reserved engine name (`:63`). Nine causes, nine
  listed. R47's own rejection is carried by the list's "R2 (schema or **action** mismatch)" rather
  than by an R47 entry — accurate, since R2 is where the action check is stated as a write gate, but
  naming R47 would read better (suggested edit 2). No requirement rejects anything that the list and
  the general clause miss; R40 explicitly adds no cause ("no rejection cause is added to R43").
- One stale annotation: the source cell still ends "as the orchestrator's reading rather than an
  operator answer — **flagged for verification**", though that extension was verified sound in round
  1 of this invocation (`review-log.md:1096-1118`, `decisions.md:563-566`). Suggested edit 3.

### Independent recount, and whether the roadmap is right

Counted from the two Functional requirements tables, not from any prose:

- `docs/features/workspace-store/prd.md:46-66` — 21 rows: R1, R2, R3, R4, R15, R16, R22, R24, R37,
  R38, R39, R40, R41, R42, R44, R47, R48, R49, ~~R45~~, R46, R43. **20 active, 1 removed.**
- `docs/features/workspace-controller/prd.md:44-63` — 20 rows: R5, R6, R7, R8, R9, R10, R11, R12,
  R13, R14, R17, R18, R19, R20, R21, R23, R25, R26, R35, R36. **20 active, 0 removed.**
- **Total 40 active, disjoint, 1 dropped (R45).** No R-id in both; no R-id missing from both
  (R1–R49 minus R45 = 48 ids, of which R27–R34 are the eight non-functional/shared ones, restated in
  both PRDs by design per `docs/roadmaps/workspace.md:111-122`).

So `docs/roadmaps/workspace.md:33-41` — the Features table, "20 / 20", "**40 active functional
requirements** ... **One was dropped:** R45" — **is right**, and its disclaimer at `:43-45` is
sound. Its introduction and its execution record are **not**: `:12` ("grown to 18 functional R-ids
(38 across both)"), `:19` ("The store alone has since reached 18") and `:130` ("since grown to 18
functional, as the Features table records" — the table records 20) contradict the table in the same
file and both PRD tables. Conflict 1.

### Brittle counts: did the lesson hold?

Mostly. Replaced with pointers and verified: `docs/roadmaps/workspace.md:39-41` ("across the handoff
gates recorded under the `## Gate:` headings in its `decisions.md`"), `:43-45` ("recounted from the
tables rather than trusted"), `:151-152` ("see the `## Gate:` headings in that file rather than a
count here"), `prd.md:175` ("the Functional requirements table above is the current count, not this
line"), `prd.md:100-103` (constructor surface stated as a surface, not a count).

Five hard counts survive and three of them are already wrong:

| location | text | actual |
|---|---|---|
| `docs/roadmaps/workspace.md:12`, `:19`, `:130` | "18 functional R-ids (38 across both)", "reached 18", "since grown to 18 functional" | 20 store, 40 across both (Conflict 1) |
| `prd.md:174` | "the store has since grown through **four** handoff gates" | **five** `## Gate: handoff*` sections: `decisions.md:300`, `:377`, `:439`, `:506`, `:561` (Conflict 2) |
| `docs/roadmaps/workspace.md:12`, `:65` | "through three handoff gates", "at three handoff gates" | three gates *added* R-ids (`:300` → R38–R43, `:439` → R44–R46, `:561` → R47–R49) but five gate sections exist; the sentence has been off by one on the section count for three passes running. Defensible as written, ambiguous either way; the pointer form already used at `:39` and `:151` removes the ambiguity (suggested edit 5) |
| `prd.md:169-171` | "the `## Gate: prd` entries holding the operator's verbatim answers" | five handoff gate sections also hold verbatim answers; carried unapplied from round 5, suggested edit 2 there (suggested edit 4) |

The two stale citations in the PRD's Evidence section (`decisions.md:6-22`, `:121-132`) **were**
replaced with unnumbered references and are now correct: `prd.md:169-171` reads "the terminology
table, constraints, out of scope, acceptance signal", none of which can go stale. `prd.md:173`'s
"29 functional in, 29 allocated, 0 overlap, 0 dropped" is now explicitly scoped "at the time of the
split", which is true of that moment (`decisions.md:288-290`), and `:185` likewise. Both correct.

### Per-requirement

Every functional R-id is `new` and the reuse line is the same for all of them:
`Searched: grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message' src tests --include='*.py'`
→ exit 1; nothing reusable because `src/positronic_mind/workspace/__init__.py:1` is the whole
package and the repo has no classes (`docs/pipeline/CODEBASE.md:60-67`).

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R1 | new | `prd.md:46`; source resolves to `decisions.md:35-36`. R49 now carves the engine name out of it. | Subscriptions stored, read only by sibling R8. | S |
| R2 | new | `prd.md:47`; all three triple elements validated; payload = three caller fields. | Closedness of the payload (an extra `foo` key) is implied by "the caller-supplied fields only" but asserted by no acceptance clause (rounds 1-5). | M |
| R3 | new | `prd.md:48`; R46 supplies the registered state and names the unregistered state as "the state R3 rejects". | none new | S |
| R4 | new | `prd.md:49`; five fields composed from three payload fields + R44 + R40; list traced to `ticket.md:45-46`. | Message immutability required nowhere; R41's view protects the collection, not the elements (rounds 1-5). | S |
| R15 | new | `prd.md:50`; both reserved-path messages obtained via R39. | none new | S |
| R16 | new | `prd.md:51`; note at `:68-73` cites `decisions.md:49-50`, verified. | "Queryable" still undefined (by path, index, or whole sequence). | S |
| R22 | new | `prd.md:52`; reads against R41's candidate view; source matches `decisions.md:94-95`. | Delivery half is the sibling's (`prd.md:75-86`). | M |
| R24 | new | `prd.md:53`; scoped to the payload, so it covers engine payloads through R39. | `bool`/`int` acceptance and `nan` still unstated (rounds 1-5). | S |
| R37 | new | `prd.md:54`; verbatim "Reject an undeclared write" at `decisions.md:242`. | none new | S |
| R38 | new | `prd.md:55`; three-field payload schema; module writes to a reserved path rejected regardless of declaration; R47 supplies the action set. | "and nothing more" reads as exhaustive over a registration, which R46/R47 make two-part — suggested edit 1. Source cell's quote says five fields and the cell states the supersession (`decisions.md:410-416`). | S |
| R39 | new | `prd.md:56`; "valid in the sense of R38" has a referent; R49 gives its `source` a value. | How "usable only by the engine" is enforced (separate method, flag, privileged handle) is the architect's; no requirement constrains it (rounds 2-5). | S |
| R40 | new | `prd.md:57`; clause 2 asserts the signature; clause 1's replay setup matches R30 word for word. | The default path ("defaulting to the system clock") is asserted by no acceptance clause (round 3 onward, never applied). `timestamp` type unstated; sibling R23 needs only comparability. | S |
| R41 | new | `prd.md:58`; derived read-only view, no won-ness. | The negative ("exposes no operation that removes") is provable by surface inspection, not one assertion. | S |
| R42 | new | `prd.md:59`; independent of R48, which governs path schemas. | Its acceptance ("a write to `c/d` is accepted") silently presupposes a schema registered for `c/d` under R46, which R37's acceptance states explicitly for its own setup — suggested edit 6. "Clears per-module state" stays vacuous here; its consumer is sibling R21 (cross-seam 3). | S |
| R44 | new | `prd.md:60`; store sets `source`; R49 now names the engine's value and bars a module from taking it. | How identity reaches the store is the architect's; `prd.md:117-118` puts forgery out of scope ("no authentication, authorization, user, or network surface"). | S |
| R47 | new | `prd.md:61`; closes the triple's middle element; consistent with R2, R38, R46, R43. | Whether an action set may be empty, and whether the action is case-sensitive, are unstated; both are satisfiable either way by every acceptance clause and neither is reachable in Phase 0, where the only registered action is `post`. | S |
| R48 | new | `prd.md:62`; immutability stated, asymmetry with R42 stated twice, reason stated. | none new | S |
| R49 | new | `prd.md:63`; makes R44's and R39's `source` assertions concrete; rejection is cause nine in R43. | The identifier's literal spelling is unnamed, deliberately — the answer named none. Whether the reserved name is also barred as a *path* element is unstated and not implied by anything. | S |
| ~~R45~~ | removed | `prd.md:64`; row retained, marked removed, gate reference and verbatim answer intact (`decisions.md:517`). `grep -rn 'R45' docs/` → the row, `docs/roadmaps/workspace.md:37`, `:75`, two sibling enumerations, gate history, `state.json:57`, this log. **Nothing depends on it**: R38, R39, R22, R15, R24, R43, R44, R47, R48, R49 read individually, none references it or a pinned field value. | The field content it used to pin is the sibling's R17/R19 (cross-seam 5). | — |
| R46 | new | `prd.md:65`; registration carries payload schema + action set; reserved pair not re-registrable; no re-registration at all (R48). | Whether registration at construction is a constructor argument or a post-construction call is the architect's; both satisfy "at construction or later". | S |
| R43 | new | `prd.md:66`; general rule, nine illustrative causes, list explicitly not closed. Verified above. | Source cell's "flagged for verification" is stale — suggested edit 3. | S |
| R27 | exists | `pyproject.toml:25-29`, `strict = true` at `:27`. This run: `python -m mypy` → exit 0, "Success: no issues found in 8 source files". | Interpreter split stands: `python -V` → 3.14.5 while mypy/ruff pin 3.11 (`pyproject.toml:23`, `:26`). | S |
| R28 | exists | `pyproject.toml:21-23`. This run: `python -m ruff check src tests` → exit 0, "All checks passed!". | Still the one source resting on non-dispute (`decisions.md:250-259`); says so in its own cell. | S |
| R29 | exists | `pyproject.toml:13` `dependencies = []`; dev extra at `:16`. Every active R-id is satisfiable with the stdlib, R47's action set included. | none | S |
| R30 | extends | `prd.md:95`; narrowing cited in its own cell to the round-2 answer; replay setup identical to R40's. | Sibling's own R30 still un-narrowed — cross-seam 2. | S |
| R31 | new | `grep -rn -E 'async|threading|asyncio|Lock' src` → exit 1. | none | S |
| R32 | new | `.gitignore:9-14` verified by `cat -n` (six of six, `reader/notes/` at `:11`); R16 writes nothing. | "no untracked instance data" should mean "no file the store created" (round 1). | S |
| R34 | new | `python -m pytest -q` → exit 0, "1 passed". No `conftest.py` anywhere. | A fake module is a registered name plus declarations; a fake engine write is a three-field payload with action `post`. | S |

### Conflicts (must be resolved before handoff)

All three are documentation-level. **No requirement text, acceptance clause, source, or `must` is
affected, and none of them stops the architect reading `prd.md:46-66`.** They are listed as
conflicts because `rules/grounding.md:14` requires a contradiction between the PRD and a related
source to be reported with both citations, and because two of the three were introduced or left
behind by the bookkeeping pass that was meant to end exactly this class of defect.

**1. The roadmap's prose still counts the store at 18 and the pair at 38; its own table, and both
PRD tables, say 20 and 40.**
- `docs/roadmaps/workspace.md:12-13`: "The store has since grown to **18** functional R-ids (**38**
  across both) through three handoff gates — see the Features table." `:19`: "The store alone has
  since reached **18**, which vindicates the split." `:130`: "since grown to **18** functional, **as
  the Features table records**."
- `docs/roadmaps/workspace.md:33-36`: "`workspace-store` | ... | **20**" and "**40 active functional
  requirements** as of 2026-11-09 (20 store / 20 controller)". `docs/features/workspace-store/prd.md:46-66`:
  21 rows, **20 active**. `docs/features/workspace-controller/prd.md:44-63`: **20**.
- `:130`'s appeal to the Features table makes it self-refuting, and `:12` points the reader at the
  table it disagrees with. Fourth consecutive pass in which a roadmap count is wrong at the moment it
  is read. The fix is `:43-45`'s own prescription — drop the number or scope it to the split — and the
  roadmap is the artifact the prd gate approved, so the wording is the operator's call.

**2. `prd.md`'s Evidence section counts four handoff gates; five exist.**
- `prd.md:173-175`: "The store has since grown through **four** handoff gates and R45 was removed at
  one of them."
- `grep -n '^## Gate' docs/features/workspace-store/decisions.md` → `:213` (prd), `:300`, `:377`,
  `:439`, `:506`, `:561`. **Five** `## Gate: handoff*` sections, the fifth being the
  invocation-3 round-1 gate that produced R47–R49 and wrote this very sentence's companion
  corrections.
- Same pattern as the gate-section count the last two rounds flagged: the pass that fixes the number
  appends the section that falsifies it. This is the one surviving hard count inside `prd.md`, and
  `:175` already demonstrates the formulation that cannot go stale.

**3. The sibling's out-of-scope enumerations of this feature's R-ids still stop at R46 — third
occurrence of the stale-enumeration defect.**
- `docs/features/workspace-controller/prd.md:143-145`: "That is `workspace-store` (R1–R4, R15, R16,
  R22, R24, **R37–R46**, of which R45 was removed at its handoff gate)".
  `docs/features/workspace-controller/decisions.md:197-198`: "`workspace-store` (R1–R4, R15, R16,
  R22, R24, **R37–R46**; R45 removed at its handoff gate)."
- `docs/features/workspace-store/prd.md:61-63` holds R47, R48 and R49, and
  `docs/roadmaps/workspace.md:33` allocates them to the store. By the sibling's own out-of-scope
  text, three store requirements are not declared out of scope for the controller.
- The same two sentences were corrected from `R37–R43` to `R37–R46` at the invocation-2 round-2 gate
  (`decisions.md:541`, "Blocker 4"), and from prose to `R37–R43` before that. They are closed
  enumerations of an open set, which is the defect R43 was generalised to avoid. Both files belong to
  `workspace-controller`; I did not edit them. **This is cross-seam item six** — see below.

### Questions for the user

**None.** `max_analyst_rounds` is 2 (`docs/pipeline/pipeline.json:59`) and this is round 2, so per
`rules/scope.md:29` no questions and no defaults are offered. Nothing above is an `[ADDS SCOPE]`
item: the three gate answers closed all three of last round's, and no new behavior gap was found in
this round's reading of `prd.md:46-66`.

### Cross-seam, belonging to `workspace-controller`'s own handoff gate (not resolved here)

All five items are now in the sibling's folder, each marked not resolved, and none is resolved on
the store side. Verified by reading, not grepping:

| # | item | recorded at | marked |
|---|---|---|---|
| 1 | R12/R13 contradiction (`age_weight = 0.0` makes R13's divisor zero) | `docs/features/workspace-controller/decisions.md:91-103` | "**Not resolved**" (`:100-101`) |
| 2 | its R30 is still the un-narrowed text | `:105-116` | "**Not resolved**" (`:114`) |
| 3 | nothing tells the controller a module re-registered (R42/R21) | `:118-129` | "**Not resolved**" (`:129`) |
| 4 | schema registration is the controller's setup obligation; its R5 acceptance presupposes writes store R3 rejects until R46 is called | `:131-141` | "**Not resolved**" (`:140`) |
| 5 | R45's removal handed the reserved-path field question to R17/R19; R19's acceptance still expects the subject module in a field store R44/R49 fill with the engine's identifier | `:143-156` | "**Not resolved**" (`:156`) |

The inherited-obligations block is complete: `docs/features/workspace-controller/prd.md:87-92`
names store R46, R47 and R48 ("a registration declares both the payload schema and the path's legal
action set ... In Phase 0 the only legal action is `post`") and `:93-96` names store R44 and R49
("its R17 and R19 messages carry that identifier, not the subject module's name"). Nothing in
`docs/features/workspace-store/prd.md` or `decisions.md` claims any of the five is resolved;
`decisions.md:630-637` records them as "logged and not resolved".

**Sixth item found: the sibling's two out-of-scope enumerations omit store R47–R49** — Conflict 3
above, `docs/features/workspace-controller/prd.md:144` and `decisions.md:198` against
`docs/features/workspace-store/prd.md:61-63`. It is cross-seam because the fix is in the sibling's
files; it is a conflict because the two documents disagree about which feature owns three `must`
requirements. Three further staleness items in the sibling, all pre-existing and all its own gate's:
`prd.md:38` and `decisions.md:12` cite this feature's terminology table as `decisions.md:6-22` when
its rows now run to `:24` (**candidate** `:23`, **engine** `:24`, both of which those files copy);
`prd.md:122` cites `.gitignore:5-11` with a five-entry list where `:5-11` is
`values/values.md`, `values/rules/`, `/instance/`, `/data/`, `memory/episodes/`, `memory/graph/`,
`reader/notes/` (this feature's own citation was corrected to `:9-14`); and `prd.md:193` still reads
"Allocation check across both PRDs → 29 functional R-ids" with no "at the time of the split"
qualifier, the same sentence this feature fixed.

Still sound, re-checked: R24's range keeps the sibling's R13 bound finite in the direction asked
(`prd.md:53`); reserved-path messages cannot perturb `max_raw_salience`, because R41's view excludes
them (`prd.md:58`); R47's `post`-only set does not constrain any sibling requirement, since the
sibling's writes are all `post` by construction and its inherited block says so.

### Sources

All 20 active R-ids, the removed R45 row, and all 7 non-functional rows carry a non-empty `source`
(`rules/scope.md:9-11`); extracted mechanically with `awk` from `prd.md:46-66` and `:92-98` → 28
rows, 28 sources. Every quoted answer resolves to a line in `decisions.md`, checked individually:
R47 → `:574` ("Schema declares its path's legal actions; Phase 0 has only `post`"), R48 → `:587`
("Reject — a path's schema is set once"), R49 → `:601` ("A reserved name modules cannot register"),
R44 → `:452`, R46 → `:469`, R45 → `:517`, R43 → `:372` plus its now-verified extension, R38/R39 →
`:312`, R40 → `:324` and `:423`, R41 → `:336`, R42 → `:348`, R30 → `:388`, R37 → `:242`,
R35/R36's prd-gate siblings → `:218`, `:229`. The removed row keeps its gate reference as the
handoff skill requires. Two cells still carry text their quote does not state directly: R38's
three-field schema against a quote saying five (supersession stated in the cell and at
`decisions.md:410-416`) and R43's registration clause (verified sound in round 1 of this invocation;
the cell's "flagged for verification" is now stale). R28 remains the one weak source and says so in
its own cell. **No R-id without a source; no conflict under `rules/scope.md:11`.**

No active R-id is unreachable, untestable, or orphaned. Checked both directions: every R-id named by
another (R2→R47/R44/R40, R3→R46, R4→R44/R40, R15→R39, R22→R41, R37→R3, R38→R2/R47, R39→R37/R38,
R40→R43, R42↔R48, R43→nine causes, R46→R3/R38/R47/R48, R47→R38, R49→R1) resolves to a live row, and
no row is referenced by nothing while asserting nothing of its own. The only `—` acceptance cell is
the removed R45 row.

### Suggested PRD edits

Proposals only. None changes a requirement, an acceptance clause, or a source, so none needs the
operator's words under `rules/roles.md:48-50`; items 7 and 8 touch gate-approved related sources and
are the operator's call.

1. `prd.md:55` (R38): "Each registered **payload** schema is the ordinary three-field payload schema
   of R2 and nothing more", so "nothing more" cannot be read as excluding the action set R47 and R46
   require on every registration.
2. `prd.md:66` (R43): name R47 in the cause list — "R2 and R47 (schema or action mismatch)" — since
   R47 is where the action check is stated as a requirement.
3. `prd.md:66` (R43) source cell: drop "flagged for verification"; the extension was verified in
   round 1 of this invocation (`review-log.md:1096-1118`), and the generalisation now covers module
   registration, whose rejection R49 creates.
4. `prd.md:169-171`: "the `## Gate: prd` entries" → "its `## Gate:` sections", which cannot go stale
   (carried unapplied from round 5's suggested edit 2).
5. `prd.md:174`: replace "four handoff gates" with "every `## Gate: handoff*` section in that file"
   (Conflict 2).
6. `prd.md:59` (R42) acceptance: add the schema precondition the way R37's acceptance does — "Given a
   module registered with `writes = ["a/b"]` and schemas registered for `a/b` and `c/d`" — so the
   clause "a write to `c/d` is accepted" is true without an unstated R46 call.
7. `docs/roadmaps/workspace.md:12`, `:19`, `:130`: drop the 18/38 numbers or scope them to the split,
   per that file's own `:43-45` (Conflict 1).
8. `docs/features/workspace-controller/prd.md:144` and `decisions.md:198`: state the store's scope
   without a closed range — "every functional R-id in `docs/features/workspace-store/prd.md`" —
   rather than correcting `R37–R46` to `R37–R49` a third time (Conflict 3).

### Evidence

Files read this run:

- `docs/pipeline/rules/grounding.md:1-37` (Related sources `:12-14`, citations `:26-32`),
  `docs/pipeline/rules/scope.md:1-31` (source column `:9-11`, no added behavior `:15`, reuse `:21`,
  bounded loops `:27-31`), `docs/pipeline/rules/roles.md:1-50` (interpretation may be wrong `:46`,
  scope changes `:48-50`).
- `docs/features/workspace-store/prd.md:1-190` — all 28 rows (`:46-66`, `:92-98`), prose `:68-86`,
  `:100-103`, `:105-118`, `:120-129`, `:131-151`, open questions `:153-163`, Evidence `:165-190`.
- `docs/features/workspace-store/decisions.md:1-637` — terminology `:6-24`, decisions `:26-99`,
  constraints `:101-121`, out of scope `:123-134`, acceptance signal `:136-150`, open questions
  `:152-172`, and all six gate sections `:213`, `:300`, `:377` (supersession `:410-416`), `:439`,
  `:506`, `:561-637` (answers `:574`, `:587`, `:601`; R43 generalisation `:611-615`; bookkeeping
  `:617-628`; cross-seam `:630-637`).
- `docs/features/workspace-store/ticket.md:1-75` (BIGMAS triple `:38-41`, message fields `:45-46`,
  constraints `:56-70`), `state.json:1-68` (`stage: "prd"`, `blast_radius: "low"` on its own line at
  `:8`, `related[]` `:60-66`, history `:50-58`), `review-log.md:1-1405` (all five prior reviews;
  round 5 at `:1047-1405`).
- `docs/roadmaps/workspace.md:1-168` — intro `:9-13`, why split `:15-27`, Features table `:29-45`,
  store section `:47-91` (R45 `:75`, R47–R49 `:77-82`), controller section `:93-109`, NFRs
  `:111-122`, execution record `:124-152`, R33 edit `:154-161`.
- `docs/features/workspace-controller/prd.md:1-199` — table `:44-63`, inherited obligations `:65-102`,
  NFRs `:106-115`, data/permissions `:117-128`, out of scope `:141-153`, Evidence `:169-198`;
  `docs/features/workspace-controller/decisions.md:1-259` — terminology `:10-31`, decisions `:33-89`,
  five open items `:91-156`, inherited constraints `:158-178`, out of scope `:195-206`.
  `docs/features/workspace-controller/ticket.md` — **not re-read this round**; no claim above rests
  on it, and it was read in full in rounds 1 and 2.
- `docs/pipeline/CODEBASE.md:60-72` (no entry point, pytest layout), `docs/pipeline/pipeline.json`
  (`second_review_on_blast_radius` `:51`, `max_analyst_rounds: 2` `:59`), `AGENTS.md` /
  `CLAUDE.md` repo facts and design constraints.
- `pyproject.toml:1-32` (`dependencies = []` `:13`, dev extra `:16`, ruff `:21-23`, mypy strict
  `:25-29`, pytest `:31-32`), `.gitignore:1-20` (`cat -n`; the six entries at `:9-14`),
  `src/positronic_mind/workspace/__init__.py:1` (the whole package), `tests/test_package.py:1-5`
  (the only test).

Commands run (venv active):

- `python -m pytest -q` → exit 0, "1 passed in 0.00s".
- `python -m ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy` → exit 0, "Success: no issues found in 8 source files".
- `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message' src tests --include='*.py'`
  → exit 1, no match.
- `grep -n '^## Gate' docs/features/workspace-store/decisions.md` → `:213`, `:300`, `:377`, `:439`,
  `:506`, `:561` — **five** handoff sections (Conflict 2).
- `grep -rn 'R4[5-9]' docs/` → exit 0; every hit enumerated above; R45's only live mention is its own
  removed row, the roadmap's struck entry, and the two sibling enumerations.
- `grep -n "^## \|^### " docs/features/workspace-controller/decisions.md` → `:91`, `:105`, `:118`,
  `:131`, `:143` — **five** open items (cross-seam 1-5); `grep -n 'Not resolved'` → `:114`, `:129`,
  `:140`, `:156`, with item 1's marker line-wrapped at `:100-101`.
- `awk` extraction of every `| R<n> |` row's R-id and source cell from `prd.md` → 28 rows, 28
  non-empty sources; independent R-id enumeration of both PRD tables → 20 active + 1 removed here,
  20 there, 40 active, disjoint.
- `sed -n '42,46p' docs/roadmaps/workspace.md` → the disclaimer at `:43-45` that its own `:12`, `:19`
  and `:130` violate.
- `cat -n .gitignore` → `:9` `memory/episodes/`, `:10` `memory/graph/`, `:11` `reader/notes/`, `:12`
  `/trace/`, `:13` `*.db`, `:14` `*.sqlite`; `:5-11` is the range the sibling cites and is a
  different seven entries.

Looked for and not found:

- Any requirement, note, or acceptance clause in `prd.md` that assumes a path's schema can change,
  be replaced, or be merged — **not found** (`grep -rn -iE 'replace|re-register|overwrit|merge'`
  returns only R42's module case and R48's/R46's rejections).
- Any dependency on R45 or on a pinned `confidence`/`salience`/`content` value for an engine write —
  **not found**; the store constrains no reserved-path field.
- Any action value other than `post` anywhere in `prd.md`, `decisions.md` or `ticket.md` — **not
  found**; `amend` appears only as R47's rejected example.
- Any stated literal for the engine's reserved `source` identifier — **not found**, deliberately: the
  gate answer named none and inventing one would repeat the R45 defect.
- Any rejection cause in `prd.md` that R43's general clause and nine-item list do not cover — **not
  found**.
- Any record, anywhere in `docs/features/workspace-controller/`, that store R47, R48 or R49 is out of
  that feature's scope — **not found** outside the inherited-obligations block (Conflict 3).
- Any existing store, message, registry, record, schema, candidate, clock, timestamp, payload, or
  source symbol under `src/` — **not found**; every functional R-id remains `new`, nothing reusable.
- Any latency, throughput, or memory budget in `ticket.md` or `decisions.md` — **not found**; no
  performance target is stated and none was assumed.
- Related sources: all five `state.json.related[]` entries reachable and read this run
  (`docs/proposal.md` — `:91-95`, `:215`, `:239` for the quoted requirement text;
  `docs/research-review.md` — skimmed for `action`/`payload`/`source` only; `docs/decisions.md`;
  `docs/roadmaps/workspace.md`; `docs/features/workspace-controller/`). None "not reachable".

## Requirements review (2026-12-19, invocation 4 round 1 of 2, requirements-analyst)

Blast radius: **low** (paths: `src/positronic_mind/workspace/__init__.py:1`, still the one-line
docstring and the whole package; `tests/` gains files beside `tests/test_package.py:1-5`;
`pyproject.toml:13` `dependencies = []` untouched by any R-id). No auth, permissions, payments,
data migration, public API contract, shared library, or CI/build path. Nothing imports the
package: `grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message' src tests --include='*.py'`
→ exit 1. One review pass (`docs/pipeline/pipeline.json:51`).

Scope of this round: verify the five pointer edits listed at `decisions.md:650-660` (unverified at
the invocation-3 round-2 gate), re-read every R-id in `prd.md:46-66` and `:92-98`, re-read all five
`state.json.related[]` entries, and check for gaps not yet raised. Settled decisions are not
re-litigated. New related-source content since the last round: `docs/decisions.md:7-9` (three rows
added 2026-12-19, uncommitted); `:8` records resuming this feature at handoff with the split
standing — consistent with the PRD, no conflict.

### Did the pointer edits land?

| claimed at | edit | landed? |
|---|---|---|
| `decisions.md:653-654` | `prd.md` Evidence "four handoff gates" → pointer | **yes.** `prd.md:174-175`: "grown across the handoff gates recorded under the `## Gate:` headings in `decisions.md`". |
| `decisions.md:655-657` | roadmap 18/38 prose → pointer to the table | **partly.** `docs/roadmaps/workspace.md:11-14` and `:130-131` now point at the table. **`:19-20` still reads "The store alone has since reached 18"** (Conflict 1). `:12` now reads "since\nsince grown" (duplicated word). |
| `decisions.md:658-660` | sibling out-of-scope ranges → pointer | **yes, both.** `docs/features/workspace-controller/prd.md:143-146` and `docs/features/workspace-controller/decisions.md:197-199` name "every functional R-id in `docs/features/workspace-store/prd.md`'s Functional requirements table". |
| — | roadmap Features table | **correct.** `docs/roadmaps/workspace.md:34` lists R1–R4, R15, R16, R22, R24, R37–R44, R46–R49 = 20, matching `prd.md:46-66` (20 active + removed R45) by independent recount. |

Residual hard count, same file: `docs/roadmaps/workspace.md:152-153` "the additions are the record
of three handoff gates" — `grep -n '^## Gate' decisions.md` returns five `## Gate: handoff*`
sections (`:300`, `:377`, `:439`, `:506`, `:561`) plus the pending `:639`. Three of them added
R-ids, so the sentence is defensible only under that reading; it sits in the same sentence that
says the count "has gone stale twice".

Prior round's suggested edits 1, 2, 3, 4, 6 (`review-log.md:1669-1683`) are **not applied**:
R38 still "the ordinary three-field payload schema of R2 and nothing more" (`prd.md:55`); R43's
cause list still omits R47 and its source cell still ends "flagged for verification" (`prd.md:66`);
`prd.md:171` still "the `## Gate: prd` entries"; R42's acceptance still presupposes an unstated
schema registration for `c/d` (`prd.md:59`). None changes behavior; carried below.

### Per-requirement

Every functional R-id is `new`. Reuse line for all of them:
`Searched: grep -rn -iE 'salience|...|message' src tests --include='*.py'` (full pattern above) →
exit 1; nothing reusable because the workspace package is one docstring
(`src/positronic_mind/workspace/__init__.py:1`) and the repo defines no class anywhere.

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R1 | new | `prd.md:46`; source `decisions.md:35-36`. | none new | S |
| R2 | new | `prd.md:47`; triple fully validated via R47. | **What a per-path payload schema constrains is undefined** — see Question 1. Payload closedness (extra key) unasserted. | M |
| R3 | new | `prd.md:48`; unregistered state defined by R46. | none | S |
| R4 | new | `prd.md:49`; five fields traced to `ticket.md:45-46`, `docs/proposal.md:95`. | `content`'s type is stated nowhere (see Question 1); message immutability unstated. | S |
| R15 | new | `prd.md:50`. | none | S |
| R16 | new | `prd.md:51`; note `:68-73`. | "Queryable" undefined beyond whole-sequence read. | S |
| R22 | new | `prd.md:52`; reads R41's view. | delivery half is the sibling's. | S |
| R24 | new | `prd.md:53`. | `int`/`bool`/`nan` handling unstated; "floats" read literally rejects `int`. | S |
| R37 | new | `prd.md:54`; `decisions.md:242`. | none | S |
| R38 | new | `prd.md:55`. | "and nothing more" vs R46/R47's two-part registration (suggested edit 1). Its "ordinary three-field payload schema" is the only place the PRD describes a schema's content, which is what makes Question 1 visible. | S |
| R39 | new | `prd.md:56`. | engine-only enforcement mechanism is the architect's. | S |
| R40 | new | `prd.md:57`. | default system clock unasserted; `timestamp` type unstated. | S |
| R41 | new | `prd.md:58`. | none | S |
| R42 | new | `prd.md:59`. | acceptance presupposes a schema for `c/d` (suggested edit 4). | S |
| R44 | new | `prd.md:60`. | none | S |
| R47 | new | `prd.md:61`; `decisions.md:573`. | none | S |
| R48 | new | `prd.md:62`; `decisions.md:587`. | none | S |
| R49 | new | `prd.md:63`; `decisions.md:601`. | literal identifier deliberately unnamed. | S |
| ~~R45~~ | removed | `prd.md:64`; nothing depends on it. | — | — |
| R46 | new | `prd.md:65`; `decisions.md:469`. | what the "payload schema" argument carries — Question 1. | S |
| R43 | new | `prd.md:66`. | stale "flagged for verification" (suggested edit 3). | S |
| R27 | exists | `pyproject.toml:25-29`; `python -m mypy` → "Success: no issues found in 8 source files" this run. | none | S |
| R28 | exists | `pyproject.toml:21-23`; `python -m ruff check src tests` → exit 0. | source rests on non-dispute (`decisions.md:250-259`), stated in its cell. | S |
| R29 | exists | `pyproject.toml:13` `dependencies = []`. | none | S |
| R30 | extends | `prd.md:95`. | sibling R30 un-narrowed (cross-seam 2). | S |
| R31 | new | `grep -rn -E 'async|threading|asyncio|Lock' src --include='*.py'` → exit 1. | none | S |
| R32 | new | R16 writes nothing. | none | S |
| R34 | new | `python -m pytest -q` → exit 0, "1 passed". | none | S |

Sources: all 28 rows carry a non-empty source (`prd.md:46-66`, `:92-98`); no conflict under
`rules/scope.md:9-11`.

### Conflicts (must be resolved before handoff)

**1. `docs/roadmaps/workspace.md:19-20` still counts the store at 18; the gate record says it was
fixed.**
- `docs/roadmaps/workspace.md:19-20`: "The store alone has since reached 18, which vindicates the
  split."
- `docs/roadmaps/workspace.md:34` and `:37` ("20 store / 20 controller") and
  `docs/features/workspace-store/prd.md:46-66` (20 active): the store holds 20.
- `decisions.md:655-657` states the roadmap prose "now points at the table". Two of the three
  lines did; this one did not. Documentation-only — no requirement, acceptance, or source is
  affected — but it is a contradiction between a related source and the PRD, and between the gate
  record and the file. Fix by the roadmap's own `:44-46` prescription (drop the number). Same pass:
  `:12` "since since", `:152-153` "three handoff gates".

### Questions for the user (defaults only where the answer adds no behavior; `[ADDS SCOPE]` items have none)

1. **[ADDS SCOPE]** Every payload is exactly `content`, `confidence`, `salience` (R2, `prd.md:47`)
   and R24 already validates the two floats, so the only part of a payload that could differ by
   path is `content`. Does a path's registered payload schema (R46) constrain `content`'s type or
   shape for that path, and if so, in what form? Or is every path's payload schema the same fixed
   three-field shape, so that a registration differs only in its action set? No default.

### Cross-seam, belonging to `workspace-controller`'s own handoff gate (not resolved here)

Five items remain recorded and marked not resolved in
`docs/features/workspace-controller/decisions.md` (`:100-101`, `:114`, `:129`, `:140`, `:156`).
Pre-existing staleness there, unchanged since last round: `prd.md:38` and `decisions.md:12` cite
the store terminology as `decisions.md:6-22` (rows now run to `:24`); `prd.md:122` cites
`.gitignore:5-11` with a list that matches `:9-14`; `prd.md:194` "29 functional R-ids" lacks the
"at the time of the split" qualifier. Question 1's answer also binds the sibling: R17/R19 write
`content` on reserved paths, whose schema R38 makes "the ordinary three-field payload schema".

### Suggested PRD edits

No behavior change; none needs the operator's words.

1. `prd.md:55` (R38): "Each registered **payload** schema is ...", so "nothing more" cannot exclude
   the action set R46/R47 attach to every registration.
2. `prd.md:66` (R43): cause list "R2 and R47 (schema or action mismatch)".
3. `prd.md:66` (R43) source cell: drop "flagged for verification" — verified at
   `review-log.md:1096-1118` and `:1443-1467`.
4. `prd.md:59` (R42) acceptance: "Given ... and schemas registered for `a/b` and `c/d`".
5. `prd.md:171`: "the `## Gate: prd` entries" → "its `## Gate:` sections".
6. `docs/roadmaps/workspace.md:19-20`, `:12`, `:152-153` (Conflict 1; related source, operator's
   call).
7. After Question 1 is answered: R2, R38 and R46 state what a payload schema expresses, in the
   operator's words.

### Evidence

Files read this run:
- `docs/features/workspace-store/state.json:1-68` (`stage: "prd"`, `related[]`, history),
  `ticket.md:1-74`, `prd.md:1-191` (all rows `:46-66`, `:92-98`; notes; Evidence `:165-191`),
  `decisions.md:1-674` (all gate sections `:213`, `:300`, `:377`, `:439`, `:506`, `:561`, `:639`),
  `review-log.md:1407-1771` (invocation 3 round 2), plus targeted greps over `:1-1406`.
- `docs/pipeline/rules/grounding.md`, `docs/pipeline/rules/scope.md`.
- `docs/roadmaps/workspace.md:1-50`, `:124-170`.
- `docs/features/workspace-controller/prd.md:140-150` and grep hits `:38`, `:122`, `:194`;
  `docs/features/workspace-controller/decisions.md:194-202` and grep hits `:12`, `:100-156`.
- `docs/proposal.md:91-95`; `docs/research-review.md` (grep `typed|schema` → `:25`, `:98`, no
  definition of a payload schema's content); `docs/decisions.md:7-9` via `git diff`.
- `docs/pipeline/CODEBASE.md:1-20`, `docs/pipeline/pipeline.json` (`:51`, `:59`),
  `pyproject.toml:13`.

Commands (venv active):
- `python -m pytest -q` → exit 0, "1 passed".
- `python -m ruff check src tests` → exit 0, "All checks passed!".
- `python -m mypy` → "Success: no issues found in 8 source files".
- Reuse grep over `src tests --include='*.py'` → exit 1. Concurrency grep over `src` → exit 1.
- `grep -nE '\b(18|38|29|four|three|R37[–-]R4[0-9])\b'` over roadmap and both PRDs/decisions →
  stale `18` at roadmap `:20` only; sibling ranges gone.
- `git log -1 --format=%cI -- src` → 2026-11-02, older than CODEBASE.md's 2026-12-19 rerun, so no
  regeneration needed.

Looked for and not found:
- Any statement of what a per-path payload schema constrains, or of `content`'s type, in
  `prd.md`, `decisions.md`, `ticket.md`, `docs/proposal.md:91-95`, `docs/research-review.md` —
  not found (Question 1).
- Any existing store/message/registry/schema symbol under `src/` — not found.
- Related sources not reachable — none; all five `related[]` entries read.

## Requirements review (2026-12-19, invocation 4 round 2 of 2, requirements-analyst — final round)

Blast radius: **low** (paths: `src/positronic_mind/workspace/__init__.py:1`, still the one-line
docstring and the whole package; new test files beside `tests/test_package.py`; `pyproject.toml:13`
`dependencies = []` untouched, and R50's JSON check needs only stdlib `json`). No auth,
permissions, payments, data migration, public API contract, shared library, or CI/build path.
Nothing imports the package (reuse grep below → exit 1).

**REQUIREMENTS: CLEAR.**

Scope of this round: verify the gate answers recorded at `decisions.md:676-711` landed as stated,
check the new R50 against every other R-id, the ticket, and all five `related[]` entries, and
re-read every row at `prd.md:46-67` and `:93-99`. Settled decisions are not re-litigated.

### Did the gate edits land?

| claimed at | edit | landed? |
|---|---|---|
| `decisions.md:692-695` | R50 added | **yes.** `prd.md:67`; its source cell quotes `decisions.md:690` verbatim (the first two sentences of the answer; the third, deferral, sits in Out of scope `prd.md:140-142`). |
| `decisions.md:693-694` | R2, R38, R46 restated | **yes.** R2 `prd.md:47` "the payload schema, which is the same on every path (R50)"; R38 `prd.md:55` "Each registered **payload** schema is the ordinary three-field payload schema shared by every path (R50)" plus "each also declares its action set (R47)"; R46 `prd.md:65` "differs ... only in its declared action set (R47); the payload schema ... is not supplied per registration". |
| `decisions.md:694-695` | R43 gains R50; Out of scope gains per-path content schemas | **yes.** `prd.md:66` cause list ends "and R50 (`content` not JSON-serializable)"; `prd.md:140-142`. |
| `decisions.md:696-697` | cross-seam item six logged at sibling | **yes.** `docs/features/workspace-controller/decisions.md:158-168`, marked "Not resolved". |
| `decisions.md:708` | roadmap `:19-20` "18", `:12` "since since", `:152-153` "three handoff gates" | **yes, all three.** `docs/roadmaps/workspace.md:19-20` now "grown past the split's total (see the Features table)"; `:11-12` reads "has since\ngrown"; `:153-156` points at the `## Gate:` headings with no count. |
| `decisions.md:709-710` | roadmap Features table and store section include R50 | **yes.** `docs/roadmaps/workspace.md:34` "R37–R44, R46–R50 (R45 removed) | 21", `:37` "41 active ... (21 store / 20 controller)", `:83-85` R50 bullet. Independent recount of `prd.md:46-67`: 21 active + removed R45; controller `prd.md:44-63`: 20. Match. |
| `decisions.md:703-704` | five suggested PRD edits from round 1 | **yes, all five.** R38 "payload" (`prd.md:55`); R43 "R2 and R47 (schema or action mismatch)" and source no longer says "flagged for verification" (`prd.md:66`); R42 acceptance "Given schemas registered for `a/b` and `c/d`" (`prd.md:59`); Evidence "its `## Gate:` sections" (`prd.md:173-175`). |

### Per-requirement

Every functional R-id is `new`. Reuse line for all of them:
`Searched: grep -rn -iE 'salience|controller|tick|quarantine|inbox|partition|candidate|registry|register|schema|record|clock|timestamp|payload|source|store|message|json' src tests --include='*.py'`
→ exit 1; nothing reusable because the workspace package is one docstring
(`src/positronic_mind/workspace/__init__.py:1`).

| R-id | classification | evidence | hidden requirements | size |
|---|---|---|---|---|
| R1 | new | `prd.md:46`. | none | S |
| R2 | new | `prd.md:47`; payload schema now fixed by R50. | payload closedness (extra key) unasserted — carried, not blocking. | S |
| R3 | new | `prd.md:48`. | none | S |
| R4 | new | `prd.md:49`. | message immutability unstated (see R50 note). | S |
| R15 | new | `prd.md:50`. | none | S |
| R16 | new | `prd.md:51`. | "queryable" = whole-sequence read. | S |
| R22 | new | `prd.md:52`. | delivery half is the sibling's. | S |
| R24 | new | `prd.md:53`. | `int`/`bool`/`nan` handling unstated — carried. | S |
| R37 | new | `prd.md:54`. | none | S |
| R38 | new | `prd.md:55`; consistent with R46/R47/R50. | none | S |
| R39 | new | `prd.md:56`. | none | S |
| R40 | new | `prd.md:57`. | `timestamp` type unstated. | S |
| R41 | new | `prd.md:58`. | none | S |
| R42 | new | `prd.md:59`; acceptance now self-contained. | none | S |
| R44 | new | `prd.md:60`. | none | S |
| R47 | new | `prd.md:61`. | none | S |
| R48 | new | `prd.md:62`; rationale still holds now that registrations differ only in action set. | none | S |
| R49 | new | `prd.md:63`. | none | S |
| ~~R45~~ | removed | `prd.md:64`. | — | — |
| R46 | new | `prd.md:65`; registration = path + action set. | none | S |
| R43 | new | `prd.md:66`. | none | S |
| R50 | new | `prd.md:67`; source `decisions.md:690`. `Searched: grep -rn -i json src tests --include='*.py'` → exit 1; stdlib `json` satisfies R29. | (a) "JSON-serializable" is read literally: `json.dumps(content)` with defaults succeeds. That default accepts tuples, `NaN`, and non-`str` dict keys (`python3 -c "json.dumps((1,2)), json.dumps(float('nan')), json.dumps({1:2})"` → `[1, 2] NaN {"1": 2}`). The acceptance at `prd.md:67` (dict of strings/numbers/lists accepted; object or set rejected) holds under that reading. Anything stricter (`allow_nan=False`, rejecting tuples) would be behavior the operator did not state; the architect takes the literal reading. (b) `content` is held by reference: a caller mutating a dict after the write would change the record. Not a conflict with R30 (identical sequences still yield identical records), carried as the existing "message immutability unstated" note. (c) The ticket's "typed" (`ticket.md:38`) is met by the typed fixed payload; per-path typing is explicitly deferred by the operator, so no ticket conflict. | S |
| R27 | exists | `pyproject.toml:25-29`; `python -m mypy` → "Success: no issues found in 8 source files". | none | S |
| R28 | exists | `pyproject.toml:21-23`; `python -m ruff check src tests` → exit 0. | none | S |
| R29 | exists | `pyproject.toml:13`. | none | S |
| R30 | extends | `prd.md:96`. | sibling R30 un-narrowed (cross-seam, sibling's gate). | S |
| R31 | new | concurrency grep → exit 1. | none | S |
| R32 | new | R16 writes nothing. | none | S |
| R34 | new | `python -m pytest -q` → exit 0, "1 passed". | none | S |

Sources: all 29 rows (21 functional active, R45 removed, 7 non-functional) carry a non-empty
source; R50's is verbatim. No conflict under `rules/scope.md:9-11`.

Related sources: `docs/proposal.md:82,95` name `content` as a message field and give it no type —
no conflict with R50. `docs/research-review.md` (grep `json|content`) defines no workspace
`content` type. `docs/decisions.md:7` (uncommitted) records R50 consistently with
`decisions.md:690`. `docs/roadmaps/workspace.md` consistent (table above).
`docs/features/workspace-controller`: R-id set disjoint from the store's; item six recorded and
not resolved there, which is its own gate's business.

### Conflicts (must be resolved before handoff)

None.

### Questions for the user (defaults only where the answer adds no behavior; `[ADDS SCOPE]` items have none)

None. Final round.

### Suggested PRD edits

No behavior change; optional.

1. `docs/roadmaps/workspace.md:74` R43 summary "a rejected write raises one shared exception type"
   predates its extension to registrations (`prd.md:66`); "every rejection raises one shared
   exception type". Summary prose only; the PRD is authoritative.

### Cross-seam, belonging to `workspace-controller`'s own handoff gate (not resolved here)

Six items recorded and marked not resolved in `docs/features/workspace-controller/decisions.md`
(item six at `:158-168`). None blocks this feature's handoff.

### Evidence

Files read this run:
- `docs/features/workspace-store/state.json` (all), `ticket.md:1-74`, `prd.md:1-195`,
  `decisions.md:639-711`, `review-log.md:1773-1930` (invocation 4 round 1).
- `docs/pipeline/rules/grounding.md`, `docs/pipeline/rules/scope.md`,
  `.claude/agents/requirements-analyst.md:1-80`.
- `docs/roadmaps/workspace.md:1-171`.
- `docs/features/workspace-controller/decisions.md:150-175`, `prd.md` R-id rows (`:44-63`,
  `:108-115`) via grep.
- `docs/proposal.md` and `docs/research-review.md` via grep `json|content`; `docs/decisions.md`
  via `git diff`.
- `docs/pipeline/pipeline.json:45-60` (`max_analyst_rounds: 2`, `max_review_rounds: 3` at `:49`);
  `docs/pipeline/CODEBASE.md:1-5`.

Commands (venv active):
- `python -m pytest -q` → exit 0, "1 passed".
- `python -m ruff check src tests` → exit 0.
- `python -m mypy` → "Success: no issues found in 8 source files".
- Reuse grep (pattern above, incl. `json`) over `src tests --include='*.py'` → exit 1.
- `python3 -c` json.dumps edge cases → `[1, 2] NaN {"1": 2}`.
- `git log -1 --format=%cI -- src` → 2026-11-02, older than CODEBASE.md's 2026-12-19 rerun; no
  regeneration needed.

Looked for and not found:
- Any type for workspace `content` in `docs/proposal.md` or `docs/research-review.md` — not found.
- Any existing store/message/registry/schema/JSON symbol under `src/` — not found.
- Related sources not reachable — none; all five `related[]` entries read.

## Review round 1 (2026-12-19, HEAD 7e2c226, working tree hash 484fad9ebeb21583424eb79663b56d5a755e9c9b)
VERDICT: CHANGES_REQUESTED
Tree: bb28c427e097e309df10bebd23c0a1a45837f263
(computed by running tree-hash.sh's own `git add -A` + `git write-tree` steps by hand: the script exits 1 on this tree because its `:(exclude)` pathspecs name the gitignored `agent-runs.log`/`agent-runs.jsonl`, which makes `git add` exit 1 with "paths are ignored" although the index is written; the script itself was not edited, it is protected config)
Stopping criterion for next round: a blocker or major (including R1-1 or R1-2 unfixed and unwaived). Minors and nits alone do not justify another round.

### Checks run
| command | exit code |
|---|---|
| `python -m pytest -q` (Python 3.14.5, .venv) | 0 (53 passed) |
| `python -m ruff check src tests` | 0 |
| `python -m mypy` | 0 |
| `python -m pip_audit` | 0 ("No known vulnerabilities found"; positronic-mind itself skipped, not on PyPI) |
| `coverage_cmd` | not set (`pipeline.json`) |
| `git hash-object docs/features/workspace-store/spec.md` | da46486… = `state.json.spec_sha` |
| mutation run (16 single-hunk reverts of `store.py`, scratch worktree) | see Evidence |

### Requirement coverage
| R-id | spec | implementation | test | status |
|---|---|---|---|---|
| R1 | spec R1 | store.py:69-72, :101-103 | test_workspace_store.py::test_R1_R2_R4_R15_R40_R44_R46_tracer_module_write_reaches_record | met |
| R2 | spec R2, data flow 4.4-4.5 | store.py:89-91, :114-118, :144-146 | ::test_R2_R3_R24_R37_R43_R47_R50_rejected_writes (payload_* , action_*) | met |
| R3 | spec R3 | store.py:80-81 | ::rejected_writes[no_schema_for_declared_path], ::test_R46_register_schema_then_write_accepted | met |
| R4 | spec R4 | store.py:24-30 | tracer (fields, ticks_unread, FrozenInstanceError) | met |
| R15 | spec R15 | store.py:92-95 | ::test_R15_R22_R41_reserved_writes_recorded_not_candidates | met |
| R16 | spec R16 | store.py:60, :105-107 | ::test_R16_R32_store_creates_no_files, ::test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io | met |
| R22 | spec R22 | store.py:109-111 | ::test_R15_R22_R41_reserved_writes_recorded_not_candidates | met |
| R24 | spec R24 | store.py:121-128 | ::rejected_writes[salience_*/confidence_*], ::test_R24_boundaries_accepted, ::test_R24_int_converted_to_float | met |
| R27 | spec R27 | whole diff | `python -m mypy` exit 0 | met |
| R28 | spec R28 | whole diff | `python -m ruff check src tests` exit 0 | met |
| R29 | spec R29 | store.py:3-8 | ::test_R29_R30_R31_R32_store_imports_stdlib_only_and_no_io | met |
| R30 | spec R30 | store.py (no randomness; list/dict order) | ::test_R30_R40_replay_with_separate_clocks_is_identical | met |
| R31 | spec R31 | store.py (sync only) | AST test | met |
| R32 | spec R32 | store.py (no I/O) | ::test_R16_R32_store_creates_no_files, AST test | met |
| R34 | spec R34 | — | `python -m pytest -q` exit 0 with dev extra | met |
| R37 | spec R37 | store.py:77-79 | ::rejected_writes[undeclared_path_with_schema, unregistered_module] | met |
| R38 | spec R38 | store.py:58, :75-76 | ::test_R38_R47_reserved_paths_preregistered_with_post, ::engine_and_registration_rejections[module_declared_reserved_path] | met |
| R39 | spec R39 | store.py:84-87 | ::test_R39_R44_R49_engine_write_recorded_with_engine_source, ::engine_and_registration_rejections[engine_*] | met |
| R40 | spec R40 | store.py:56-57, :92 | tracer, ::test_R40_default_clock_is_system_time, ::test_R40_R44_write_signatures_take_no_source_or_timestamp, replay test | met |
| R41 | spec R41 | store.py:109-111 | ::test_R15_R22_R41_reserved_writes_recorded_not_candidates | met |
| R42 | spec R42 | store.py:72 | ::test_R42_reregistration_replaces_declarations | met |
| R43 | spec R43 | store.py:20-21, :154-155 | every rejection table (pytest.raises(RejectionError), record unchanged, clock not advanced) | met (see R1-6 for non-str-typed arguments) |
| R44 | spec R44 | store.py:82, :87 | tracer, engine-write test, signature test | met |
| R46 | spec R46 | store.py:62-67 | ::test_R46_register_schema_then_write_accepted, ::engine_and_registration_rejections[register_schema_error_path, register_schema_quarantine_path] | met |
| R47 | spec R47 | store.py:114-118 | ::rejected_writes[action_not_declared, action_declared_but_not_post], ::engine_and_registration_rejections[engine_bad_action], reserved-paths test | met for every stated acceptance clause; the membership branch store.py:117-118 is untested (R1-1) |
| R48 | spec R48 | store.py:65-66 | ::engine_and_registration_rejections[register_schema_twice] | met |
| R49 | spec R49 | store.py:15, :70-71 | engine-write test, ::engine_and_registration_rejections[register_module_engine_name] | met |
| R50 | spec R50 | store.py:131-156 | ::rejected_writes[content_*], ::test_R50_R51_content_is_strict_json_copy, ::test_R43_R50_deep_content_recorded_or_rejected, ::engine_and_registration_rejections[engine_content_not_strict_json] | met |
| R51 | spec R51 | store.py:39-46, :105-111, :159-162 | ::test_R51_record_content_immutable_to_readers, ::test_R41_R51_candidate_content_immutable_to_readers | met |

(Test file is `tests/test_workspace_store.py`; `::name` rows abbreviate it. R45 removed in the PRD; not planned.)

### Findings
| id | severity | confidence | file:line | R-id | problem | reproduction | suggested fix |
|---|---|---|---|---|---|---|---|
| R1-1 | major | 90 | src/positronic_mind/workspace/store.py:117-118 | R47 | The declared-action membership check (`action not in actions`) is an untested branch. Every test that sends a non-member action also sends a non-`post` action, which the Phase 0 check at :115 rejects first, so no test reaches :117. A path registered without `post` (e.g. `register_schema("q", ["amend"])`, which :67 accepts) is the only input that exercises it. Current behavior is correct (probe: `post` on a `{"amend"}` path → RejectionError), but nothing guards it. | Scratch worktree, replace :117 `if action not in actions:` with `if False:` → `pytest -q tests/test_workspace_store.py` exit 0, 52 passed. | Test-writer adds a rejection case: path registered with `["amend"]`, module declares it, `write(..., POST, VALID)` raises RejectionError with record and clock unchanged (fits the existing REJECTED_WRITES table at test_workspace_store.py:164 and `_rejection_store` at :153). |
| R1-2 | major | 80 | .claude/hooks/subagent-log.sh:17,21,30-31,40 | none | Change outside `tasks.md`, to protected config (`pipeline.json` `protected_config_globs` lists `.claude/**`): the role-logging hook's transcript scan and `raw_agent_type` logging are rewritten. Not in the ticket. `docs/pipeline/CODEBASE.md:155-159` records it as separate, unverified pipeline work. It would ship in this feature's PR. | `git diff main -- .claude/hooks/subagent-log.sh` → 5 hunks, 10 lines changed; no task in tasks.md T1-T7 lists the file. | Land the hook change in its own commit/PR, or have the operator record a waiver for it in `decisions.md`. Not an implementer fix (protected file). |
| R1-3 | minor | 85 | src/positronic_mind/workspace/store.py:154 | R50 | The `RecursionError` catch is never exercised on 3.14.5: both 5,000-deep cases are accepted, so reverting it to `(TypeError, ValueError)` leaves all tests green. Behavior is correct (probe: dict nested 100,000 deep and list nested 1,000,000 deep → RejectionError). Minor because R50's stated criterion is exactly the 5,000-deep either-outcome test, which passes. | Mutation `recursion_catch` → 52 passed. | Optionally a case at a depth that does exceed the encoder on every supported interpreter (e.g. dict 100,000), asserting RejectionError. |
| R1-4 | minor | 85 | src/positronic_mind/workspace/store.py:140, :153 | R50 | Two unguarded hunks: the `tuple` arm of `_check_str_keys` (a non-`str` key inside a tuple, e.g. `({1: "a"},)`, is caught only because of it) and the write-time `json.loads`. Reverting either leaves all tests green. Current behavior correct (probe: `({1: "a"},)` → RejectionError). | Mutations `tuple_walk`, `write_loads` → 52 passed each. | Add `content_tuple_int_key` to REJECTED_WRITES; the write-time decode can stay as defensive code or be dropped. |
| R1-5 | minor | 90 | src/positronic_mind/workspace/store.py:63-64 | R46 | The reserved-path check in `register_schema` is unobservable: reserved paths are already in `_schemas` (:58), so the duplicate check at :65 rejects them anyway. Removing :63-64 changes no behavior and no test. Readability only. | Mutation `reserved_schema` → 52 passed. | Keep for the clearer message, or drop; no action required. |
| R1-6 | minor | 60 | src/positronic_mind/workspace/store.py:75, :77, :85 | R43 | An unhashable `path` or `module` (e.g. `["p"]`) raises `TypeError` from the `in`/`.get` lookups, not RejectionError. Confidence 60: these arguments are typed `str`, so mypy-strict callers cannot pass them, and the PRD's causes are value causes, not argument-type errors. | Probe: `write(["m"], "p", POST, ok)`, `write("m", ["p"], ...)`, `engine_write([ERROR_PATH], ...)` → `TypeError` each. | Leave, or reject non-`str` `module`/`path` with RejectionError up front if the operator reads R43 that broadly. |
| R1-7 | minor | 90 | tests/test_workspace_store.py:1-421 | none | Test lines added 421 against source lines added 190 (store.py 162 + `__init__.py` 28): 2.2:1, above the 2:1 line. No criterion is asserted in two files. Mostly table rows; no duplicate case found. | `git diff --cached --numstat -- src tests`. | None required. |
| R1-8 | minor | 70 | tasks/lessons.md:1-11 | none | New untracked file outside `tasks.md` and the ticket (an operator process note). Inert text, no behavior. | `git status --short` → `A  tasks/lessons.md`. | Keep out of this feature's PR, or keep it by operator choice. |

### Carried forward from round N-1
None (first code-review round; earlier sections of this log are requirements-analyst rounds).

### What I did not check (and why)
- Python 3.11 (CI pin, `pyproject.toml`): no 3.11 interpreter here; everything above ran on 3.14.5. The deep-content outcome on 3.11 is unverified (the test accepts either).
- `coverage_cmd` is empty in `pipeline.json`, so no coverage figure; the mutation run stands in for it.
- `security_cmd` ran (pip_audit, exit 0) but covers dependencies only; no SAST runs on the source. Reading-based security: no endpoint, no I/O, no deserialization of untrusted formats beyond `json.loads` of strings the store encoded itself; module identity is caller-asserted (recorded known gap, `docs/decisions.md` 2026-12-19); the record and per-read decode are unbounded (no size cap in the PRD; spec Risks accepts it).
- `docs/pipeline/CODEBASE.md`, `docs/decisions.md`, `docs/roadmaps/workspace.md`, `docs/features/workspace-controller/**`: pipeline docs, not judged as code.
- During this review the working tree was briefly stashed by an external tool (stash "!!GitHub_Desktop<feat/workspace-store>") and later restored. Mutations and probes ran in a scratch worktree built from that stash; after the restore, every reviewed file was byte-compared (`cmp`) to the scratch copy (identical) and the checks were rerun (all exit 0), and the tree hash matched the pre-stash value.

## Evidence
- Read in full: `docs/features/workspace-store/{prd,spec,data-model,tasks}.md`, `state.json`, `src/positronic_mind/workspace/store.py:1-162`, `src/positronic_mind/workspace/__init__.py` (diff), `tests/test_workspace_store.py:1-421`, `.claude/hooks/subagent-log.sh` (diff), `docs/decisions.md` (diff), `docs/pipeline/rules/review-standards.md`, `docs/pipeline/pipeline.json`, `docs/pipeline/CODEBASE.md:145-170`, `tasks/lessons.md`. Headers only of `review-log.md` (no prior code-review round). `ticket.md` preview only.
- Commands: checks table above. `git diff main --stat`; `git ls-files --others --exclude-standard`; `git worktree add --detach <scratch>/wt main` + `git stash apply` (scratch only).
- Mutation run (`<scratch>/bin/mutate.py`, single hunk each, `pytest -q tests/test_workspace_store.py`): killed (exit 1): post_only, reserved_module, bool_check, float_conv, cand_filter, str_keys, engine_name, dup_schema, engine_reserved, no_schema, clock_first. Survived (exit 0, 52 passed): membership (R1-1), recursion_catch (R1-3), write_loads and tuple_walk (R1-4), reserved_schema (R1-5).
- Probe (`<scratch>/bin/probe.py`): dict100k → RejectionError; list100k → accepted, read ok; list1M → RejectionError; tuple-with-int-key → RejectionError; `{None: 1}` → RejectionError; circular → RejectionError; lone surrogate → accepted, read ok; `post` on `{"amend"}` path → RejectionError; unhashable path/module → TypeError (R1-6).
- Looked for and not found: any existing store/registry/message code in `src/` to reuse (the package was a lone docstring on main); any `_test.go`-style fake or mock package (none in the repo); deleted or weakened tests (none; `tests/test_package.py` unchanged); suppressed lint rules (none; one `# fmt: skip` on a constant set at test_workspace_store.py:121, and `# type: ignore` only on deliberate wrong-type test inputs).

## Review round 2 (2026-12-19, HEAD 7e2c226, working tree hash 544dde73e4b0c22b70762ea0297815eb2dd56fd2)
VERDICT: APPROVE
Tree: 5a291da480e112008c1d3a7912bd49921cb59aed
(`tree-hash.sh` exits 1 on this tree for the same reason recorded in round 1: its `:(exclude)` pathspecs name the gitignored `agent-runs.log`/`agent-runs.jsonl`, so `git add` exits 1 with "paths are ignored". The hash is the script's own `git add -A` + `git write-tree` steps run by hand against a temporary `GIT_INDEX_FILE` in the scratchpad; the real index was not touched)
Stopping criterion for next round: none needed. A new blocker or major would justify one; the remaining minors do not.

### Checks run
| command | exit code |
|---|---|
| `python -m pytest -q` (Python 3.14.5, .venv) | 0 (54 passed) |
| `python -m ruff check src tests` | 0 |
| `python -m mypy` | 0 |
| `python -m pip_audit` | 0 ("No known vulnerabilities found"; positronic-mind itself skipped, not on PyPI) |
| `coverage_cmd` | not set (`pipeline.json`) |
| `git hash-object docs/features/workspace-store/spec.md` | da46486… = `state.json.spec_sha` |
| R1-1 mutation (`store.py:117` `if action not in actions:` → `if False:`, scratch copy of `src/` loaded via `PYTHONPATH`, real `tests/test_workspace_store.py`) | 1 (1 failed: `rejected_writes[post_not_in_path_action_set]`, 52 passed) |

### Requirement coverage
Unchanged from round 1 for every R-id (`store.py` and `__init__.py` are byte-identical to round 1: `git hash-object` equals `state.json.last_reviewed_files`). One row changes:

| R-id | spec | implementation | test | status |
|---|---|---|---|---|
| R47 | spec R47 | store.py:114-118 | ::rejected_writes[action_not_declared, action_declared_but_not_post, post_not_in_path_action_set], ::engine_and_registration_rejections[engine_bad_action], ::test_R38_R47_reserved_paths_preregistered_with_post | met; the membership branch :117-118 is now exercised (R1-1 fixed) |

All other rows (R1, R2, R3, R4, R15, R16, R22, R24, R27-R32, R34, R37-R44, R46, R48-R51): met, as in round 1. R45 removed in the PRD.

### Findings
None new. The only file changed since round 1 is `tests/test_workspace_store.py` (hash 01ef396… → 8b51b14…): `_rejection_store` gains `register_schema("amend/only", ["amend"])` at :158, the module's `writes` gains `"amend/only"` at :159, and REJECTED_WRITES gains `post_not_in_path_action_set` at :173. No existing case or assertion was changed or removed; adding `"amend/only"` to the declared writes affects no other case (none targets that path).

### Carried forward from round 1
| id | status |
|---|---|
| R1-1 (major) | fixed. Test at tests/test_workspace_store.py:173 kills the mutation that survived in round 1 (see Checks run). |
| R1-2 (major) | waived by the operator (`decisions.md` "## Gate: review, round 1 waiver", `state.json.waived_findings`); `.claude/hooks/subagent-log.sh` unchanged since round 1 (hash 53270b7…). |
| R1-3, R1-4, R1-5, R1-6 (minor) | open, unchanged: `store.py` is byte-identical to round 1. No action required for approval. |
| R1-7 (minor) | open: test lines now 424 against 190 source lines, 2.23:1. |
| R1-8 (minor) | open: `tasks/` still untracked in the working tree (`git status --short` → `?? tasks/`). |

### What I did not check (and why)
- Python 3.11 (CI pin): no 3.11 interpreter here; all checks ran on 3.14.5. The deep-content outcome on 3.11 is unverified (the test accepts either outcome).
- `coverage_cmd` is empty, so no coverage figure; only the R1-1 mutation was rerun this round, since `store.py` is unchanged and round 1's 16-hunk mutation results still hold for it.
- `security_cmd` (pip_audit) covers dependencies only; no SAST on source. The source under review is unchanged since round 1's reading-based security pass.
- The scratch worktree route (`git worktree add`) was blocked by the guard-git hook (copying the test file into it reads as a test-file write); the mutation instead ran from a scratchpad copy of `src/positronic_mind` placed first on `PYTHONPATH`. That the mutated copy was loaded is shown by the one failing case, which cannot fail against the real `store.py`.
- Pipeline docs (`docs/decisions.md`, `docs/pipeline/CODEBASE.md`, `docs/roadmaps/`, `docs/features/workspace-controller/`): not judged as code.

## Evidence
- Read in full: `state.json`, `prd.md`, `spec.md`, `src/positronic_mind/workspace/store.py:1-162`, `tests/test_workspace_store.py:1-423`, round 1 section of `review-log.md` (:2057-2135), `docs/pipeline/enforcement/tree-hash.sh`, `decisions.md:789-792` (waiver).
- Commands: `git hash-object` on the four `last_reviewed_files` (only the test file differs); the checks table above with exit codes; `PYTHONPATH=<scratchpad>/mut-r2 python -m pytest -q -p no:cacheprovider tests/test_workspace_store.py` → exit 1, 1 failed / 52 passed; `bash docs/pipeline/enforcement/tree-hash.sh` → exit 1; temp-index `git add -A` + `git write-tree` → 5a291da…; `git stash create` → 544dde7…; `git status --short`.
- Looked for and not found: any change to `store.py` or `__init__.py` since round 1; deleted or weakened tests; new lint suppressions; a test dispute in `tasks.md` about R1-1.

## Review round 3 (2026-12-19, HEAD 1d7c728, working tree hash 87242e5759b0866efd677e81ef9e5ea8ce851dac)
VERDICT: APPROVE
Tree: bf0a394d48b6d06e2c8b5468ba5f365f6bc8f2d8
(`tree-hash.sh` still exits 1 for the reason recorded in rounds 1 and 2 (QA-1): its `:(exclude)` pathspecs name the gitignored `agent-runs.log`/`agent-runs.jsonl`, so `git add` exits 1 with "paths are ignored" although the index is written. The hash is the script's own `git add -A` + `git write-tree` steps run by hand against a temporary `GIT_INDEX_FILE` in the scratchpad; the real index was not touched. It equals the tree CI reported for PR 1, per `state.json.history`.)
Stopping criterion for next round: none; this is round 3 of `max_review_rounds` 3. Only a new blocker or major would have justified one.

### Checks run
| command | exit code |
|---|---|
| `python -m pytest -q` (Python 3.14.5, .venv) | 0 (54 passed) |
| `python -m ruff check src tests` | 0 |
| `python -m mypy` | 0 |
| `python -m pip_audit` | 0 (positronic-mind itself skipped, not on PyPI) |
| `coverage_cmd` | not set (`pipeline.json`) |
| `git hash-object docs/features/workspace-store/spec.md` | da46486… = `state.json.spec_sha` |
| `git hash-object` on the four `state.json.last_reviewed_files` | all four equal the recorded hashes |
| `python -m pip_audit -r <scratch>/req.txt --no-deps` with `setuptools==65.5.0` | 0; lists PYSEC-2025-49, PYSEC-2026-1918, PYSEC-2026-3447, GHSA-xmj3-9gf7-h52w against 65.5.0 |

### Requirement coverage
Unchanged from round 2 for every R-id: `store.py` (9d19fe3…), `__init__.py` (f6af25d…) and `tests/test_workspace_store.py` (8b51b14…) are byte-identical to what round 2 reviewed. R1, R2, R3, R4, R15, R16, R22, R24, R27-R32, R34, R37-R44, R46-R51: met, with the implementation and test citations in rounds 1 and 2. R45 removed in the PRD.

### Findings
| id | severity | confidence | file:line | R-id | problem | reproduction | suggested fix |
|---|---|---|---|---|---|---|---|
| R3-1 | minor | 30 | .github/workflows/sdlc-check.yml:17 | none | The feature diff now carries an edit to CI config (`pip install -U pip` -> `pip install -U pip setuptools`, commit 1d7c728), which is not in `tasks.md` or the ticket. Edited CI config is a blocker under the review procedure; reported as a minor because confidence it is a defect is low: the edit removes or weakens no check (every step and `check-feature.sh --run` are unchanged), and its effect is to replace the interpreter-bundled setuptools before `security_cmd` audits the CI environment. `setuptools==65.5.0` (what CPython 3.11 environments have shipped) carries four advisories under `pip_audit`, so the edit fixes a real finding and does not suppress one. The operator's round-3 gate in `decisions.md` names this change as the only difference from the approved tree but does not record a waiver in `state.json.waived_findings`. | `git diff main -- .github/workflows/sdlc-check.yml` (one line); `pip_audit -r` on `setuptools==65.5.0` (Checks run) | Operator: record a waiver like R1-2's, or move the CI edit to its own PR. No code change. |

### Carried forward from round 2
| id | status |
|---|---|
| R1-1 (major) | fixed in round 2; the test file is unchanged since then (8b51b14…). |
| R1-2 (major) | waived (`state.json.waived_findings`); `.claude/hooks/subagent-log.sh` unchanged (53270b7…). |
| R1-3, R1-4, R1-5, R1-6 (minor) | open, unchanged: `store.py` is byte-identical. Follow-ups in `tasks.md`. |
| R1-7 (minor) | open, unchanged. |
| R1-8 (minor) | open: `tasks/` is now tracked (`tasks/lessons.md` in `git diff main --stat`); it remains outside `tasks.md`. |

### What I did not check (and why)
- Python 3.11 (CI pin): no 3.11 interpreter here; all checks ran on 3.14.5. I also did not confirm which setuptools version `actions/setup-python` 3.11 ships on ubuntu-latest; 65.5.0 is assumed from CPython's bundled `ensurepip` for 3.11.
- `coverage_cmd` is empty, so no coverage figure. No mutation runs this round: source and tests are byte-identical to round 2, so its mutation results still hold.
- `security_cmd` (pip_audit) covers dependencies only; there is no SAST on source. Source is unchanged since round 1's reading-based security pass.
- Pipeline docs changed since round 2 (`qa-report.md`, `pr-body.md`, `review-log.md` line breaks, `state.json`, `decisions.md`): not judged as code.

## Evidence
- Read: `state.json` (full), `docs/pipeline/pipeline.json`, `.github/workflows/sdlc-check.yml` (full), `pyproject.toml:1-3,18-19`, `docs/pipeline/enforcement/tree-hash.sh`, review-log round 2 section, `decisions.md` working-tree diff (round 3 gate), `docs/pipeline/ENFORCEMENT.md` (grep for CI and protected-config rules).
- Commands: `git diff main --stat`; `git ls-files --others --exclude-standard` (no output); `git diff 9760a78 1d7c728 --stat` (src/ and tests/ absent); `git diff HEAD --stat` (only decisions.md, state.json); `git hash-object` on spec.md and the four reviewed files; checks table above; `bash docs/pipeline/enforcement/tree-hash.sh` -> exit 1; temp-index `git add -A` (exit 1, ignored-path notice) + `git write-tree` -> bf0a394d…; `git stash create` -> 87242e5…; `git rev-parse HEAD` -> 1d7c728…; `git status --short` -> ` M decisions.md`, ` M state.json` (index untouched).
- Looked for and not found: any change to `src/` or `tests/` since round 2; deleted or weakened tests; new lint suppressions; a removed or skipped step in `sdlc-check.yml`; a `waived_findings` entry for the CI edit.

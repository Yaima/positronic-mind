# Ticket: workspace-controller

Source: docs/proposal.md Build plan, Phase 0 row (line 215); Architecture (lines 91-95);
Evaluation module table (line 239); docs/decisions.md entry 2026-10-28.
Split from `workspace-store` per `docs/roadmaps/workspace.md`, approved at the prd gate.
Recorded: 2026-11-06T15:57:08Z by Yaima Valdivia

## Request, verbatim

This feature is the tick half of the Phase 0 global workspace. It was split out of
`workspace-store`, whose ticket carries the same source text; the quotes below are the portions
that govern the tick. Quoted from `docs/proposal.md`, which `AGENTS.md` names as the design
authority. Nothing here is paraphrased.

From the Build plan, Phase 0 "Substrate" row (`docs/proposal.md:215`), Build column:

> OLMo-3-7B base (later 32B) as GGUF Q5 under llama.cpp on an owned 24 to 48 GB rig; global
> workspace as a typed, partitioned store with validated writes, salience competition, and a
> controller that picks at most three modules per tick; LLM core, working memory, and
> execution as the first modules

From Architecture (`docs/proposal.md:91`):

> The target integration pattern is a global workspace. Each cycle, modules post messages with
> a salience score, the highest-salience message wins, and the workspace broadcasts it to every
> module. When the winning message is a proposed action, it goes to the veto check: the
> conscience LLM evaluates it against the natural-language principles first, then AgentTrust ID
> enforces the structured rules (see Value representation). Denied or elevation\_required
> actions go to the user as approval cards. Every workspace message is recorded, and that
> record is the why trace.

From Architecture (`docs/proposal.md:93`), the two mitigations:

> the workspace is a typed, partitioned store with validated structured writes (the BIGMAS
> path, action, payload schema) and a controller that selects at most three modules per tick,
> and the Phase 6 ablation compares the workspace against a single ReAct-style loop on the same
> task suite so the choice is measured rather than assumed

From the Evaluation module table (`docs/proposal.md:239`):

> | Salience competition | The highest-salience message wins each cycle and reaches every module |

From Evaluation (`docs/proposal.md:234`):

> Each module has one pass/fail test, written before the module is built, and the Build plan
> names a decision experiment per phase.

From `docs/decisions.md`, entry dated 2026-10-28:

> | 2026-10-28 | Global workspace from Phase 0, with a single-loop comparison arm in Phase 6 | proposal, Architecture |

## Explicit constraints the human stated

- `docs/proposal.md:93`: "a controller that selects at most three modules per tick" — stated as
  a mitigation, not a tunable. Three remains the default; the prd gate made the value a
  constructor parameter without changing the default.
- `docs/proposal.md:239`: the winning message "reaches every module" — satisfied by delivery to
  every registered module's inbox, including quarantined ones, while execution is capped.
- `docs/proposal.md:91`: "Every workspace message is recorded, and that record is the why
  trace."
- `docs/proposal.md:93`: the workspace must remain comparable against "a single ReAct-style loop
  on the same task suite" in Phase 6, so every guard added at the grill and prd gates carries a
  disabling value.
- `AGENTS.md` Repo facts: "No DB, queues, or API layer yet (Phase 0)." `pyproject.toml:13`
  declares `dependencies = []`.
- `AGENTS.md` Repo facts, design constraints: "every side-effecting action records a decision
  event; instance data stays out of the repo."

## Explicitly out of scope (human stated)

- The store itself: the message type, schema registry, write validation, write-path
  declarations, and the record. Those are `workspace-store` (R1–R4, R15, R16, R22, R24, R37),
  which this feature depends on.
- The OLMo-3-7B GGUF substrate and llama.cpp integration.
- LLM core, working memory, and execution modules. This feature executes modules through the
  interface; it implements none of them.
- The 50-task owner-written baseline suite and token-cost-per-task recording.
- The veto check, conscience LLM, and AgentTrust ID rules (Phase 1).
- Approval cards and any user-facing surface.
- Concurrency: ticks are sequential and single-threaded.
- Auto re-entry from quarantine, cooldowns, and retry/backoff policy.

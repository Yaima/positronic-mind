# Ticket: workspace-store

Source: docs/proposal.md Build plan, Phase 0 row (line 215); Architecture (lines 91-95);
Evaluation module table (line 239); docs/decisions.md entry 2026-10-28
Recorded: 2026-11-03T05:28:31Z by Yaima Valdivia

## Request, verbatim

The user invoked `/grill workspace-store` with no idea text, selecting the feature from the
build plan. The requirement text below is quoted from `docs/proposal.md`, which
`AGENTS.md` names as the design authority. Nothing here is paraphrased.

From the Build plan, Phase 0 "Substrate" row (`docs/proposal.md:215`), Build column:

> OLMo-3-7B base (later 32B) as GGUF Q5 under llama.cpp on an owned 24 to 48 GB rig; global
> workspace as a typed, partitioned store with validated writes, salience competition, and a
> controller that picks at most three modules per tick; LLM core, working memory, and
> execution as the first modules

Same row, Decision experiment column:

> Baseline suite of 50 owner-written tasks (reading, summarizing, scheduling, answering about
> prior days) scored by rubric, run on the workspace build. Every later phase reports its
> delta against this. Token cost per task is recorded from day one.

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

From Architecture (`docs/proposal.md:95`):

> Workspace message fields: `source` (module), `content`, `confidence`, `salience`,
> `timestamp`.

From the Evaluation module table (`docs/proposal.md:239`):

> | Salience competition | The highest-salience message wins each cycle and reaches every module |

From `docs/decisions.md`, entry dated 2026-10-28:

> | 2026-10-28 | Global workspace from Phase 0, with a single-loop comparison arm in Phase 6 | proposal, Architecture |

## Explicit constraints the human stated

- `docs/proposal.md:93`: "a controller that selects at most three modules per tick" — stated as
  a mitigation, not a tunable default.
- `docs/proposal.md:93`: the store is "typed, partitioned ... with validated structured writes
  (the BIGMAS path, action, payload schema)".
- `docs/proposal.md:91`: "Every workspace message is recorded, and that record is the why
  trace."
- `AGENTS.md` Repo facts, design constraints: "every side-effecting action records a decision
  event; instance data stays out of the repo."
- `AGENTS.md` Repo facts: "No DB, queues, or API layer yet (Phase 0)." `pyproject.toml:13`
  declares `dependencies = []`.
- `docs/proposal.md:93`: the workspace must remain comparable against "a single ReAct-style
  loop on the same task suite" in Phase 6, so the design cannot assume the workspace is the
  only possible integration pattern.

## Explicitly out of scope (human stated)

- (none stated yet; to be pinned during the grill)

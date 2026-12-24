# Decision log

One line per decision, newest first. The proposal carries the reasoning; this file carries the record.

| Date | Decision | Where |
| --- | --- | --- |
| 2026-12-20 | Phase 3 values experiment gets a baseline arm: a frontier assistant with memory and custom instructions on the same held-out owner tasks; comparison only, the engine stays on open weights | proposal, Build plan (Phase 3) |
| 2026-12-20 | Positioning: an alignment and accountability project (owner-defined values with provenance, deterministic enforcement, auditable trace), not a general assistant | proposal, Summary; README |
| 2026-12-19 | workspace-store review R1-2 waived: the subagent-log hook change ships in the same commit as the feature | workspace-store/decisions.md, `## Gate: review, round 1 waiver` |
| 2026-12-19 | Known gap, accepted for Phase 0: workspace module identity is caller-asserted (a module can write under another module's name); to be closed by a later authorization feature | workspace-store/decisions.md, `## Gate: handoff, task list` |
| 2026-12-19 | workspace-store: R24 accepts `int` (converted to `float`), rejects `bool`; R47 rejects any action but `"post"`; new R51, recorded `content` kept as a JSON string and decoded fresh on every read; deep content recorded or rejected, never another exception; engine source identifier is `"engine"`; T1–T7 confirmed once the spec is revised | workspace-store/decisions.md, `## Gate: handoff, task list — superseding answer` |
| 2026-12-19 | Workspace `content` is strict JSON (`allow_nan=False`, `str` dict keys); the record stores a round-tripped copy (store R50, tightened) | workspace-store/decisions.md, `## Gate: handoff, invocation 4 round 2` |
| 2026-12-19 | Workspace payload: one three-field schema on every path; `content` is any JSON-serializable value, else rejected; per-path content schemas deferred to a later phase (store R50) | workspace-store/decisions.md, `## Gate: handoff, invocation 4 round 1` |
| 2026-12-19 | Venv's orphan filelock 4.2.4 (30 CVEs, no dependents) upgraded to 4.7.0; pip_audit exits 0 again | docs/pipeline/CODEBASE.md, Known gaps |
| 2026-12-19 | Resume workspace-store at handoff instead of starting the handoff note's workspace-schema feature; the store/controller split stands | docs/features/workspace-store, docs/roadmaps/workspace.md |
| 2026-11-06 | Phase 0 workspace split into workspace-store then workspace-controller (approved at the prd gate; recorded here retroactively 2026-12-19) | docs/roadmaps/workspace.md; workspace-store/decisions.md `## Gate: prd` |
| 2026-10-29 | ETHAND 2024 notes archived under docs/history/ethand-2024/ as project history | this repo |
| 2026-10-29 | Repo uses the SDLC pipeline; Python 3.11+, pytest, ruff, mypy, pip-audit | this repo |
| 2026-10-29 | Open source, Apache 2.0, public from the first commit; instance data stays private | proposal, Decisions table |
| 2026-10-29 | Name: Positronic Mind; package positronic-mind; reference instance named Andrew | proposal, Decisions table |
| 2026-10-28 | Global workspace from Phase 0, with a single-loop comparison arm in Phase 6 | proposal, Architecture |
| 2026-10-28 | Substrate: OLMo 3 base checkpoint; one LoRA for conscience refusal; learning lives in memory | proposal, Constraints |
| 2026-10-28 | Values: natural-language principles backed by structured rules; model check can only tighten a rule verdict | proposal, Value representation |
| 2026-10-28 | Refusal order: conscience first, deterministic veto second; the engine may decline the owner | proposal, Long-term vision |
| 2026-10-28 | Semantic memory: property graph with schema.org types, custom Value/Policy/Episode types, derived-from edges, bi-temporal facts; no reasoner; dedup-only consolidation | proposal, Semantic memory schema |
| 2026-10-28 | Audience: personal portfolio project | proposal, Decisions table |

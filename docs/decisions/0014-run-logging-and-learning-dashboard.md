# 0014: One run log and a learning dashboard in Lens

**Status:** approved 2026-01-01. Built in four steps; each is checked in a browser
(or by tests for the server side) before the next starts.

**Context:** Logging is split into four unconnected places: the server's retrieval log
(no per-signal scores), the agents' usage log (counts only), the dashboard's in-memory
events (lost when a run ends) and benchmark files. Nothing links an agent's search to
the server's record of it. The stdlib live page is a second UI next to Lens, and Lens
has no page for agent runs or benchmarks. The owner is learning AI and LLM engineering,
so the dashboard must explain as well as show.

**Decision:**
1. **One event format.** Each agent run writes `.loupe/runs/<run_id>/events.jsonl`.
   Events carry `run_id`, `span_id`, `parent_id` and a type: `invoke_agent`, `chat`,
   `execute_tool` (OpenTelemetry GenAI naming, so the files could be exported to
   Phoenix or Langfuse later). Counts and timings are always written; prompt and response
   text are written for local runs and can be switched off.
2. **Link to the server.** The agent sends its `run_id` with every server request. The
   server writes it into its retrieval log, and the log gains the per-signal score
   breakdown (BM25, embedding, PageRank, fused rank, rerank, MMR, budget cut) for each
   candidate.
3. **Server API** in `features/runs/` (router, service, repo): run list, one run's events,
   benchmark results from `benchmarks/results/`, live stream (SSE).
4. **Lens pages** in `features/runs/` and `features/benchmarks/`:
   - Run list; run detail with span tree, waterfall timeline and token ledger bar.
   - Step debugger: one model call at a time, the exact messages sent, the reply, the
     tool result, and failure labels (repeat guard, rejected tool call, forced selection).
   - Token anatomy per call: system, task, tool results, history, reasoning tokens.
   - Retrieval inspector: a query through the whole pipeline, rank columns side by side.
   - What-if sliders for `RRF_K`, top-k, token cap and merge rule.
   - Experiment board: each decision as a card (hypothesis, rule written in advance,
     result, verdict) and a tokens-vs-recall scatter.
   - Explain-this notes and glossary tooltips, linked to
     `docs/learning/agents-and-evaluation.md`.
5. The stdlib live page stays until Lens covers it, then is removed.

**Order:** (1) event format and server-side logging; (2) run list, detail, step debugger;
(3) retrieval inspector and sliders; (4) experiment board, live view, glossary.

**Trade-offs:**
- Lens, not Next.js: no server rendering is needed, and Lens already has CI checks and
  an HTTP-only boundary. A second frontend server would add cost and nothing else.
- Prompt text in logs puts repository code under `.loupe/` (local, gitignored); hence the
  off switch.
- A charting library is needed only for the experiment board scatter. Everything else is
  hand-written SVG. Adding one needs approval at step 4.
- Retrieval inspector and sliders need a server endpoint that returns intermediate
  rankings. That widens the server API and needs its own spec at step 3 (tool count is
  kept small: it goes under `/dashboard`, not MCP).

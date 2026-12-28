# Architecture

## Data flow

```mermaid
flowchart LR
    CC[Claude Code] -->|MCP over HTTP /mcp| S
    L[Lens dashboard :5173] -->|REST /dashboard/*, POST /feedback| S
    CLI[loupe CLI] --> S
    CLI --> C
    S[mcp_server :8765] --> C[loupe_core]
    S --> D[(.loupe/ files and sqlite-vec)]
    R[Source files] -->|bootstrap + watcher| S
```

1. On startup `bootstrap.py` parses the repo into symbols, builds the graph and
   indexes, and caches them under `.loupe/`.
2. `indexer_worker.py` watches files and re-indexes changes into `app.state.index`.
3. A tool call goes route -> `*_impl` -> `loupe_core`. `get_symbol` is charged
   against the session token budget.
4. Every tool call is logged to `.loupe/logs/`. Feedback and logs train the ranker.

There is no Next.js and no database server.

## core/loupe_core
| Module | Responsibility |
|---|---|
| `parsing` | tree-sitter symbol extraction, incremental file cache |
| `graph` | call/import/inherit/test edges, PageRank, clustering, impact |
| `retrieval` | BM25, embeddings, rank fusion, rerank, MMR, router, churn, HyDE |
| `storage` | sqlite-vec wrapper |
| `governor` | token estimates, knapsack selection, session eviction |
| `conventions` | mine repo conventions |
| `adapters/fastapi` | route detection, code smells, drift and contract checks |
| `analysis` | dead code, duplicates |
| `context` | CLAUDE.md generator, session notes, scope |
| `ledger` | build progress of the target project |
| `eval` | benchmarks, git history mining, training labels |
| `bandit` | Thompson sampling over retrieval strategies |

Allowed imports between these are listed in `tools/boundaries.py`.

## mcp_server/loupe_mcp_server
| Module | Responsibility |
|---|---|
| `main.py` | app wiring, lifespan, the list of exposed MCP tools |
| `features/` | new feature slices; existing tools move here over time |
| `mcp_tools.py` | all 10 tools: schemas, logic, routes |
| `resources.py` | MCP resources: conventions, architecture, static analysis |
| `dashboard.py` | REST endpoints for Lens |
| `bootstrap.py`, `indexer_worker.py`, `ignore.py` | indexing |
| `config.py`, `compute_profiles.py` | manifest, model selection |
| `session_manager.py`, `session_notes_manager.py` | per-session state |
| `telemetry.py`, `feedback.py` | logs and ratings |
| `experimental_gate.py`, `doctor.py` | gated paid features, health check |

## Other packages
- `cli/loupe_cli/main.py`: all commands and argument parsing.
- `scaffold/loupe_scaffold`: questions (`elicitation`), templates (`bricks`),
  composition (`compose`, `generate`).
- `lens/src`: `components/ui/` and `lib/` are shared; `pages/`, `components/`,
  `hooks/`, `graph/ForceGraph.ts` and `api.ts` await migration to `features/`.

## agents/loupe_agents
Token-budgeted coding agents (decisions 0009, 0010). Built in slices; so far:
- `llm/`: message types, a `ChatClient` interface, a Groq client, a scripted fake
  for tests, and `MeteredClient`, which checks every call against a ledger.
- `ledger/`: `TokenLedger` (hard budget, per-role totals) and a counts-only log.
- `context/`: an HTTP client for a running Loupe server, a builder that fetches
  exact symbols under a token cap, and the whole-file baseline it is compared to.
- `measure/`: replays tasks from git history against throwaway servers and
  writes the comparison to `benchmarks/results/`. Run:
  `python -m loupe_agents.measure --repo . --server-python <python with Loupe> --workdir <dir>`.
Next: iterative retrieval driven by a planner, sandboxed tools, then the loop.

## Agent harness
Agents forget between chats and drift under pressure. The harness answers both:
put the right context in front of them, and let tools, not memory, enforce rules.

| Layer | Loaded or run | Purpose |
|---|---|---|
| `CLAUDE.md` + this file + PROGRESS | every session | rules, map, current state |
| `<package>/CLAUDE.md` | when working there | local rules only |
| `MODULE_MAP.md`, `decisions/` | on demand | find code, recall why |
| `/spec`, `/new-feature`, `/handoff` | when invoked | repeatable workflow |
| Post-edit hook | after each edit | immediate lint, type and structure errors |
| Stop hook | when the agent finishes | repo-wide rules, stale module map |
| pre-commit, CI | commit, push | same rules for humans and other agents |

Context engineering rules:
- Loaded context is small and budgeted (`tools/context_budget.py`).
- Detail is loaded only where it is needed.
- Facts that code can state are generated, not hand-kept.
- A rule that matters is a check. Prose covers only what tools cannot judge,
  which the `convention-reviewer` subagent reviews.

## Known deviations
Tracked in `tools/architecture_baseline.json` and scheduled in
[PROGRESS.md](PROGRESS.md):
- `parsing.ast_utils` imports `graph.builder`.
- `graph.impact` imports `adapters.fastapi.routes`.
- `retrieval.churn` imports `eval.mine_history`.
- `dashboard.py` reads log files inside a route.
- Lens types are copied by hand from backend responses.

# Loupe

Loupe helps Claude Code find the code it needs without reading whole files.

When Claude Code explores a project it usually opens entire files, even if it only needs one function. That burns tokens on code that has nothing to do with the question. Loupe runs next to your project as an MCP server. It indexes your Python code, and Claude can ask it for one function or class, search by description, or check what calls what.

Everything runs on your machine. There are no API keys and no accounts.

## How it works

1. Loupe parses your Python files with tree-sitter and records every function, class and method with its exact position.
2. It builds a graph of which symbols call, import or inherit from each other.
3. When Claude searches, Loupe combines keyword search, embedding search (a small local model), how central a symbol is in the graph, and how recently it changed in git. It returns the best matches, not the best files.
4. Each Claude session has a token budget. Loupe remembers what it already sent, so asking for the same symbol twice costs nothing.

## Does it actually save tokens?

It can, but only if Claude uses it well.

- In the benchmark, where Claude is handed the right symbols, it used about 6x fewer tokens than reading whole files. Results are in `benchmarks/results/`.
- In live sessions it depended on the agent. One run that used Loupe's filters needed roughly 60% fewer tokens than a run using only Read and Grep. An agent that called Loupe without the filters cost as much as the baseline or more, and another ignored Loupe and went back to reading files.

So the tools are cheap when used precisely, and the open problem is getting agents to use them that way. The `agents/` package is an attempt at that: agents that can only read code through Loupe.

A measurement over this repo's own history points the same way. Given only a one-line task description, Loupe built context about 15 times smaller than reading the best-matching files, but it contained the changed functions far less often (24% against 67%). A first agent that does several lookups moved this only from 24% to 27% recall, so the problem is deeper than query wording and is still being investigated.

## Quick start

You need Python 3.11 or newer. The first run downloads two small models (about 200 MB) from Hugging Face. The install itself is large, mostly because of PyTorch. [docs/SETUP.md](docs/SETUP.md) explains the CPU and GPU options.

```bash
# Each package gets its own virtualenv, installed in this order
cd core        && python -m venv .venv && .venv/bin/pip install -e .
cd ../mcp_server && python -m venv .venv && .venv/bin/pip install -e ../core -e .
cd ../cli        && python -m venv .venv && .venv/bin/pip install -e ../core -e ../mcp_server -e .

# Point Loupe at a project
cd /path/to/your/project
/path/to/Loupe/cli/.venv/bin/loupe init     # writes loupe.manifest.yaml and .loupeignore
/path/to/Loupe/cli/.venv/bin/loupe index    # indexes the project
/path/to/Loupe/cli/.venv/bin/loupe serve    # starts the server on port 8765

# Tell Claude Code about it
claude mcp add --transport http loupe http://127.0.0.1:8765/mcp
```

## What Claude gets

Ten tools:

| Tool | What it does |
|---|---|
| `list_symbols` | List symbols by file pattern, kind or name. Has compact modes that cost less. |
| `search_symbols` | Search by description, for when you don't know the name. |
| `get_symbol` | Return the source of one symbol, or several in one call. |
| `expand_dependencies` | Show what a symbol calls, or what calls it. |
| `analyze_impact` | Show what could break if a symbol changes. |
| `find_code_smells` | Run FastAPI-aware checks such as missing response models and N+1 queries. |
| `find_untested_high_impact_symbols` | Find widely used code that has no tests. |
| `session_notes` | A notepad that survives context compaction. |
| `build_ledger` | Track which parts of a project are planned, in progress or done. |
| `submit_feedback` | Let Claude rate a retrieval, used to train the ranker. |

Three resources, which don't count against the tool limit: `conventions://summary`, `architecture://overview` and `static-analysis://summary`.

## Commands

| Command | What it does |
|---|---|
| `loupe init` | Create `loupe.manifest.yaml` and `.loupeignore` |
| `loupe index` | Index the project and print a summary |
| `loupe serve` | Start the server and watch for file changes |
| `loupe status` | Show how fresh the index is |
| `loupe doctor` | Check the setup for common problems |
| `loupe check [--since <ref>]` | Dead code, duplicates, config and migration drift, and API breaking changes |
| `loupe generate-context` | Write a `CLAUDE.md` from the conventions Loupe detects (it overwrites the file) |
| `loupe update-churn` | Recompute the git-history signal |
| `loupe update-suggestions` | Learn which symbols are often requested together |
| `loupe retrain` | Retrain the ranker from collected feedback |
| `loupe build-status` | Summarize the build ledger |
| `loupe enable-experimental <feature>` | Turn on a feature that makes paid LLM calls |

## Other parts

- **Lens** (`lens/`): a small dashboard for the symbol graph, telemetry and feedback. Run `npm run dev` in that folder while the server is up.
- **Scaffold** (`scaffold/`): `loupe-new` asks a few questions and generates a FastAPI project.
- **Agents** (`agents/`): work in progress. Coding agents that read code only through Loupe and run under a hard token budget.

## Limits

- Python only for now.
- Loupe does not guess. If it can't tell what a call refers to, it leaves the link out instead of adding a wrong one.
- One feature, HyDE query rewriting, needs an LLM. It is off by default and Loupe never creates an LLM client itself, so you have to wire one in.

## Project layout

```
core/       loupe_core        parsing, graph, retrieval, token budget, evaluation
mcp_server/ loupe_mcp_server  the FastAPI and MCP server
cli/        loupe_cli         the loupe command
scaffold/   loupe_scaffold    the loupe-new generator
agents/     loupe_agents      token-budgeted agents (in progress)
lens/                         React dashboard
tools/                        architecture checks used by CI and by coding agents
```

To work on Loupe, read [CONTRIBUTING.md](CONTRIBUTING.md). Contributors and AI agents both follow [CLAUDE.md](CLAUDE.md).

## License

MIT. See [LICENSE](LICENSE).

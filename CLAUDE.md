# Loupe

MCP server giving Claude Code exact symbols instead of whole files. Python 3.11+
monorepo plus a React dashboard. No database server: state lives in `.loupe/`.

## Context
Architecture and progress, loaded with this file. Agents that do not expand `@`
lines must read both before starting:

@docs/ARCHITECTURE.md
@docs/PROGRESS.md

Read when relevant: `docs/MODULE_MAP.md` (find existing code before writing new),
`docs/decisions/` (before changing a design choice), and the `CLAUDE.md` inside
`core/`, `mcp_server/`, `agents/` or `lens/`.

## Packages
| Path | Package | May import |
|---|---|---|
| `core/` | `loupe_core`: parsing, graph, retrieval, governor | no FastAPI, no MCP, no other Loupe package |
| `mcp_server/` | `loupe_mcp_server`: FastAPI + MCP | `loupe_core` |
| `cli/` | `loupe_cli`: the `loupe` command | `loupe_core`, `loupe_mcp_server` |
| `scaffold/` | `loupe_scaffold`: `loupe-new` generator | `loupe_core` |
| `agents/` | `loupe_agents`: token-budgeted coding agents | HTTP to the server, `loupe_core` types |
| `lens/` | Vite + React + Tailwind dashboard | HTTP only |

## Where does X go?
| Adding | Put it in |
|---|---|
| Algorithm with no HTTP or MCP concern | `core/loupe_core/<domain>/` |
| MCP tool | `mcp_server/loupe_mcp_server/features/<name>/`: `router.py`, `service.py`, `schemas.py` |
| Read-only bulk report for Claude | MCP Resource (`resources.py`), not a tool |
| Dashboard REST endpoint | `features/dashboard/` (until it exists: `dashboard.py`) |
| CLI command | `cli/loupe_cli/commands/<command>.py` |
| Dashboard page | `lens/src/features/<page>/`: `components/`, `hooks/`, `api.ts`, `types.ts` |
| Shared UI piece | `lens/src/components/ui/` |
| Model client, agent role or token accounting | `agents/loupe_agents/<area>/` |
| FastAPI-specific static analysis | `core/loupe_core/adapters/fastapi/` |

Start a new feature with `/new-feature`; do not create its folders by hand.
Allowed locations are enforced by `tools/layout.py`. Legacy files outside them
stay until migrated. Do not add to a file over the limit: create the new module
and move the related code with it. If nothing here fits, ask. Do not widen
`layout.py` or `boundaries.py` without approval.

## Rules
- Files at most 300 lines, functions at most 40. One responsibility per file.
- No `utils`, `helpers`, `misc` or `common` modules.
- `router.py` handles HTTP only. Logic goes in `service.py`, persistence in `repo.py`.
- Features never import each other; shared code moves to `shared/` or `core`.
- Core layering is defined in `tools/boundaries.py`.
- Each MCP tool is a pure `*_impl` function plus a thin route.
- Adding an MCP tool needs approval: the tool count is deliberately small.
- Never guess: ambiguous input is surfaced, not silently resolved.
- Never edit `tools/architecture_baseline.json` to make a check pass.

## Naming
Python: `snake_case` modules and functions, `PascalCase` classes. React:
`PascalCase.tsx` components, `useThing.ts` hooks. Tests: `test_<module>.py`.
Comment only where intent is not obvious. No dead code.

## Commands (from the repo root)
```bash
python3 tools/check_architecture.py                 # size, placement, boundaries
python3 tools/module_map.py                         # after adding or renaming modules
tools/.venv/bin/ruff check .                        # lint (23 known errors)
tools/.venv/bin/mypy                                # strict, adopted directories
tools/.venv/bin/python -m pytest tools/tests        # harness tests
(cd core && .venv/bin/python -m pytest)             # same for mcp_server, cli, scaffold
(cd lens && npm run check)                          # lint, format, boundaries, build
(cd lens && npm run dev)                            # dashboard on :5173
cli/.venv/bin/loupe serve                           # server on :8765
```
Tool setup: `uv venv tools/.venv && uv pip install --python tools/.venv/bin/python
-r tools/requirements.txt`. Package venvs: [docs/SETUP.md](docs/SETUP.md).
Embedding tests need downloaded models or network access.

## Working rules
- Non-trivial change: run `/spec` and wait for approval.
- One small vertical slice at a time.
- Before finishing: run the checks and tests above, then update PROGRESS.
- Before ending a chat: `/handoff`.
- Commit only when asked. No `Co-Authored-By` trailer in this repo.
- Do not run `loupe generate-context` here: it overwrites this file.

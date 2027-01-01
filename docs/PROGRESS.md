# Progress

## Done
- Feature roadmap (phases 0-14, extensions, scaffold, Lens) is complete.
- Agent harness: layered context files, generated module map, decision notes,
  placement/size/boundary checks with baseline, post-edit and stop hooks,
  `/spec`, `/new-feature`, `/handoff`, reviewer subagent.
- Tooling: ruff (bug rules), mypy strict on adopted directories, Prettier,
  dependency-cruiser, pre-commit config, CI jobs.
- Lens shared code moved to `components/ui/` and `lib/`.
- Harness merged to main (PR #1); all CI jobs passed. Default models cached;
  full test run green: core 365, mcp_server 189, cli 36, scaffold 54.

## In progress
- Agents (decisions 0009, 0010). Slices 1 and 2 built. The slice 2 gate FAILED:
  Loupe context was 7% of the baseline's tokens but had the changed symbols 24%
  of the time vs 67%. Slice 3 (lookup agent, `roles/`, `tools/`) is built and
  measured: recall 27%, 17% of baseline tokens; gate FAILED again. Miss analysis
  is decision 0011 (task text does not name the code). `top_k` 25 with cap 6000 reached 34%
  symbol and 89% file recall at 13% of tokens (still FAIL). File expansion (`context/expand.py`)
  reached 53% symbol recall at 31% of tokens, 79% of baseline recall (need 80%),
  exploratory only. Held-out run (decision 0012, pre-registered): `loupe_files` PASSED
  (64% of baseline tokens, 101% of baseline recall; 27% vs 26% symbol recall; 10 scorable
  tasks, narrow margin). Decision 0013 (query rewriting, 12 hand-written tasks): FAILED its pre-registered rule
  (9 vs 8 targets for `loupe_files`, needed +3); Loupe finds 5-9 of 13 at 2-10k tokens, word-count baselines 0.
  Decisions 0018 (interleave merge) and 0019 (repo map) both FAILED their rules: no gain over plain
  rewriting, which itself paid in 2 of 3 task sets (28 of 37 targets vs 25 file expansion, 20 single
  search). Next: outcome tests, not more retrieval tuning; decide on a second metric (owner) and whether `loupe_files`
  becomes a default (new decision, fresh tasks) before the reviewer agent and sandboxed tools.
- HyDE is inert: nothing sets `app.state.hyde_llm_client` (see mcp_tools.py).

## Next (in order)
1. Fix the three core layering violations and the duplicated helpers
   (`node_text`, `find_all`, `_has_linked_test`).
2. Reduce install size (below).
3. Set up `mcp_server` and `cli` venvs; record a green test baseline.
4. Format commit (`ruff format`), fix the 23 lint errors, widen ruff rules,
   add ruff to CI.
5. Split `mcp_tools.py` into `features/`, one tool group at a time.
6. Split the CLI and other large files; move Lens pages into `features/`;
   format and split `ForceGraph.ts`.
7. Widen mypy `files` in `mypy.ini` directory by directory.
8. Review `npm audit` in `lens/` (high severity in vite and react-router).

## Install size
`core/.venv` is 5.1 GB; about 4.6 GB is PyTorch, NVIDIA libraries and Triton.
Each package has its own venv, so this repeats.
- Option A (recommended): CPU-only PyTorch wheel for development.
- Option B: one shared uv workspace venv instead of one per package.
- Option C: replace sentence-transformers with an ONNX runtime. Largest saving,
  but it changes retrieval code and needs the eval harness re-run.
- `docs/SETUP.md` says plain `pip install` gives a CPU-only wheel. The local
  venv suggests this is wrong on Linux; verify and correct.

## Verification state
- core 365, mcp_server 189, cli 36, scaffold 54 passed; agents 12; harness 18.
- mcp_server and cli ran from core's venv plus the server packages, not from
  the per-package venvs in docs/SETUP.md (those venvs do not exist locally).
- A live server indexed this repo (1294 symbols) and answered search queries.
- Groq client: mock-transport tests plus a live smoke test (text and tool call)
  on gpt-oss-20b, gpt-oss-120b and qwen3.8-27b. Key lives in ~/.config/loupe/agents.env.
- agents: 37 tests. Measurement results are in benchmarks/results/*agent-context*.

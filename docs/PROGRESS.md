# Progress

## Done
- Feature roadmap (phases 0-14, extensions, scaffold, Lens) is complete.
- Agent harness: layered context files, generated module map, decision notes,
  placement/size/boundary checks with baseline, post-edit and stop hooks,
  `/spec`, `/new-feature`, `/handoff`, reviewer subagent.
- Tooling: ruff (bug rules), mypy strict on adopted directories, Prettier,
  dependency-cruiser, pre-commit config, CI jobs.
- Lens shared code moved to `components/ui/` and `lib/`.

## In progress
- Nothing.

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
- Harness checks, mypy, harness tests (17) and `npm run check`: pass.
- scaffold: 54 passed. core: 313 passed, 52 errored offline.
- mcp_server: 61 passed, 12 failed, 116 errored offline (embedding models not
  cached); identical failing tests before the harness changes.
- cli: not run. CI changes: not yet run on GitHub.

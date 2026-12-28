# core (loupe_core)

- Pure computation. Never import FastAPI, MCP or another Loupe package.
- Which subpackage may import which: `../tools/boundaries.py`. If you need a
  forbidden import, the code is probably in the wrong subpackage.
- New modules go inside an existing subpackage. A new subpackage needs approval
  and an entry in `boundaries.py`.
- Retrieval or resolution changes: "never guess" (decision 0003), and check the
  effect with the eval harness, not only unit tests.
- Tests: `tests/test_<module>.py`. Run `.venv/bin/python -m pytest` from here.

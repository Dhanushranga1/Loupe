# agents (loupe_agents)

- Agents read code only through Loupe (symbols, not whole files). Do not give
  an agent a raw file-read or grep tool: given the choice, agents skip Loupe.
- Every model call goes through `MeteredClient`, so the token ledger sees it.
- Talk to the Loupe server over HTTP. Do not import `loupe_mcp_server` or `loupe_cli`.
- No default model name: it comes from `GROQ_MODEL`. Keys come from the
  environment only, and are never logged or put in an error message.
- Tests use `FakeClient` or `httpx.MockTransport`. They never need a key.
- Run: `cd agents && ../tools/.venv/bin/python -m pytest`.
- Measure context strategies: `python -m loupe_agents.measure` (see ARCHITECTURE).
  The pass/fail rule is fixed in `measure/metrics.py`; never change it to fit results.

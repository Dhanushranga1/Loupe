# 0009: Agents read code only through Loupe, under a hard token budget

**Context:** We want coding agents that spend few tokens. Earlier live runs
showed that an agent with plain Read and Grep available tends to ignore Loupe
and read whole files, and that imprecise Loupe calls cost as much as reading.
**Decision:** `loupe_agents` is a separate package. Agents get symbol lookup
tools only, no whole-file read. Every model call goes through a ledger that
enforces a per-run token budget. The package talks to a running Loupe server
over HTTP and imports no server or CLI code. Groq is the first model backend,
behind a small interface, and the model name is configuration, not code.
**Why:** The cheap path has to be the only path. Budgets turn token use into
something measured and enforced. Decision 0005 (no paid calls by default) still
holds for Loupe itself: these agents are an opt-in tool the operator runs.

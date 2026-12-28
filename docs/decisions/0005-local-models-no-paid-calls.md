# 0005: Local models, no paid API calls

**Context:** Retrieval needs embeddings and reranking; HyDE needs an LLM.
**Decision:** Use local models chosen by compute profile. Paid features sit
behind a two-level experimental gate, and no LLM client is constructed.
**Why:** No keys or accounts, and no spend without an operator opting in.

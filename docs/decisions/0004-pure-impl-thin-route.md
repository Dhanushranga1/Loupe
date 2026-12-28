# 0004: Pure `*_impl` functions with thin routes

**Context:** Tool behaviour must be testable without a running server.
**Decision:** Logic lives in `*_impl` functions; routes only read request state.
**Why:** Contracts are tested directly against a constructed index.

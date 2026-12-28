# 0006: Pinned tree-sitter, fastapi-mcp and mcp

**Context:** tree-sitter 0.26 segfaulted on large files; a newer `mcp` broke
`fastapi-mcp` at import time.
**Decision:** Keep `tree-sitter<0.26`, `fastapi-mcp==0.4.0`, `mcp==1.28.1`.
**Why:** These are the tested combinations. Upgrade only together with a test run.

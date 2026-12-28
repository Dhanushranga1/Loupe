# 0001: Framework-free core, separate server and CLI packages

**Context:** The CLI and server originally lived together in `server/`.
**Decision:** `loupe_core` holds all computation; `loupe_mcp_server` and
`loupe_cli` are separate packages that depend on it.
**Why:** Both the CLI and server need the same logic, and the CLI surface should
stay free of FastAPI and MCP code.

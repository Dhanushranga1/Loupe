# 0002: MCP over HTTP, few tools, reports as Resources

**Context:** Claude picks tools less accurately as the tool count grows.
**Decision:** Serve MCP over HTTP from a FastAPI process. Expose only an explicit
allow-list of tools; publish bulk read-only reports as Resources; keep human
actions (dashboard feedback) as plain REST.
**Why:** The process is inspectable, and only deliberate additions cost Claude
tool-selection accuracy.

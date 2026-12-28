# mcp_server (loupe_mcp_server)

- New behaviour goes in `loupe_mcp_server/features/<name>/`; scaffold it with
  `/new-feature <name> --server`. Mount it via `ROUTERS` in `features/__init__.py`.
- `router.py` parses requests. `service.py` holds `*_impl` functions testable
  without HTTP. `repo.py` is the only place that reads or writes files.
- Do not add to `mcp_tools.py`; it is being split.
- A new MCP tool costs Claude accuracy (decision 0002): ask first, then list it
  in `include_operations` in `main.py`.
- Tool names and response shapes are a public contract. Changing one needs
  approval and a `MCP_TOOL_SCHEMA_VERSION` bump.
- Pinned dependencies: decision 0006.

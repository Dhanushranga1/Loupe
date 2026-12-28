"""Where source files are allowed to live. CLAUDE.md has the human-readable table."""

from __future__ import annotations

import re

from boundaries import CORE_ALLOWED

_CORE = "|".join(sorted(CORE_ALLOWED))
_SERVER = "mcp_server/loupe_mcp_server"
_LENS = "lens/src"

ALLOWED_LOCATIONS = [
    re.compile(pattern)
    for pattern in (
        rf"core/loupe_core/(__init__\.py|({_CORE})/.+\.py)",
        r"(core|mcp_server|cli|scaffold|agents)/tests/.+\.py",
        r"agents/loupe_agents/(__init__\.py|[a-z_]+/[a-z_]+\.py)",
        r"core/scripts/[^/]+\.py",
        rf"{_SERVER}/(__init__|main)\.py",
        rf"{_SERVER}/(shared|indexing)/.+\.py",
        rf"{_SERVER}/features/__init__\.py",
        rf"{_SERVER}/features/[a-z0-9_]+/(__init__|router|schemas|repo|service(_[a-z0-9_]+)?)\.py",
        rf"{_SERVER}/features/[a-z0-9_]+/tests/.+\.py",
        r"cli/loupe_cli/(__init__|main|manifest)\.py",
        r"cli/loupe_cli/commands/.+\.py",
        r"scaffold/loupe_scaffold/(__init__\.py|bricks/.+\.py)",
        rf"{_LENS}/(main|App)\.tsx",
        rf"{_LENS}/features/[a-z0-9-]+/(api|types)\.ts",
        rf"{_LENS}/features/[a-z0-9-]+/components/[A-Z]\w*\.tsx?",
        rf"{_LENS}/features/[a-z0-9-]+/hooks/use[A-Z]\w*\.tsx?",
        rf"{_LENS}/components/ui/[A-Z]\w*\.tsx",
        rf"{_LENS}/lib/\w+\.ts",
        r"lens/vite\.config\.ts",
        r"tools/(tests/)?[^/]+\.py",
    )
]


def is_allowed_location(path: str) -> bool:
    return any(pattern.fullmatch(path) for pattern in ALLOWED_LOCATIONS)

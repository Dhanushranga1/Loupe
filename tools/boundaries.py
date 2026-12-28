"""Which modules may import which. docs/ARCHITECTURE.md explains the layering."""

from __future__ import annotations

import ast

# For each loupe_core subpackage: the sibling subpackages it may import.
CORE_ALLOWED = {
    "parsing": set(),
    "storage": set(),
    "bandit": set(),
    "graph": {"parsing"},
    "governor": {"parsing"},
    "retrieval": {"parsing", "graph", "storage"},
    "conventions": {"parsing", "graph"},
    "ledger": {"parsing", "graph"},
    "adapters": {"parsing", "graph", "conventions"},
    "analysis": {"parsing", "graph", "retrieval", "adapters"},
    "context": {"parsing", "graph", "retrieval", "governor", "conventions"},
    "eval": {"parsing", "graph", "retrieval", "governor"},
}

# Top-level packages each distribution must never import.
PACKAGE_FORBIDDEN = {
    "loupe_core": {"loupe_mcp_server", "loupe_cli", "loupe_scaffold", "loupe_agents", "fastapi", "mcp"},
    "loupe_mcp_server": {"loupe_cli", "loupe_scaffold", "loupe_agents"},
    "loupe_cli": {"loupe_scaffold", "loupe_agents"},
    "loupe_scaffold": {"loupe_mcp_server", "loupe_cli", "loupe_agents"},
    # Agents talk to a running Loupe server over HTTP, so no server or CLI code.
    "loupe_agents": {"loupe_mcp_server", "loupe_cli", "loupe_scaffold", "fastapi", "mcp"},
}


def module_parts(path: str) -> list[str]:
    """`core/loupe_core/graph/builder.py` -> `[loupe_core, graph, builder]`."""
    parts = path.removesuffix(".py").split("/")
    for index, part in enumerate(parts):
        if part in PACKAGE_FORBIDDEN:
            return parts[index:]
    return []


def imported_modules(path: str, tree: ast.AST) -> set[str]:
    """Absolute dotted names of everything `path` imports, relative imports resolved."""
    package = module_parts(path)[:-1]
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else []
            module = ".".join(base + ([node.module] if node.module else []))
            # `from . import x` names the imported modules themselves.
            names.update([module] if node.module else (f"{module}.{a.name}" for a in node.names))
    return names


def is_forbidden(source: list[str], target: list[str]) -> bool:
    if target[0] in PACKAGE_FORBIDDEN.get(source[0], set()):
        return True
    if len(source) < 3 or len(target) < 2 or source[0] != target[0]:
        return False
    if source[0] == "loupe_core":
        own, other = source[1], target[1]
        return own != other and other not in CORE_ALLOWED.get(own, set())
    if source[1] == "features" and target[1] == "features" and len(target) > 2:
        return source[2] != target[2]
    return False


def forbidden_imports(path: str, tree: ast.AST) -> list[str]:
    source = module_parts(path)
    if not source or "tests" in path.split("/"):
        return []
    return sorted(name for name in imported_modules(path, tree) if is_forbidden(source, name.split(".")))

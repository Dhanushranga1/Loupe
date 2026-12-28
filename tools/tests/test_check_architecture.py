import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from boundaries import forbidden_imports  # noqa: E402
from check_architecture import long_functions, new_or_grown  # noqa: E402


def forbidden(path: str, source: str) -> list[str]:
    return forbidden_imports(path, ast.parse(source))


def test_core_must_not_import_the_server_or_fastapi() -> None:
    source = "import fastapi\nfrom loupe_mcp_server.config import load_config"
    assert forbidden("core/loupe_core/graph/x.py", source) == ["fastapi", "loupe_mcp_server.config"]


def test_core_layering_is_one_directional() -> None:
    assert forbidden("core/loupe_core/parsing/x.py", "from loupe_core.graph.builder import ParsedFile")
    assert not forbidden("core/loupe_core/graph/x.py", "from loupe_core.parsing.schema import Symbol")


def test_agents_may_not_import_the_server_and_nothing_imports_agents() -> None:
    assert forbidden("agents/loupe_agents/llm/x.py", "from loupe_mcp_server.config import load_config")
    assert forbidden("core/loupe_core/graph/x.py", "import loupe_agents")
    assert not forbidden("agents/loupe_agents/llm/x.py", "from loupe_core.parsing.schema import Symbol")


def test_server_features_cannot_import_each_other_even_relatively() -> None:
    path = "mcp_server/loupe_mcp_server/features/search/service.py"
    assert forbidden(path, "from ..ledger import service")
    assert forbidden(path, "from loupe_mcp_server.features.ledger.service import x")
    assert not forbidden(path, "from .schemas import Result\nfrom ...shared.config import load_config")


def test_only_functions_over_the_limit_are_reported_with_qualified_names() -> None:
    body = "\n".join("        pass" for _ in range(41))
    tree = ast.parse(f"class A:\n    def big(self):\n{body}\n    def small(self):\n        pass\n")
    assert long_functions(tree) == {"A.big": 42}


def test_baselined_violations_pass_until_they_grow() -> None:
    baseline = {"file-too-long a.py": 400}
    assert new_or_grown({"file-too-long a.py": 390}, baseline) == {}
    assert new_or_grown({"file-too-long a.py": 401}, baseline) == {"file-too-long a.py": 401}
    assert new_or_grown({"file-too-long b.py": 301}, baseline) == {"file-too-long b.py": 301}

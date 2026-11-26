import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from context_budget import oversized_context  # noqa: E402
from layout import is_allowed_location  # noqa: E402
from new_feature import create_feature  # noqa: E402


@pytest.mark.parametrize(
    "path",
    [
        "mcp_server/loupe_mcp_server/features/search/router.py",
        "mcp_server/loupe_mcp_server/features/search/service_scoring.py",
        "core/loupe_core/graph/new_algorithm.py",
        "lens/src/features/symbol-graph/components/GraphCanvas.tsx",
    ],
)
def test_files_inside_the_agreed_structure_are_allowed(path: str) -> None:
    assert is_allowed_location(path)


@pytest.mark.parametrize(
    "path",
    [
        "script.py",
        "core/loupe_core/new_module.py",
        "mcp_server/loupe_mcp_server/search_stuff.py",
        "mcp_server/loupe_mcp_server/features/search/models.py",
        "lens/src/Widget.tsx",
    ],
)
def test_files_outside_the_agreed_structure_are_rejected(path: str) -> None:
    assert not is_allowed_location(path)


def test_scaffolded_files_all_land_in_allowed_locations(tmp_path: Path) -> None:
    created = create_feature("probe-item", ["server", "lens"], root=tmp_path)
    assert created
    assert all(is_allowed_location(str(path.relative_to(tmp_path))) for path in created)


def test_scaffolder_refuses_bad_names_and_never_overwrites(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="lowercase"):
        create_feature("../escape", ["server"], root=tmp_path)
    create_feature("search", ["server"], root=tmp_path)
    with pytest.raises(ValueError, match="Already exists"):
        create_feature("search", ["server"], root=tmp_path)


def test_context_files_over_budget_are_reported(tmp_path: Path) -> None:
    (tmp_path / "CLAUDE.md").write_text("line\n" * 101)
    assert oversized_context(tmp_path) == {"context-over-budget CLAUDE.md (limit 100)": 101}

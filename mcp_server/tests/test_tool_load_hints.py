"""The two lookup tools tell Claude Code to load them up front; the others stay deferred (decision 0017)."""

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from loupe_mcp_server.main import ALWAYS_LOAD_TOOLS, create_app

FIXTURES = Path(__file__).parent.parent.parent / "core" / "tests" / "fixtures" / "phase1"
HEADERS = {"Accept": "application/json, text/event-stream"}


@pytest.fixture(scope="module")
def tools(tmp_path_factory):
    repo = tmp_path_factory.mktemp("hints_repo")
    shutil.copy(FIXTURES / "utils.py", repo / "utils.py")
    with TestClient(create_app(repo_root=repo)) as client:
        init = {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}
        response = client.post("/mcp", headers=HEADERS, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": init})
        headers = {**HEADERS, "Mcp-Session-Id": response.headers["mcp-session-id"]}
        client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "method": "notifications/initialized"})
        listing = client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        yield {tool["name"]: tool for tool in listing.json()["result"]["tools"]}


def test_lookup_tools_ask_to_be_loaded_up_front(tools) -> None:
    for name in ALWAYS_LOAD_TOOLS:
        assert tools[name]["_meta"] == {"anthropic/alwaysLoad": True}


def test_other_tools_stay_deferred(tools) -> None:
    others = [tool for name, tool in tools.items() if name not in ALWAYS_LOAD_TOOLS]
    assert others and all("_meta" not in tool or not tool["_meta"] for tool in others)

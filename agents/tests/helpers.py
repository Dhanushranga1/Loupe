"""Shared test doubles: a fake Loupe server that answers over httpx's mock transport."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import httpx

from loupe_agents.context.server import LoupeServer
from loupe_agents.llm.messages import ChatResponse, Message, ToolCall, Usage

Rows = Sequence[Mapping[str, object]]


def hit(symbol_id: str, file_path: str = "core/a.py", name: str = "f") -> dict[str, object]:
    return {
        "symbol_id": symbol_id,
        "qualified_name": name,
        "file_path": file_path,
        "line_start": 1,
        "line_end": 5,
        "signature": f"def {name}()",
    }


def compact(symbol_id: str, name: str = "f") -> dict[str, object]:
    return {"id": symbol_id, "name": name, "kind": "function", "sig": f"def {name}()", "lines": [1, 5]}


def fake_server(
    hits: Rows | Mapping[str, Rows],
    fetched: Mapping[str, Mapping[str, object]],
    files: Mapping[str, Rows] | None = None,
) -> LoupeServer:
    """`hits` is one list for every query, or a dict from query text to its own list."""

    def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        if request.url.path == "/search_symbols":
            found = hits.get(params["query"], []) if isinstance(hits, Mapping) else hits
            return httpx.Response(200, json=list(found))
        if request.url.path == "/get_symbol":
            return httpx.Response(200, json=fetched[params["symbol_id"]])
        if request.url.path == "/list_symbols":
            path = params["path_or_glob"]
            groups = [{"file_path": path, "symbols": list(files[path])}] if files and path in files else []
            return httpx.Response(200, json=groups)
        return httpx.Response(404)

    return LoupeServer("http://loupe.test", http=httpx.Client(transport=httpx.MockTransport(handler)))


def count_words(text: str) -> int:
    return len(text.split())


def tool_response(*calls: tuple[str, dict[str, Any]], prompt: int = 100, completion: int = 20) -> ChatResponse:
    tool_calls = tuple(ToolCall(f"call{index}", name, arguments) for index, (name, arguments) in enumerate(calls))
    return ChatResponse(Message("assistant", tool_calls=tool_calls), Usage(prompt, completion), "fake")

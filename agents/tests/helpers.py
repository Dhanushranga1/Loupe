"""Shared test doubles: a fake Loupe server that answers over httpx's mock transport."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import httpx

from loupe_agents.context.server import LoupeServer


def hit(symbol_id: str, file_path: str = "core/a.py", name: str = "f") -> dict[str, object]:
    return {
        "symbol_id": symbol_id,
        "qualified_name": name,
        "file_path": file_path,
        "line_start": 1,
        "line_end": 5,
        "signature": f"def {name}()",
    }


def fake_server(hits: Sequence[Mapping[str, object]], fetched: Mapping[str, Mapping[str, object]]) -> LoupeServer:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/search_symbols":
            return httpx.Response(200, json=hits)
        if request.url.path == "/get_symbol":
            return httpx.Response(200, json=fetched[request.url.params["symbol_id"]])
        return httpx.Response(404)

    return LoupeServer("http://loupe.test", http=httpx.Client(transport=httpx.MockTransport(handler)))


def count_words(text: str) -> int:
    return len(text.split())

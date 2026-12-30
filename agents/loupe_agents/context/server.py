"""A small HTTP client for a running Loupe server: the only way agents read code."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

import httpx

SESSION_HEADER = "mcp-session-id"


class LoupeServerError(Exception):
    """The Loupe server was unreachable or answered with an error."""


@dataclass(frozen=True)
class SymbolHit:
    id: str
    qualified_name: str
    file_path: str
    line_start: int
    line_end: int
    signature: str


@dataclass(frozen=True)
class Fetched:
    """`source` is full code, `outline` is signatures only, `denied` is a budget refusal."""

    kind: Literal["source", "outline", "denied"]
    text: str


def _parse_fetched(body: dict[str, Any]) -> Fetched:
    if body.get("status") == "denied":
        return Fetched("denied", str(body.get("suggestion", "")))
    if "source" in body:
        return Fetched("source", str(body["source"]))
    children = [child["signature"] for child in body.get("children", [])]
    return Fetched("outline", "\n".join([str(body.get("signature", "")), *children]))


class LoupeServer:
    def __init__(self, base_url: str, *, http: httpx.Client | None = None, session_id: str = "loupe-agents") -> None:
        self._base_url = base_url.rstrip("/")
        self._http = http or httpx.Client(timeout=60.0)
        self._headers = {SESSION_HEADER: session_id}

    def search(self, query: str, top_k: int = 10) -> list[SymbolHit]:
        rows = self._get("/search_symbols", {"query": query, "top_k": top_k})
        return [
            SymbolHit(
                row["symbol_id"],
                row["qualified_name"],
                row["file_path"],
                row["line_start"],
                row["line_end"],
                row["signature"],
            )
            for row in rows
        ]

    def fetch(self, symbol_id: str) -> Fetched:
        return _parse_fetched(self._get("/get_symbol", {"symbol_id": symbol_id}))

    def outline(self, file_path: str) -> list[SymbolHit]:
        """Every symbol in one file, signatures only (the server's cheap `compact` mode)."""
        groups = self._get("/list_symbols", {"path_or_glob": file_path, "detail": "compact"})
        return [
            SymbolHit(sym["id"], sym["name"], group["file_path"], sym["lines"][0], sym["lines"][1], sym["sig"])
            for group in groups
            for sym in group["symbols"]
        ]

    def symbol_ids_in(self, file_path: str) -> list[str]:
        return [hit.id for hit in self.outline(file_path)]

    def wait_until_ready(
        self,
        timeout_seconds: float,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        still_running: Callable[[], bool] = lambda: True,
    ) -> None:
        deadline = clock() + timeout_seconds
        while clock() < deadline:
            if not still_running():
                raise LoupeServerError("The Loupe server process exited before it was ready")
            try:
                if self._http.get(f"{self._base_url}/loupe/version").status_code == 200:
                    return
            except httpx.TransportError:
                pass
            sleep(1.0)
        raise LoupeServerError(f"Loupe server at {self._base_url} was not ready after {timeout_seconds:.0f}s")

    def _get(self, path: str, params: dict[str, Any]) -> Any:
        try:
            response = self._http.get(f"{self._base_url}{path}", params=params, headers=self._headers)
        except httpx.TransportError as error:
            raise LoupeServerError(f"Could not reach the Loupe server: {error}") from error
        if response.status_code != 200:
            raise LoupeServerError(f"{path} returned {response.status_code}: {response.text[:200]}")
        return response.json()

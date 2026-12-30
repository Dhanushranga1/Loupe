"""The three tools of the lookup agent. Results are short on purpose: every line costs tokens."""

from __future__ import annotations

from collections.abc import Callable

from loupe_agents.context.server import LoupeServer, SymbolHit
from loupe_agents.llm.messages import ToolCall, ToolSpec

MAX_RESULT_LINES = 8  # search results
MAX_DIGEST_LINES = 40  # candidates shown to the final selection step
MAX_FILE_LINES = 30  # list_file results: a file listing cannot be narrowed, so it gets more room
MAX_LINE_CHARS = 160

SEARCH = ToolSpec(
    "search",
    "Find symbols by identifier or short description. Returns '<id> <file>:<line> <signature>' lines.",
    {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
)
LIST_FILE = ToolSpec(
    "list_file",
    "List the symbols in one file, with ids and signatures.",
    {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
)
FINISH = ToolSpec(
    "finish",
    "Choose the symbols to read, most important first. Call once, at the end.",
    {
        "type": "object",
        "properties": {"symbol_ids": {"type": "array", "items": {"type": "string"}}},
        "required": ["symbol_ids"],
    },
)
READ_SYMBOL = ToolSpec(
    "read_symbol",
    "Read the source of one symbol by id, to check it is the right one. Use sparingly: it is long.",
    {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]},
)
LOOKUP_TOOLS = (SEARCH, LIST_FILE, READ_SYMBOL, FINISH)
MAX_SOURCE_CHARS = 1600  # about 400 tokens


def _line(hit: SymbolHit) -> str:
    signature = " ".join(hit.signature.split())  # a multi-line signature must stay one line
    return f"{hit.id} {hit.file_path}:{hit.line_start} {signature}"[:MAX_LINE_CHARS]


def format_hits(hits: list[SymbolHit], limit: int = MAX_RESULT_LINES, hint: str = "narrow the query") -> str:
    if not hits:
        return "No matches."
    lines = [_line(hit) for hit in hits]
    extra = len(lines) - limit
    shown = lines[:limit] + ([f"... and {extra} more; {hint}"] if extra > 0 else [])
    return "\n".join(shown)


class LookupTools:
    """Runs search and list_file against the server and remembers every symbol it has shown."""

    def __init__(self, server: LoupeServer) -> None:
        self._server = server
        self.seen: dict[str, SymbolHit] = {}
        self.read: set[str] = set()  # ids whose source the agent actually looked at
        self._done: set[str] = set()

    def run(self, call: ToolCall) -> str:
        key = f"{call.name}:{sorted(call.arguments.items(), key=str)}"
        if key in self._done:
            return "You already made this exact call. Call finish with the ids you have, or try a different query."
        self._done.add(key)
        if call.name == "search":
            return self._shown(self._argument(call, "query"), lambda text: self._server.search(text, MAX_RESULT_LINES))
        if call.name == "list_file":
            return self._shown(
                self._argument(call, "path"), self._server.outline, MAX_FILE_LINES, "search for the name"
            )
        if call.name == "read_symbol":
            return self._read(self._argument(call, "id"))
        return f"Unknown tool {call.name!r}. Use search, list_file, read_symbol or finish."

    def digest(self, limit: int = MAX_DIGEST_LINES) -> str:
        """Every symbol shown so far, one line each, with the ones whose source was read marked."""
        lines = [_line(hit) + (" [read]" if hit.id in self.read else "") for hit in list(self.seen.values())[:limit]]
        return "\n".join(lines) or "No symbols were found."

    def _read(self, symbol_id: str | None) -> str:
        if symbol_id is None:
            return "Missing or invalid argument. Pass a non-empty string."
        if symbol_id not in self.seen:
            return "Unknown id. Only read ids that search or list_file returned."
        fetched = self._server.fetch(symbol_id)
        if fetched.kind == "denied":
            return "Reading is refused: the session token budget is spent. Call finish."
        self.read.add(symbol_id)
        text = fetched.text
        return text if len(text) <= MAX_SOURCE_CHARS else text[:MAX_SOURCE_CHARS] + "\n... (truncated)"

    @staticmethod
    def _argument(call: ToolCall, name: str) -> str | None:
        value = call.arguments.get(name)
        return value if isinstance(value, str) and value.strip() else None

    def _shown(
        self,
        argument: str | None,
        fetch: Callable[[str], list[SymbolHit]],
        limit: int = MAX_RESULT_LINES,
        hint: str = "narrow the query",
    ) -> str:
        if argument is None:
            return "Missing or invalid argument. Pass a non-empty string."
        hits = fetch(argument)
        for hit in hits[:limit]:
            self.seen.setdefault(hit.id, hit)
        return format_hits(hits, limit, hint)

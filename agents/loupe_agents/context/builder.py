"""Builds an agent's context from Loupe: search, then fetch exact symbols under a token cap."""

from __future__ import annotations

from collections.abc import Sequence

from .server import Fetched, LoupeServer, SymbolHit
from .types import ContextBundle, TokenCounter

DEFAULT_TOP_K = 10


def _section(hit: SymbolHit, fetched: Fetched) -> str:
    return f"## {hit.file_path}:{hit.line_start}-{hit.line_end} {hit.qualified_name}\n{fetched.text}\n"


def _outline_line(hit: SymbolHit) -> str:
    return f"- {hit.file_path}:{hit.line_start} {hit.signature}"


def _render(sections: list[str], outlined: list[SymbolHit]) -> str:
    parts = list(sections)
    if outlined:
        parts += ["Other matches:", *(_outline_line(hit) for hit in outlined)]
    return "\n".join(parts)


def build_context(
    task: str, server: LoupeServer, token_cap: int, count_tokens: TokenCounter, top_k: int = DEFAULT_TOP_K
) -> ContextBundle:
    """One search for the whole task, then `build_from_hits`."""
    return build_from_hits(server.search(task, top_k), server, token_cap, count_tokens)


def build_from_hits(
    hits: Sequence[SymbolHit], server: LoupeServer, token_cap: int, count_tokens: TokenCounter
) -> ContextBundle:
    """Full source for the best hits that fit under `token_cap`, then one signature
    line for every other hit, so the agent can still see what exists and ask for more.
    """
    included: list[tuple[SymbolHit, Fetched]] = []
    leftovers: list[SymbolHit] = []
    budget_spent = False
    for hit in hits:
        fetched = None if budget_spent else server.fetch(hit.id)
        budget_spent = budget_spent or (fetched is not None and fetched.kind == "denied")
        sections = [_section(h, f) for h, f in included]
        fits = (
            fetched is not None
            and fetched.kind != "denied"
            and count_tokens(_render([*sections, _section(hit, fetched)], [])) <= token_cap
        )
        if fits and fetched is not None:
            included.append((hit, fetched))
        else:
            leftovers.append(hit)
    return _assemble(included, leftovers, token_cap, count_tokens)


def _assemble(
    included: list[tuple[SymbolHit, Fetched]], leftovers: list[SymbolHit], cap: int, count_tokens: TokenCounter
) -> ContextBundle:
    sections = [_section(hit, fetched) for hit, fetched in included]
    outlined: list[SymbolHit] = []
    for hit in leftovers:
        if count_tokens(_render(sections, [*outlined, hit])) <= cap:
            outlined.append(hit)
    text = _render(sections, outlined)
    files = {hit.file_path for hit, _ in included} | {hit.file_path for hit in outlined}
    full_ids = tuple(hit.id for hit, fetched in included if fetched.kind == "source")
    return ContextBundle(text, count_tokens(text), full_ids, tuple(sorted(files)))

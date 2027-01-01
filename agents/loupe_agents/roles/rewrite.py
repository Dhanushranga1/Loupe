"""Turn a task written in plain words into a few short keyword queries (decision 0013)."""

from __future__ import annotations

import re
from collections.abc import Sequence

from loupe_agents.context.server import SymbolHit
from loupe_agents.llm.client import ChatClient
from loupe_agents.llm.messages import Message

MAX_QUERIES = 3
MAX_REPLY_TOKENS = 600  # room for a reasoning model to think before the three short lines
RRF_K = 60

REWRITE_PROMPT = (
    "You turn a developer's task into search queries for an index of a code base. "
    "Reply with 1 to 3 queries, one per line, and nothing else. "
    "Each query is 2 to 5 words that would appear in the names or docstrings of the functions "
    "that need to change, for example 'eviction cache decay' or 'token budget exceeded'. "
    "Use the vocabulary of code, not of the task. Do not write sentences."
)


def parse_queries(reply: str) -> list[str]:
    queries: list[str] = []
    for line in reply.splitlines():
        cleaned = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", line).strip().strip("\"'`")
        if cleaned and cleaned.lower() not in {query.lower() for query in queries}:
            queries.append(cleaned)
    return queries[:MAX_QUERIES]


MAP_SENTENCE = (
    "These are the files of the repository and their main names. Use names that appear here when the task matches them."
)


def rewrite_queries(task: str, client: ChatClient, repo_map: str | None = None) -> list[str]:
    """The model's queries, or the task itself when the model gave none."""
    system = REWRITE_PROMPT if repo_map is None else f"{REWRITE_PROMPT} {MAP_SENTENCE}\n\n{repo_map}"
    reply = client.chat([Message("system", system), Message("user", task)], max_tokens=MAX_REPLY_TOKENS)
    return parse_queries(reply.message.content) or [task]


def merge_hits(ranked_lists: Sequence[Sequence[SymbolHit]], limit: int) -> list[SymbolHit]:
    """Reciprocal rank fusion across the queries' result lists."""
    scores: dict[str, float] = {}
    by_id: dict[str, SymbolHit] = {}
    for hits in ranked_lists:
        for rank, hit in enumerate(hits, start=1):
            scores[hit.id] = scores.get(hit.id, 0.0) + 1.0 / (RRF_K + rank)
            by_id.setdefault(hit.id, hit)
    order = sorted(scores, key=lambda symbol_id: (-scores[symbol_id], symbol_id))
    return [by_id[symbol_id] for symbol_id in order[:limit]]


def interleave_hits(ranked_lists: Sequence[Sequence[SymbolHit]], limit: int) -> list[SymbolHit]:
    """Rank 1 of every query, then rank 2 of every query, and so on (decision 0018).

    Unlike `merge_hits`, a symbol one query ranks highly is never pushed out by noise the
    other queries happen to share.
    """
    chosen: dict[str, SymbolHit] = {}
    for rank in range(max((len(hits) for hits in ranked_lists), default=0)):
        for hits in ranked_lists:
            if rank < len(hits) and len(chosen) < limit:
                chosen.setdefault(hits[rank].id, hits[rank])
    return list(chosen.values())

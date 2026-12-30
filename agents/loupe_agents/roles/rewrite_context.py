"""The `loupe_rewrite` strategy: keyword queries from the task, merged, expanded to whole files."""

from __future__ import annotations

from dataclasses import dataclass

from loupe_agents.context.builder import build_from_hits
from loupe_agents.context.expand import with_file_siblings
from loupe_agents.context.server import LoupeServer
from loupe_agents.context.types import ContextBundle, TokenCounter
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.client import ChatClient
from loupe_agents.llm.metered import MeteredClient

from .rewrite import merge_hits, rewrite_queries

TOP_K_PER_QUERY = 10
EXPAND_FILES = 6


@dataclass(frozen=True)
class RewriteContext:
    bundle: ContextBundle
    llm_tokens: int
    queries: tuple[str, ...]


def build_context_with_rewrite(
    task: str,
    server: LoupeServer,
    client: ChatClient,
    ledger: TokenLedger,
    token_cap: int,
    count_tokens: TokenCounter,
) -> RewriteContext:
    queries = rewrite_queries(task, MeteredClient(client, ledger, "rewrite"))
    merged = merge_hits([server.search(query, TOP_K_PER_QUERY) for query in queries], TOP_K_PER_QUERY)
    bundle = build_from_hits(with_file_siblings(merged, server, EXPAND_FILES), server, token_cap, count_tokens)
    return RewriteContext(bundle, ledger.used, tuple(queries))

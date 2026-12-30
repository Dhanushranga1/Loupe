"""Lookup agent plus the context builder: the full 'agentic retrieval' strategy."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from loupe_agents.context.builder import build_from_hits
from loupe_agents.context.server import LoupeServer
from loupe_agents.context.types import ContextBundle, TokenCounter
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.client import ChatClient
from loupe_agents.llm.messages import ToolCall
from loupe_agents.llm.metered import MeteredClient

from .lookup import LookupAgent


@dataclass(frozen=True)
class LookupContext:
    bundle: ContextBundle
    llm_tokens: int  # what the agent's own model calls cost, counted against the strategy
    finished: bool
    steps: int
    stopped_because: str = ""


def build_context_with_lookup(
    task: str,
    server: LoupeServer,
    client: ChatClient,
    ledger: TokenLedger,
    token_cap: int,
    count_tokens: TokenCounter,
    on_tool_result: Callable[[ToolCall, str], None] | None = None,
) -> LookupContext:
    result = LookupAgent(MeteredClient(client, ledger, "lookup"), server, on_tool_result=on_tool_result).run(task)
    bundle = build_from_hits(result.hits, server, token_cap, count_tokens)
    return LookupContext(bundle, ledger.used, result.finished, result.steps, result.stopped_because)

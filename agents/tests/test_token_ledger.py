import json
from pathlib import Path

import pytest

from loupe_agents.ledger.token_ledger import BudgetExceeded, TokenLedger
from loupe_agents.llm.fake import FakeClient, text_response
from loupe_agents.llm.messages import Message, Usage
from loupe_agents.llm.metered import MeteredClient


def test_usage_accumulates_per_role() -> None:
    ledger = TokenLedger(1000)
    ledger.record("planner", Usage(100, 20))
    ledger.record("planner", Usage(50, 10))
    ledger.record("reviewer", Usage(30, 5))
    assert ledger.used == 215
    assert ledger.remaining == 785
    assert ledger.by_role()["planner"].calls == 2
    assert ledger.by_role()["reviewer"].prompt_tokens == 30


def test_ensure_room_refuses_what_does_not_fit() -> None:
    ledger = TokenLedger(100)
    ledger.record("planner", Usage(60, 0))
    ledger.ensure_room(40)
    with pytest.raises(BudgetExceeded, match="only 40 of 100"):
        ledger.ensure_room(41)


def test_log_records_counts_and_never_text(tmp_path: Path) -> None:
    log = tmp_path / "logs" / "run.jsonl"
    TokenLedger(1000, log).record("reviewer", Usage(7, 3), model="m")
    entry = json.loads(log.read_text())
    assert (entry["role"], entry["model"], entry["prompt_tokens"], entry["completion_tokens"]) == (
        "reviewer",
        "m",
        7,
        3,
    )
    assert set(entry) == {"timestamp", "role", "model", "prompt_tokens", "completion_tokens"}


def test_metered_client_charges_actual_usage() -> None:
    ledger = TokenLedger(1000)
    client = MeteredClient(FakeClient([text_response("ok", 40, 10)]), ledger, "planner")
    assert client.chat([Message("user", "hello")], max_tokens=100).message.content == "ok"
    assert ledger.used == 50


def test_metered_client_stops_before_calling_when_the_budget_cannot_cover_it() -> None:
    fake = FakeClient([text_response("never sent")])
    client = MeteredClient(fake, TokenLedger(50), "planner")
    with pytest.raises(BudgetExceeded):
        client.chat([Message("user", "x" * 400)], max_tokens=100)
    assert fake.calls == []

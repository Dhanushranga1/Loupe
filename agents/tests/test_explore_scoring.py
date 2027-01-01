from pathlib import Path

from loupe_agents.measure.explore import read_stream
from loupe_agents.measure.explore_scoring import invented_names, score


def test_task_a_scores_named_steps_and_order() -> None:
    answer = (
        "search_symbols_impl runs LexicalIndex and semantic search, then fuse (RRF) with pagerank, rerank, then MMR."
    )
    items = score("A", answer)
    assert all(items.values()) and len(items) == 8


def test_task_a_order_fails_when_rerank_comes_first() -> None:
    assert score("A", "rerank first, then fuse, then mmr")["order"] is False
    assert score("A", "fuse then rerank")["order"] is False  # mmr never mentioned


def test_task_b_items() -> None:
    items = score("B", "get_symbol_impl uses symbol_extraction_cost then request_symbols; returns DeniedResponse")
    assert items["entry point"] and items["cost estimate"] and items["charging"] and items["refusal"]
    assert not items["dropping"] and not items["big symbols"]


def test_invented_names_only_flags_identifiers_missing_from_the_tree(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("def real_function():\n    return 1\n")
    answer = "`real_function()` calls `made_up_helper` and `plain` words"
    assert invented_names(answer, tmp_path) == ["made_up_helper"]


def test_stream_reader_counts_tool_calls_and_finds_result() -> None:
    lines = [
        '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Grep"},{"type":"text","text":"x"}]}}',
        '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"mcp__loupe__search_symbols"}]}}',
        "not json",
        '{"type":"result","result":"done","total_cost_usd":0.1}',
    ]
    calls, final = read_stream("\n".join(lines))
    assert calls == {"Grep": 1, "mcp__loupe__search_symbols": 1} and final["result"] == "done"

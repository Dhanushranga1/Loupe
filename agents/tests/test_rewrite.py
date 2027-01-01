from pathlib import Path

from loupe_agents.context.grep_baseline import grep_defs_context
from loupe_agents.context.server import SymbolHit
from loupe_agents.llm.fake import FakeClient, text_response
from loupe_agents.measure.practical_judge import PracticalTotals, judge_rewrite, targets_found
from loupe_agents.measure.practical_tasks import PRACTICAL_TASKS, PracticalTask
from loupe_agents.roles.rewrite import merge_hits, parse_queries, rewrite_queries


def hit(name: str) -> SymbolHit:
    return SymbolHit(name, name, f"{name}.py", 1, 2, f"def {name}()")


def test_parse_strips_bullets_quotes_duplicates_and_caps_at_three() -> None:
    reply = '1. "eviction cache decay"\n- token budget\n* Token Budget\n\nfuse ranks\nextra line'
    assert parse_queries(reply) == ["eviction cache decay", "token budget", "fuse ranks"]


def test_rewrite_falls_back_to_the_task_when_the_reply_is_empty() -> None:
    client = FakeClient([text_response("")])
    assert rewrite_queries("do the thing", client) == ["do the thing"]


def test_rewrite_sends_the_task_as_the_user_message() -> None:
    client = FakeClient([text_response("a b")])
    rewrite_queries("plain task", client)
    assert client.calls[0][-1].content == "plain task"


def test_merge_ranks_hits_found_by_several_queries_first() -> None:
    merged = merge_hits([[hit("a"), hit("b")], [hit("c"), hit("b")]], limit=3)
    assert [h.id for h in merged] == ["b", "a", "c"]
    assert [h.id for h in merge_hits([[hit("a"), hit("b")]], limit=1)] == ["a"]


def test_target_needs_a_definition_not_a_mention() -> None:
    task = PracticalTask("t", ("fuse",))
    assert targets_found(task, "def fuse(a):\n  pass") == 1
    assert targets_found(task, "x = fuse(1)\nfuse_all") == 0


def test_task_set_has_twelve_tasks_and_thirteen_targets() -> None:
    assert len(PRACTICAL_TASKS) == 12
    assert sum(len(task.targets) for task in PRACTICAL_TASKS) == 13


def test_rule_requires_tokens_recall_and_gain_over_files() -> None:
    base = {"whole": PracticalTotals(1000, 4), "grep": PracticalTotals(800, 5)}
    files = PracticalTotals(500, 6)
    assert judge_rewrite(PracticalTotals(500, 9), base, files).passed
    assert not judge_rewrite(PracticalTotals(500, 8), base, files).passed  # gain of 2
    assert not judge_rewrite(PracticalTotals(600, 9), base, files).passed  # 600 > 70% of 800
    assert not judge_rewrite(PracticalTotals(500, 3), {"w": PracticalTotals(1000, 9)}, PracticalTotals(1, 0)).passed


def test_grep_baseline_ranks_by_definitions_and_paths(tmp_path: Path) -> None:
    (tmp_path / "eviction.py").write_text("class EvictionCache:\n    def decay_step(self): ...\n")
    (tmp_path / "other.py").write_text("# eviction decay eviction decay in a comment only\n")
    bundle = grep_defs_context("eviction cache decay", tmp_path, len)
    assert bundle.files == ("eviction.py",)


def test_interleave_takes_every_querys_best_hit_before_any_second_hit() -> None:
    from loupe_agents.roles.rewrite import interleave_hits

    noisy = [hit("n1"), hit("shared"), hit("n2")]
    good = [hit("target"), hit("shared"), hit("g2")]
    third = [hit("t1"), hit("shared"), hit("t2")]
    merged = interleave_hits([noisy, good, third], limit=4)
    assert [h.id for h in merged] == ["n1", "target", "t1", "shared"]
    assert "target" not in [h.id for h in merge_hits([noisy, good, third], limit=1)]  # what RRF did


def test_interleave_handles_uneven_and_empty_lists() -> None:
    from loupe_agents.roles.rewrite import interleave_hits

    assert interleave_hits([], limit=5) == []
    assert [h.id for h in interleave_hits([[hit("a")], [], [hit("b"), hit("c")]], limit=5)] == ["a", "b", "c"]


def test_interleave_rule_needs_gain_over_rrf_and_files() -> None:
    from loupe_agents.measure.practical_judge import judge_interleave

    base = {"whole": PracticalTotals(1000, 0), "grep": PracticalTotals(800, 0)}
    files, rrf = PracticalTotals(500, 6), PracticalTotals(500, 7)
    assert judge_interleave(PracticalTotals(500, 9), base, files, rrf).passed
    assert not judge_interleave(PracticalTotals(500, 8), base, files, rrf).passed  # only +1 over RRF
    assert not judge_interleave(PracticalTotals(600, 9), base, files, rrf).passed  # above 70% of grep

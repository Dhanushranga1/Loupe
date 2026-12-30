from loupe_agents.measure.metrics import StrategySummary, TaskResult, judge, recall, summarize


def result(strategy: str, tokens: int, symbol_recall: float | None) -> TaskResult:
    return TaskResult("abc", "task", strategy, tokens, symbol_recall, symbol_recall)


def test_recall_is_none_when_there_is_nothing_to_find() -> None:
    assert recall({"a"}, set()) is None
    assert recall({"a", "x"}, {"a", "b"}) == 0.5


def test_summary_averages_only_over_scorable_tasks() -> None:
    summary = summarize([result("loupe", 100, 1.0), result("loupe", 300, None), result("whole", 900, 0.5)])
    assert summary["loupe"].mean_tokens == 200
    assert summary["loupe"].mean_symbol_recall == 1.0
    assert summary["loupe"].recall_tasks == 1
    assert summary["whole"].mean_symbol_recall == 0.5


def make(tokens: float, recall_value: float | None) -> StrategySummary:
    return StrategySummary(5, tokens, recall_value, 5, recall_value)


def test_gate_passes_only_when_cheaper_and_recall_holds() -> None:
    assert judge(make(600, 0.8), make(1000, 0.9)).passed
    assert not judge(make(800, 0.9), make(1000, 0.9)).passed  # not cheap enough
    assert not judge(make(300, 0.4), make(1000, 0.9)).passed  # cheap but misses too much


def test_gate_fails_when_recall_cannot_be_compared() -> None:
    verdict = judge(make(100, None), make(1000, 0.9))
    assert not verdict.passed and "cannot be compared" in verdict.reason

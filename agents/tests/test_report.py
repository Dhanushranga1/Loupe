import json
from pathlib import Path

from loupe_agents.measure.metrics import StrategySummary, TaskResult, Verdict
from loupe_agents.measure.report import render_markdown, write_report

SUMMARIES = {
    "loupe": StrategySummary(2, 900.0, 0.5, 2, 0.75, 150.0),
    "whole_files": StrategySummary(2, 4000.0, None, 0, None, 0.0),
}


def test_markdown_shows_each_strategy_and_the_verdict() -> None:
    text = render_markdown(SUMMARIES, {"loupe": Verdict(False, "too costly")}, 3000)
    assert "| loupe | 2 | 900 | 150 | 50% | 2 | 75% |" in text
    assert "| whole_files | 2 | 4000 | 0 | n/a | 0 | n/a |" in text
    assert "Gate for loupe: FAIL. too costly" in text


def test_report_files_are_written_with_the_raw_rows(tmp_path: Path) -> None:
    rows = [TaskResult("abc", "do a thing", "loupe", 900, 0.5, 1.0)]
    path = write_report(tmp_path / "out", rows, SUMMARIES, {"loupe": Verdict(True, "ok")}, 3000)
    saved = json.loads(path.read_text())
    assert saved["tasks"][0]["tokens"] == 900 and saved["verdicts"]["loupe"]["passed"] is True
    assert path.with_suffix(".md").exists()

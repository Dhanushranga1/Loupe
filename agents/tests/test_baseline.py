from pathlib import Path

from loupe_agents.context.baseline import significant_words, whole_file_context

from .helpers import count_words


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_significant_words_drops_short_words_and_punctuation() -> None:
    assert significant_words("Fix the N+1 query in db!") == ["fix", "the", "query"]


def test_reads_the_files_that_mention_the_task_most_in_full(tmp_path: Path) -> None:
    write(tmp_path, "billing.py", "def invoice(): pass\n# invoice invoice")
    write(tmp_path, "pkg/other.py", "def unrelated(): pass")
    write(tmp_path, "pkg/tax.py", "def tax(): return invoice")
    bundle = whole_file_context("compute invoice totals", tmp_path, count_words, top_files=2)
    assert bundle.files == ("billing.py", "pkg/tax.py")
    assert "def unrelated" not in bundle.text
    assert bundle.tokens == count_words(bundle.text)


def test_files_with_no_match_are_not_read_and_ties_are_stable(tmp_path: Path) -> None:
    write(tmp_path, "b.py", "alpha")
    write(tmp_path, "a.py", "alpha")
    write(tmp_path, "c.py", "nothing here")
    assert whole_file_context("alpha", tmp_path, count_words, top_files=5).files == ("a.py", "b.py")

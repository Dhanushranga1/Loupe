import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from loupe_agents.context.server import LoupeServerError
from loupe_agents.measure.runner import export_parent, free_port, running_server


def git(repo: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(repo), *arguments], check=True, capture_output=True)


def make_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "t")
    (repo / "a.py").write_text("before = 1\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "first")
    (repo / "a.py").write_text("after = 2\n")
    git(repo, "commit", "-qam", "second")
    sha = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True)
    return repo, sha.stdout.strip()


def test_export_parent_gives_the_tree_before_the_commit(tmp_path: Path) -> None:
    repo, sha = make_repo(tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "loupe.manifest.yaml").write_text("schema_version: 1\n")
    export_parent(repo, sha, tmp_path / "out", tmp_path / "config")
    assert (tmp_path / "out" / "a.py").read_text() == "before = 1\n"
    assert (tmp_path / "out" / "loupe.manifest.yaml").exists()


def test_free_port_is_usable() -> None:
    assert 1024 < free_port() < 65536


def test_running_server_waits_for_readiness_and_stops_its_process(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub = tmp_path / "loupe_cli"
    stub.mkdir()
    (stub / "__init__.py").write_text("")
    (stub / "main.py").write_text(
        textwrap.dedent(
            """
            import http.server, sys
            port = int(sys.argv[sys.argv.index("--port") + 1])
            class Handler(http.server.BaseHTTPRequestHandler):
                def do_GET(self):
                    self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
                def log_message(self, *args): pass
            http.server.HTTPServer(("127.0.0.1", port), Handler).serve_forever()
            """
        )
    )
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    with running_server(sys.executable, tmp_path, tmp_path / "server.log") as server:
        server.wait_until_ready(5)


def test_running_server_fails_fast_when_the_process_dies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))  # no loupe_cli here, so the child exits at once
    with pytest.raises(LoupeServerError, match="exited"):
        with running_server(sys.executable, tmp_path, tmp_path / "server.log"):
            pass


def test_older_than_keeps_only_tasks_after_the_pinned_commit() -> None:
    from loupe_agents.measure.runner import MeasurementTask, tasks_older_than

    tasks = [MeasurementTask(sha, "d", (), ()) for sha in ("c3333", "b2222", "a1111", "z0000")]
    assert [t.commit for t in tasks_older_than(tasks, "b2222")] == ["a1111", "z0000"]
    with pytest.raises(ValueError):
        tasks_older_than(tasks, "nope")

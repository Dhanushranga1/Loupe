"""Runs both context strategies against a real Loupe server for each historical task."""

from __future__ import annotations

import io
import os
import shutil
import socket
import subprocess
import tarfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from loupe_agents.context.baseline import whole_file_context
from loupe_agents.context.builder import build_context
from loupe_agents.context.server import LoupeServer
from loupe_agents.context.types import ContextBundle, TokenCounter

from .metrics import TaskResult, recall

READY_TIMEOUT_SECONDS = 300.0
CONFIG_FILES = ("loupe.manifest.yaml", ".loupeignore")


@dataclass(frozen=True)
class MeasurementTask:
    commit: str
    description: str
    truth_symbol_ids: tuple[str, ...]
    truth_files: tuple[str, ...]


@dataclass(frozen=True)
class RunSettings:
    server_python: str
    token_cap: int
    count_tokens: TokenCounter
    config_source: Path  # a repo whose manifest and .loupeignore every snapshot reuses


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def export_parent(repo: Path, commit: str, destination: Path, config_source: Path) -> None:
    """The tree as it was just before `commit`, i.e. what an agent starting that task would see."""
    archive = subprocess.run(
        ["git", "-C", str(repo), "archive", "--format=tar", f"{commit}^"], capture_output=True, check=True
    ).stdout
    destination.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(destination, filter="data")
    for name in CONFIG_FILES:
        if (config_source / name).is_file():
            shutil.copy(config_source / name, destination / name)


@contextmanager
def running_server(python: str, root: Path, log_path: Path) -> Iterator[LoupeServer]:
    """Start `loupe serve` on a free port and stop that same process afterwards."""
    port = free_port()
    environment = {**os.environ, "HF_HUB_OFFLINE": "1"}
    command = [python, "-m", "loupe_cli.main", "serve", str(root), "--port", str(port)]
    with log_path.open("w") as log:
        process = subprocess.Popen(command, cwd=root, env=environment, stdout=log, stderr=subprocess.STDOUT)
        try:
            server = LoupeServer(f"http://127.0.0.1:{port}")
            server.wait_until_ready(READY_TIMEOUT_SECONDS, still_running=lambda: process.poll() is None)
            yield server
        finally:
            process.terminate()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()


def _result(
    task: MeasurementTask, strategy: str, bundle: ContextBundle, covered: set[str], scorable: set[str], files: set[str]
) -> TaskResult:
    file_recall = recall(set(bundle.files), files)
    return TaskResult(
        task.commit[:10], task.description, strategy, bundle.tokens, recall(covered, scorable), file_recall
    )


def measure_task(task: MeasurementTask, repo: Path, work_root: Path, settings: RunSettings) -> list[TaskResult]:
    checkout = work_root / task.commit[:10]
    export_parent(repo, task.commit, checkout, settings.config_source)
    try:
        with running_server(settings.server_python, checkout, work_root / f"{task.commit[:10]}.log") as server:
            ids_by_file = {name: set(server.symbol_ids_in(name)) for name in task.truth_files}
            scorable = set(task.truth_symbol_ids) & set().union(*ids_by_file.values())
            existing_files = {name for name, ids in ids_by_file.items() if ids}
            loupe = build_context(task.description, server, settings.token_cap, settings.count_tokens)
        baseline = whole_file_context(task.description, checkout, settings.count_tokens)
    finally:
        shutil.rmtree(checkout, ignore_errors=True)
    read_ids = set().union(*(ids_by_file[name] for name in baseline.files if name in ids_by_file))
    return [
        _result(task, "loupe", loupe, set(loupe.full_symbol_ids), scorable, existing_files),
        _result(task, "whole_files", baseline, read_ids, scorable, existing_files),
    ]

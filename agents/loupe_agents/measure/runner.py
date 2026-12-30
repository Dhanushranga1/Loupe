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
from loupe_agents.context.builder import build_context, build_from_hits
from loupe_agents.context.expand import with_file_siblings
from loupe_agents.context.server import LoupeServer
from loupe_agents.context.types import ContextBundle, TokenCounter
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.client import ChatClient
from loupe_agents.roles.lookup_context import LookupContext, build_context_with_lookup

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
    lookup_client: ChatClient | None = None  # set to also measure the lookup agent
    lookup_budget_tokens: int = 20000
    top_k: int = 10  # search results the single-shot strategy may choose from
    expand_files: int = 0  # above 0, also measure `loupe_files`: hits plus siblings from this many files


def tasks_older_than(tasks: list[MeasurementTask], commit: str) -> list[MeasurementTask]:
    """The tasks mined from commits older than `commit`. A count taken from HEAD moves with every new
    commit, so an unseen set is pinned by commit instead. `tasks` are newest first, as mined."""
    positions = [index for index, task in enumerate(tasks) if task.commit.startswith(commit)]
    if not positions:
        raise ValueError(f"No task was mined for commit {commit}; pick a commit that is one of the tasks.")
    return tasks[positions[0] + 1 :]


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def export_commit(repo: Path, ref: str, destination: Path, config_source: Path) -> None:
    """The tree at `ref`, plus the manifest and ignore file the server needs."""
    archive = subprocess.run(
        ["git", "-C", str(repo), "archive", "--format=tar", ref], capture_output=True, check=True
    ).stdout
    destination.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(destination, filter="data")
    for name in CONFIG_FILES:
        if (config_source / name).is_file():
            shutil.copy(config_source / name, destination / name)


def export_parent(repo: Path, commit: str, destination: Path, config_source: Path) -> None:
    """The tree as it was just before `commit`, i.e. what an agent starting that task would see."""
    export_commit(repo, f"{commit}^", destination, config_source)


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
    task: MeasurementTask,
    strategy: str,
    bundle: ContextBundle,
    covered: set[str],
    scorable: set[str],
    files: set[str],
    llm_tokens: int = 0,
) -> TaskResult:
    return TaskResult(
        task.commit[:10],
        task.description,
        strategy,
        bundle.tokens + llm_tokens,
        recall(covered, scorable),
        recall(set(bundle.files), files),
        llm_tokens,
    )


def _file_context(task: MeasurementTask, server: LoupeServer, settings: RunSettings) -> ContextBundle | None:
    if settings.expand_files <= 0:
        return None
    hits = with_file_siblings(server.search(task.description, settings.top_k), server, settings.expand_files)
    return build_from_hits(hits, server, settings.token_cap, settings.count_tokens)


def _lookup_context(task: MeasurementTask, server: LoupeServer, settings: RunSettings) -> LookupContext | None:
    if settings.lookup_client is None:
        return None
    ledger = TokenLedger(settings.lookup_budget_tokens)
    return build_context_with_lookup(
        task.description, server, settings.lookup_client, ledger, settings.token_cap, settings.count_tokens
    )


def measure_task(task: MeasurementTask, repo: Path, work_root: Path, settings: RunSettings) -> list[TaskResult]:
    checkout = work_root / task.commit[:10]
    export_parent(repo, task.commit, checkout, settings.config_source)
    try:
        with running_server(settings.server_python, checkout, work_root / f"{task.commit[:10]}.log") as server:
            ids_by_file = {name: set(server.symbol_ids_in(name)) for name in task.truth_files}
            scorable = set(task.truth_symbol_ids) & set().union(*ids_by_file.values())
            existing_files = {name for name, ids in ids_by_file.items() if ids}
            loupe = build_context(task.description, server, settings.token_cap, settings.count_tokens, settings.top_k)
            lookup = _lookup_context(task, server, settings)
            files = _file_context(task, server, settings)
        baseline = whole_file_context(task.description, checkout, settings.count_tokens)
    finally:
        shutil.rmtree(checkout, ignore_errors=True)
    read_ids = set().union(*(ids_by_file[name] for name in baseline.files if name in ids_by_file))
    results = [
        _result(task, "loupe", loupe, set(loupe.full_symbol_ids), scorable, existing_files),
        _result(task, "whole_files", baseline, read_ids, scorable, existing_files),
    ]
    if files is not None:
        results.append(_result(task, "loupe_files", files, set(files.full_symbol_ids), scorable, existing_files))
    if lookup is not None:
        bundle = lookup.bundle
        results.append(
            _result(
                task, "loupe_lookup", bundle, set(bundle.full_symbol_ids), scorable, existing_files, lookup.llm_tokens
            )
        )
    return results

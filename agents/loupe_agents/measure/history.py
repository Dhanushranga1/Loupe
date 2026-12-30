"""Turns a repo's git history into measurement tasks, reusing Loupe's own task miner."""

from __future__ import annotations

from loupe_core.eval.mine_history import mine_history

from .runner import MeasurementTask


def tasks_from_history(repo_path: str, limit: int) -> list[MeasurementTask]:
    return [
        MeasurementTask(
            task.commit_sha,
            task.task_description,
            tuple(task.ground_truth_symbol_ids),
            tuple(task.ground_truth_files),
        )
        for task in mine_history(repo_path, max_commits=limit)
    ]

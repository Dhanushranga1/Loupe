"""Headless Claude Code exploration runs with and without Loupe (decision 0020).

    python -m loupe_agents.measure.explore --scratch <dir> --task A|B --condition W|L --server-python <py>

Needs the `claude` CLI on the path; the Loupe condition also needs a Python that can run `loupe serve`.
Writes the answer, the event stream and a scored summary under <scratch>/<task>-<condition>/.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .explore_scoring import TASKS, invented_names, score
from .runner import export_commit, running_server

COMMIT = "86b62bb"
LOUPE_SENTENCE = " Loupe's MCP tools are available; use them to find code instead of reading whole files."
READ_ONLY = ["Read", "Grep", "Glob"]


def claude_command(prompt: str, config: Path, allowed: list[str]) -> list[str]:
    return [
        "claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--mcp-config", str(config),
        "--strict-mcp-config", "--max-budget-usd", "3", "--no-session-persistence", "--allowedTools", *allowed,
    ]  # fmt: skip


def read_stream(stream: str) -> tuple[dict[str, int], dict[str, object]]:
    """Tool-call counts by name, and the final result event."""
    calls: dict[str, int] = {}
    final: dict[str, object] = {}
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "assistant":
            for block in event["message"]["content"]:
                if block.get("type") == "tool_use":
                    calls[block["name"]] = calls.get(block["name"], 0) + 1
        if event.get("type") == "result":
            final = event
    return calls, final


def summarize(task: str, condition: str, stream: str, tree: Path, seconds: int) -> dict[str, object]:
    calls, final = read_stream(stream)
    answer = str(final.get("result", ""))
    items = score(task, answer)
    usage = final.get("usage") or {}
    assert isinstance(usage, dict)
    return {
        "run": f"{task}-{condition}", "items": items, "score": sum(items.values()), "possible": len(items),
        "invented": invented_names(answer, tree), "cost_usd": final.get("total_cost_usd"),
        "turns": final.get("num_turns"), "tool_calls": calls,
        "loupe_calls": sum(count for name, count in calls.items() if name.startswith("mcp__loupe")),
        "cache_read": usage.get("cache_read_input_tokens"), "output_tokens": usage.get("output_tokens"),
        "seconds": seconds, "stop": final.get("subtype"), "answer": answer,
    }  # fmt: skip


def run_claude(prompt: str, tree: Path, config: Path, allowed: list[str]) -> str:
    result = subprocess.run(
        claude_command(prompt, config, allowed), cwd=tree, capture_output=True, text=True, timeout=1500
    )
    return result.stdout


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--task", choices=sorted(TASKS), required=True)
    parser.add_argument("--condition", choices=["W", "L"], required=True)
    parser.add_argument("--server-python", required=True)
    options = parser.parse_args(arguments)
    repo = options.repo.resolve()
    run = options.scratch / f"{options.task}-{options.condition}"
    tree, config = run / "tree", run / "mcp.json"
    export_commit(repo, COMMIT, tree, repo)
    shutil.rmtree(tree / ".claude", ignore_errors=True)  # the repo's own hooks would answer in place of the agent
    began = time.time()
    if options.condition == "W":
        config.write_text(json.dumps({"mcpServers": {}}))
        stream = run_claude(TASKS[options.task], tree, config, READ_ONLY)
    else:
        with running_server(options.server_python, tree, run / "server.log") as server:
            url = f"{server._base_url}/mcp"  # the same server the run talks to
            config.write_text(json.dumps({"mcpServers": {"loupe": {"type": "http", "url": url}}}))
            stream = run_claude(TASKS[options.task] + LOUPE_SENTENCE, tree, config, [*READ_ONLY, "mcp__loupe"])
    (run / "stream.jsonl").write_text(stream)
    summary = summarize(options.task, options.condition, stream, tree, round(time.time() - began))
    (run / "summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "answer"}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

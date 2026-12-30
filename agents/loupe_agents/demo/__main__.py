"""Watch the lookup agent work on one task.

    python -m loupe_agents.demo "task text" --repo . --server-python <python with Loupe> --html out.html
    python -m loupe_agents.demo "task text" --server-url http://127.0.0.1:8765 --live

Needs GROQ_API_KEY and GROQ_MODEL in the environment.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import threading
import webbrowser
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path

from loupe_agents.context.server import LoupeServer
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.client import ChatClient, LLMError
from loupe_agents.llm.groq import GroqClient
from loupe_agents.measure.__main__ import token_counter
from loupe_agents.measure.runner import running_server
from loupe_agents.roles.lookup import MAX_STEPS
from loupe_agents.roles.lookup_context import build_context_with_lookup

from .events import EventLog
from .live_server import start_server
from .page import replay_page
from .summary import RunSummary, summarize_run, to_json
from .text_view import print_results, print_step, print_summary, print_task
from .trace import Step, TracingClient


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m loupe_agents.demo", description=__doc__)
    parser.add_argument("task")
    parser.add_argument("--server-url", help="use a Loupe server that is already running")
    parser.add_argument("--repo", type=Path, help="start a throwaway server on this repo")
    parser.add_argument("--server-python", help="python that has Loupe installed (with --repo)")
    parser.add_argument("--budget", type=int, default=20000, help="model tokens allowed")
    parser.add_argument("--token-cap", type=int, default=3000, help="size of the final context")
    parser.add_argument("--live", action="store_true", help="serve a dashboard in your browser while the run happens")
    parser.add_argument("--port", type=int, default=0, help="port for --live (default: any free port)")
    parser.add_argument("--no-open", action="store_true", help="with --live, do not open the browser")
    parser.add_argument("--exit-when-done", action="store_true", help="with --live, stop when the run ends")
    parser.add_argument("--json", type=Path, help="also write the full trace as JSON")
    parser.add_argument("--html", type=Path, help="also write a page you can open in a browser")
    return parser.parse_args(argv)


def open_server(options: argparse.Namespace) -> AbstractContextManager[LoupeServer]:
    if options.server_url:
        return nullcontext(LoupeServer(options.server_url))
    if options.repo and options.server_python:
        log = Path(tempfile.mkdtemp(prefix="loupe-demo-")) / "server.log"
        return running_server(options.server_python, options.repo.resolve(), log)
    raise SystemExit("Give either --server-url, or both --repo and --server-python.")


def run_agent(options: argparse.Namespace, client: ChatClient, log: EventLog) -> RunSummary:
    def on_step(step: Step) -> None:
        print_step(step)
        log.call_finished(step)

    def on_results(step: Step) -> None:
        print_results(step)
        log.results(step)

    tracer = TracingClient(client, on_step, on_results, on_start=log.call_started)
    log.started(options.task, options.budget, MAX_STEPS)
    with open_server(options) as server:
        ledger = TokenLedger(options.budget)
        context = build_context_with_lookup(
            options.task, server, tracer, ledger, options.token_cap, token_counter(), tracer.tool_result
        )
    summary = summarize_run(options.task, tracer, context, options.budget)
    log.finished(summary)
    return summary


def show_dashboard(options: argparse.Namespace, log: EventLog) -> None:
    _, address = start_server(log, options.port)
    print("Dashboard:", address)
    if not options.no_open:
        webbrowser.open(address)


def main(argv: list[str]) -> int:
    options = parse_arguments(argv)
    log = EventLog()
    try:
        client = GroqClient.from_env(on_retry=log.retrying)
    except LLMError as error:
        raise SystemExit(f"A model is needed: {error}") from error
    if options.live:
        show_dashboard(options, log)
    print_task(options.task, options.budget)
    try:
        summary = run_agent(options, client, log)
    except Exception as error:
        log.failed(f"{type(error).__name__}: {error}")
        raise
    print_summary(summary)
    write_outputs(options, summary, log)
    if options.live and not options.exit_when_done:
        print("The dashboard stays up. Press Ctrl+C to stop.")
        threading.Event().wait()
    return 0


def write_outputs(options: argparse.Namespace, summary: RunSummary, log: EventLog) -> None:
    if options.html:
        options.html.write_text(replay_page(log.all()), encoding="utf-8")
        print("Replay page written to", options.html.resolve())
    if options.json:
        options.json.write_text(to_json(summary), encoding="utf-8")
        print("Trace written to", options.json.resolve())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

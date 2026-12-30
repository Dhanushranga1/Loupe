import json
import urllib.request

from loupe_agents.demo.events import EventLog
from loupe_agents.demo.live_server import start_server
from loupe_agents.demo.page import live_page, replay_page
from loupe_agents.demo.summary import RunSummary, summarize_run
from loupe_agents.demo.trace import TracingClient, chosen_ids
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.fake import FakeClient
from loupe_agents.roles.lookup_context import build_context_with_lookup

from .helpers import count_words, fake_server, hit, tool_response

ID = "a1b2c3d4e5f60718"
SOURCE = {"source": "def f(): return 1", "already_resident": False}


def run_demo(task: str = "fix </script> retry") -> tuple[TracingClient, RunSummary, EventLog]:
    server = fake_server([hit(ID)], {ID: SOURCE})
    client = FakeClient(
        [tool_response(("search", {"query": "retry"})), tool_response(("finish", {"symbol_ids": [ID, "zz"]}))]
    )
    log = EventLog()
    log.started(task, 5000, 6)
    tracer = TracingClient(client, log.call_finished, log.results, on_start=log.call_started)
    context = build_context_with_lookup(task, server, tracer, TokenLedger(5000), 1000, count_words, tracer.tool_result)
    summary = summarize_run(task, tracer, context, 5000)
    log.finished(summary)
    return tracer, summary, log


def test_tracer_records_calls_and_the_results_the_tools_returned() -> None:
    tracer, _, _ = run_demo()
    assert tracer.steps[0].calls[0].name == "search"
    assert any(ID in text for text in tracer.steps[0].results.values())
    assert chosen_ids(tracer.steps) == [ID, "zz"]


def test_summary_marks_made_up_ids_and_says_where_each_symbol_was_first_shown() -> None:
    _, summary, _ = run_demo()
    assert summary.unknown_ids == ("zz",)
    assert summary.finished
    assert summary.selected[0].step == 1 and summary.selected[0].via.startswith("search")


def test_events_arrive_in_order_for_each_call() -> None:
    _, _, log = run_demo()
    kinds = [event["type"] for event in log.all()]
    assert kinds[0] == "start" and kinds[-1] == "done"
    assert kinds.index("call_start") < kinds.index("call_end") < kinds.index("results")


def test_replay_page_cannot_be_broken_out_of_by_text_in_the_run() -> None:
    _, _, log = run_demo()
    page = replay_page(log.all())
    assert page.count("</script>") == 2  # the data block and the code block, none from the task text
    assert 'id="events"' in page and 'id="events"' in page


def test_a_failed_model_call_is_traced_and_shown_as_stopped_early() -> None:
    server = fake_server([hit(ID)], {ID: SOURCE})
    log = EventLog()
    tracer = TracingClient(FakeClient([]), log.call_finished)  # no scripted replies: every call fails
    context = build_context_with_lookup("task", server, tracer, TokenLedger(5000), 1000, count_words)
    summary = summarize_run("task", tracer, context, 5000)
    assert tracer.steps and "LLMError" in tracer.steps[0].error
    assert not summary.finished and "scripted responses" in summary.stopped_because
    assert any(event["error"] for event in log.all())


def test_the_live_server_serves_the_page_and_streams_events_from_the_start() -> None:
    _, _, log = run_demo()
    server, address = start_server(log, 0)
    try:
        with urllib.request.urlopen(address, timeout=5) as page:
            assert b"EventSource" in page.read() and live_page().startswith("<!doctype html>")
        with urllib.request.urlopen(address + "events", timeout=5) as stream:
            first = json.loads(stream.readline().decode().removeprefix("data: "))
        assert first["type"] == "start"
    finally:
        server.shutdown()

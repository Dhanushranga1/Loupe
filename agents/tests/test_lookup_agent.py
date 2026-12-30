from loupe_agents.context.server import LoupeServer
from loupe_agents.ledger.token_ledger import TokenLedger
from loupe_agents.llm.client import LLMError
from loupe_agents.llm.fake import FakeClient, text_response
from loupe_agents.llm.messages import Message
from loupe_agents.llm.metered import MeteredClient
from loupe_agents.roles.lookup import MAX_SELECTED, LookupAgent
from loupe_agents.roles.lookup_context import build_context_with_lookup

from .helpers import compact, count_words, fake_server, hit, tool_response

SOURCE = {"source": "def f(): return 1", "already_resident": False}


def server_with(hits: dict[str, list[dict[str, object]]]) -> LoupeServer:
    fetched = {str(row["symbol_id"]): SOURCE for rows in hits.values() for row in rows}
    return fake_server(hits, fetched, {"core/a.py": [compact("a"), compact("b", "g")]})


def test_search_then_finish_returns_the_chosen_symbols_in_order() -> None:
    server = server_with({"retry logic": [hit("a"), hit("b", name="g")]})
    client = FakeClient(
        [
            tool_response(("search", {"query": "retry logic"})),
            tool_response(("finish", {"symbol_ids": ["b", "a"]})),
        ]
    )
    result = LookupAgent(client, server).run("fix the retry")
    assert [h.id for h in result.hits] == ["b", "a"]
    assert result.finished and result.steps == 2


def test_tool_results_are_fed_back_to_the_model() -> None:
    server = server_with({"q": [hit("a")]})
    client = FakeClient([tool_response(("search", {"query": "q"})), tool_response(("finish", {"symbol_ids": ["a"]}))])
    LookupAgent(client, server).run("task")
    second_call = client.calls[1]
    assert second_call[0].role == "system" and second_call[-1].role == "tool"
    assert "a core/a.py:1 def f()" in second_call[-1].content


def test_list_file_shows_siblings_and_their_ids_become_choosable() -> None:
    client = FakeClient(
        [tool_response(("list_file", {"path": "core/a.py"})), tool_response(("finish", {"symbol_ids": ["b"]}))]
    )
    result = LookupAgent(client, server_with({})).run("task")
    assert [h.id for h in result.hits] == ["b"]


def test_ids_the_model_invents_are_dropped_and_reported() -> None:
    client = FakeClient(
        [tool_response(("search", {"query": "q"})), tool_response(("finish", {"symbol_ids": ["a", "ghost"]}))]
    )
    result = LookupAgent(client, server_with({"q": [hit("a")]})).run("task")
    assert [h.id for h in result.hits] == ["a"]
    assert result.unknown_ids == ("ghost",)


def test_never_finishing_falls_back_to_what_was_shown_and_says_so() -> None:
    searches = [tool_response(("search", {"query": "q"})) for _ in range(3)]
    result = LookupAgent(FakeClient(searches), server_with({"q": [hit("a"), hit("b", name="g")]}), max_steps=3).run("t")
    assert not result.finished
    assert [h.id for h in result.hits] == ["a", "b"]


def test_a_reply_without_tool_calls_is_reminded_to_finish() -> None:
    client = FakeClient([text_response("I think so"), tool_response(("finish", {"symbol_ids": []}))])
    result = LookupAgent(client, server_with({})).run("task")
    assert result.finished and client.calls[1][-1] == Message("user", "Call finish with the symbol ids to read.")


def test_bad_arguments_are_answered_with_an_error_not_guessed_at() -> None:
    client = FakeClient([tool_response(("search", {"query": 42})), tool_response(("finish", {"symbol_ids": "a"}))])
    agent = LookupAgent(client, server_with({}), max_steps=3)
    result = agent.run("task")
    assert "Missing or invalid" in client.calls[1][-1].content
    assert not result.finished and result.hits == ()


def test_at_most_twelve_symbols_are_chosen() -> None:
    rows = [hit(str(n), name=f"f{n}") for n in range(20)]
    ids = [str(n) for n in range(20)]
    client = FakeClient([tool_response(("search", {"query": "q"})), tool_response(("finish", {"symbol_ids": ids}))])
    result = LookupAgent(client, server_with({"q": rows})).run("task")
    assert len(result.hits) <= MAX_SELECTED


def test_running_out_of_budget_stops_the_loop_without_calling_the_model() -> None:
    fake = FakeClient([tool_response(("search", {"query": "q"}))])
    metered = MeteredClient(fake, TokenLedger(10), "lookup")
    result = LookupAgent(metered, server_with({"q": [hit("a")]})).run("task")
    assert not result.finished and fake.calls == []


def test_model_cost_is_counted_with_the_context() -> None:
    server = server_with({"q": [hit("a")]})
    client = FakeClient(
        [
            tool_response(("search", {"query": "q"}), prompt=200, completion=30),
            tool_response(("finish", {"symbol_ids": ["a"]}), prompt=300, completion=10),
        ]
    )
    ledger = TokenLedger(5000)
    outcome = build_context_with_lookup("task", server, client, ledger, 500, count_words)
    assert outcome.llm_tokens == 540
    assert outcome.bundle.full_symbol_ids == ("a",)
    assert outcome.finished and outcome.steps == 2


def test_stop_reason_is_reported_when_the_model_never_finishes() -> None:
    server = server_with({"x": [hit("a")]})
    client = FakeClient([tool_response(("search", {"query": "x"}))] * 2)
    result = LookupAgent(client, server, max_steps=2).run("task")
    assert not result.finished
    assert "no finish call within 2 steps" in result.stopped_because


def test_multiline_signatures_stay_on_one_line() -> None:
    from loupe_agents.context.server import SymbolHit
    from loupe_agents.tools.lookup_tools import format_hits

    text = format_hits([SymbolHit("a", "a", "f.py", 1, 2, "def f(\n        x,\n        y,\n)")])
    assert "\n" not in text


def test_a_repeated_call_is_refused_and_the_last_step_is_a_fresh_plain_text_prompt() -> None:
    server = server_with({"x": [hit("a")]})
    repeat = tool_response(("search", {"query": "x"}))
    client = FakeClient([repeat, repeat, text_response('Here: ["a"]')])
    answers: list[str] = []
    agent = LookupAgent(client, server, max_steps=3, on_tool_result=lambda call, text: answers.append(text))
    result = agent.run("task")
    assert result.finished and [h.id for h in result.hits] == ["a"]
    assert "already made this exact call" in answers[1]
    assert client.tools_offered[-1] == []  # no tools on the last step: the answer is plain text
    final = client.calls[-1]
    assert [m.role for m in final] == ["system", "user"]  # fresh prompt: no tool history to imitate
    assert "Task: task" in final[1].content


def test_one_bad_model_reply_is_retried_before_giving_up() -> None:
    class Flaky:
        def __init__(self) -> None:
            self.inner = FakeClient([tool_response(("finish", {"symbol_ids": ["a"]}))])
            self.failed = False

        def chat(self, messages, tools=None, *, max_tokens=1024):  # type: ignore[no-untyped-def]
            if not self.failed:
                self.failed = True
                raise LLMError("400 bad tool json")
            return self.inner.chat(messages, tools, max_tokens=max_tokens)

    server = server_with({"x": [hit("a")]})
    server_search = LookupAgent(Flaky(), server)
    # the retry succeeds, but finish names an id no tool returned, so it is dropped and reported
    result = server_search.run("task")
    assert result.finished and result.unknown_ids == ("a",)


def test_a_file_listing_shows_more_than_a_search_does() -> None:
    from loupe_agents.tools.lookup_tools import MAX_FILE_LINES, MAX_RESULT_LINES, LookupTools
    from loupe_agents.llm.messages import ToolCall

    rows = [compact(f"id{i:02d}", f"f{i}") for i in range(MAX_FILE_LINES + 5)]
    tools = LookupTools(fake_server([], {}, {"core/a.py": rows}))
    text = tools.run(ToolCall("1", "list_file", {"path": "core/a.py"}))
    assert text.count("\n") + 1 == MAX_FILE_LINES + 1 and MAX_FILE_LINES > MAX_RESULT_LINES


def test_a_rejected_tool_call_gets_a_note_and_the_run_continues() -> None:
    from loupe_agents.llm.client import ToolCallRejected

    class RejectsOnce:
        def __init__(self) -> None:
            self.inner = FakeClient(
                [tool_response(("search", {"query": "x"})), tool_response(("finish", {"symbol_ids": ["a"]}))]
            )
            self.rejected = False

        def chat(self, messages, tools=None, *, max_tokens=1024):  # type: ignore[no-untyped-def]
            if not self.rejected:
                self.rejected = True
                raise ToolCallRejected("400", "open_file")
            return self.inner.chat(messages, tools, max_tokens=max_tokens)

    agent = LookupAgent(RejectsOnce(), server_with({"x": [hit("a")]}))
    result = agent.run("task")
    assert result.finished and [h.id for h in result.hits] == ["a"]


def test_read_symbol_returns_source_only_for_ids_a_tool_showed() -> None:
    from loupe_agents.llm.messages import ToolCall
    from loupe_agents.tools.lookup_tools import LookupTools

    tools = LookupTools(server_with({"x": [hit("a")]}))
    assert "Unknown id" in tools.run(ToolCall("1", "read_symbol", {"id": "zz"}))
    tools.run(ToolCall("2", "search", {"query": "x"}))
    assert tools.run(ToolCall("3", "read_symbol", {"id": "a"})) == "def f(): return 1"


def test_a_plain_text_answer_on_the_last_step_is_read_but_not_before() -> None:
    server = server_with({"x": [hit("a")]})
    early = FakeClient([text_response('["a"]'), tool_response(("search", {"query": "x"}))])
    assert not LookupAgent(early, server, max_steps=2).run("task").finished
    late = FakeClient([tool_response(("search", {"query": "x"})), text_response("no ids here")])
    assert not LookupAgent(late, server, max_steps=2).run("task").finished


def test_the_final_digest_marks_the_symbols_whose_source_was_read() -> None:
    server = server_with({"x": [hit("a"), hit("b", name="g")]})
    client = FakeClient(
        [tool_response(("search", {"query": "x"})), tool_response(("read_symbol", {"id": "a"})), text_response('["a"]')]
    )
    LookupAgent(client, server, max_steps=3).run("task")
    lines = client.calls[-1][1].content.splitlines()
    assert any(line.startswith("a ") and line.endswith("[read]") for line in lines)
    assert any(line.startswith("b ") and not line.endswith("[read]") for line in lines)

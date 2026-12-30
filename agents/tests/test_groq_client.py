import json
from collections.abc import Callable

import httpx
import pytest

from loupe_agents.llm.client import LLMError
from loupe_agents.llm.groq import GroqClient
from loupe_agents.llm.messages import Message, ToolCall, ToolSpec

OK_BODY = {
    "model": "test-model",
    "choices": [{"message": {"content": "hello"}}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 3},
}


def make_client(handler: Callable[[httpx.Request], httpx.Response], sleeps: list[float] | None = None) -> GroqClient:
    http = httpx.Client(transport=httpx.MockTransport(handler))
    record = sleeps if sleeps is not None else []
    return GroqClient("secret-key", "test-model", http=http, max_retries=2, sleep=record.append)


def test_request_shape_and_parsed_response() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=OK_BODY)

    tool = ToolSpec("lookup", "Find a symbol", {"type": "object", "properties": {}})
    response = make_client(handler).chat([Message("user", "hi")], [tool], max_tokens=50)

    sent = json.loads(seen[0].content)
    assert seen[0].headers["authorization"] == "Bearer secret-key"
    assert (sent["model"], sent["max_tokens"]) == ("test-model", 50)
    assert sent["tools"][0]["function"]["name"] == "lookup"
    assert response.message.content == "hello"
    assert response.usage.total_tokens == 15


def test_tool_calls_are_decoded_and_sent_back_in_wire_format() -> None:
    body = {
        "choices": [
            {
                "message": {
                    "content": None,
                    "tool_calls": [{"id": "c1", "function": {"name": "lookup", "arguments": '{"name": "fuse"}'}}],
                }
            }
        ]
    }
    requests: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return httpx.Response(200, json=body)

    client = make_client(handler)
    call = client.chat([Message("user", "find fuse")]).message.tool_calls[0]
    assert call == ToolCall("c1", "lookup", {"name": "fuse"})

    history = [Message("assistant", tool_calls=(call,)), Message("tool", "found", tool_call_id="c1")]
    client.chat(history)
    wire = requests[1]["messages"]
    assert isinstance(wire, list)
    assert wire[0]["tool_calls"][0]["function"]["arguments"] == '{"name": "fuse"}'
    assert wire[1] == {"role": "tool", "tool_call_id": "c1", "content": "found"}


def test_rate_limit_is_retried_using_retry_after() -> None:
    statuses = iter([429, 200])
    sleeps: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        status = next(statuses)
        return httpx.Response(status, json=OK_BODY, headers={"retry-after": "7"})

    assert make_client(handler, sleeps).chat([Message("user", "hi")]).message.content == "hello"
    assert sleeps == [7.0]


def test_gives_up_after_the_retry_limit() -> None:
    sleeps: list[float] = []
    client = make_client(lambda request: httpx.Response(503), sleeps)
    with pytest.raises(LLMError, match="503"):
        client.chat([Message("user", "hi")])
    assert len(sleeps) == 2


def test_client_errors_are_not_retried_and_never_leak_the_key() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(400, text="bad request")

    with pytest.raises(LLMError) as error:
        make_client(handler).chat([Message("user", "hi")])
    assert len(calls) == 1
    assert "secret-key" not in str(error.value)


def test_malformed_tool_arguments_are_reported_not_guessed() -> None:
    body = {"choices": [{"message": {"tool_calls": [{"id": "c", "function": {"name": "t", "arguments": "{oops"}}]}}]}
    with pytest.raises(LLMError, match="not valid JSON"):
        make_client(lambda request: httpx.Response(200, json=body)).chat([Message("user", "hi")])


def test_from_env_names_what_is_missing_without_printing_values() -> None:
    with pytest.raises(LLMError, match="GROQ_MODEL"):
        GroqClient.from_env({"GROQ_API_KEY": "secret-key"})
    with pytest.raises(LLMError, match="GROQ_API_KEY and GROQ_MODEL"):
        GroqClient.from_env({})
    assert isinstance(GroqClient.from_env({"GROQ_API_KEY": "k", "GROQ_MODEL": "m"}), GroqClient)


def test_a_200_with_a_non_json_body_is_an_llm_error() -> None:
    with pytest.raises(LLMError, match="not JSON"):
        make_client(lambda request: httpx.Response(200, text="<html>gateway</html>")).chat([Message("user", "hi")])


def test_network_failures_are_retried_then_reported() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    sleeps: list[float] = []
    with pytest.raises(LLMError, match="no response"):
        make_client(handler, sleeps).chat([Message("user", "hi")])
    assert sleeps == [1.0, 2.0]


def test_negative_retry_count_is_rejected() -> None:
    with pytest.raises(ValueError, match="negative"):
        GroqClient("k", "m", max_retries=-1)


def test_an_unknown_tool_400_becomes_a_tool_call_rejection_naming_the_tool() -> None:
    import json

    from loupe_agents.llm.client import ToolCallRejected

    body = {
        "error": {"code": "tool_use_failed", "failed_generation": json.dumps({"name": "open_file", "arguments": {}})}
    }
    client = make_client(lambda request: httpx.Response(400, json=body))
    with pytest.raises(ToolCallRejected) as caught:
        client.chat([Message("user", "hi")])
    assert caught.value.tool_name == "open_file"


def test_retries_are_reported_with_the_status_and_the_wait() -> None:
    seen: list[tuple[int, str, float]] = []
    replies = iter([httpx.Response(429, headers={"retry-after": "3"}), httpx.Response(200, json=OK_BODY)])
    client = GroqClient(
        "key",
        "m",
        http=httpx.Client(transport=httpx.MockTransport(lambda r: next(replies))),
        sleep=lambda s: None,
        on_retry=lambda attempt, status, wait: seen.append((attempt, status, wait)),
    )
    client.chat([Message("user", "hi")])
    assert seen == [(1, "429", 3.0)]


def test_reasoning_effort_is_sent_only_when_set() -> None:
    sent: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content))
        return httpx.Response(200, json=OK_BODY)

    http = httpx.Client(transport=httpx.MockTransport(handler))
    GroqClient("k", "m", http=http).chat([Message("user", "hi")])
    GroqClient.from_env({"GROQ_API_KEY": "k", "GROQ_MODEL": "m", "GROQ_REASONING_EFFORT": "low"}, http=http).chat(
        [Message("user", "hi")]
    )
    assert "reasoning_effort" not in sent[0] and sent[1]["reasoning_effort"] == "low"

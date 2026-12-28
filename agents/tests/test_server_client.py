import httpx
import pytest

from loupe_agents.context.server import LoupeServer, LoupeServerError

from .helpers import fake_server, hit


def test_search_parses_hits() -> None:
    hits = fake_server([hit("a", "core/x.py", "fuse")], {}).search("q")
    assert (hits[0].id, hits[0].file_path, hits[0].qualified_name) == ("a", "core/x.py", "fuse")


def test_server_errors_are_reported_with_the_path() -> None:
    server = LoupeServer("http://x", http=httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(404))))
    with pytest.raises(LoupeServerError, match="/get_symbol returned 404"):
        server.fetch("missing")


def test_unreachable_server_is_a_loupe_error() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    server = LoupeServer("http://x", http=httpx.Client(transport=httpx.MockTransport(refuse)))
    with pytest.raises(LoupeServerError, match="Could not reach"):
        server.search("q")


def test_wait_until_ready_gives_up_at_the_deadline() -> None:
    server = LoupeServer("http://x", http=httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(503))))
    now = [0.0]

    def tick(seconds: float) -> None:
        now[0] += seconds

    with pytest.raises(LoupeServerError, match="not ready after 3s"):
        server.wait_until_ready(3, sleep=tick, clock=lambda: now[0])

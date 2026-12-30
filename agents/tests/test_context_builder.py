from loupe_agents.context.builder import build_context

from .helpers import count_words, fake_server, hit

SMALL = {"source": "def f(): return 1", "already_resident": False}
BIG = {"source": " ".join(["word"] * 200), "already_resident": False}


def test_fetches_full_source_for_hits_that_fit() -> None:
    server = fake_server([hit("a"), hit("b", name="g")], {"a": SMALL, "b": SMALL})
    bundle = build_context("task", server, token_cap=500, count_tokens=count_words)
    assert bundle.full_symbol_ids == ("a", "b")
    assert "def f(): return 1" in bundle.text
    assert bundle.tokens == count_words(bundle.text)


def test_a_symbol_that_does_not_fit_is_listed_by_signature_only() -> None:
    server = fake_server([hit("a"), hit("big", "core/b.py", "huge")], {"a": SMALL, "big": BIG})
    bundle = build_context("task", server, token_cap=60, count_tokens=count_words)
    assert bundle.full_symbol_ids == ("a",)
    assert "Other matches:" in bundle.text and "def huge()" in bundle.text
    assert "core/b.py" in bundle.files
    assert bundle.tokens <= 60


def test_context_never_exceeds_the_cap_even_for_outlines() -> None:
    hits = [hit(str(n), name=f"function_{n}") for n in range(10)]
    server = fake_server(hits, {str(n): BIG for n in range(10)})
    assert build_context("task", server, token_cap=25, count_tokens=count_words).tokens <= 25


def test_an_outline_response_counts_as_context_but_not_as_full_source() -> None:
    outline = {"symbol_id": "c", "signature": "class Big", "children": [{"signature": "def method(self)"}]}
    bundle = build_context("task", fake_server([hit("c")], {"c": outline}), 500, count_words)
    assert bundle.full_symbol_ids == ()
    assert "def method(self)" in bundle.text


def test_after_a_budget_denial_no_more_symbols_are_fetched() -> None:
    denied = {"status": "denied", "reason": "session_budget_exhausted", "suggestion": "use compact"}
    fetched_ids: list[str] = []
    server = fake_server([hit("a"), hit("b", name="g")], {"a": denied, "b": SMALL})
    original = server.fetch

    def recording_fetch(symbol_id: str):  # type: ignore[no-untyped-def]
        fetched_ids.append(symbol_id)
        return original(symbol_id)

    server.fetch = recording_fetch  # type: ignore[method-assign]
    bundle = build_context("task", server, 500, count_words)
    assert fetched_ids == ["a"]
    assert bundle.full_symbol_ids == ()
    assert "def g()" in bundle.text

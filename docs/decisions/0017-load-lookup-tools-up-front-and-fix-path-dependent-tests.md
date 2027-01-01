# 0017: Load the two lookup tools up front; make fixture ids independent of the checkout path

**Status:** approved by the owner on 2027-01-01 ("whatever justification you have, document
it"). Built and verified the same day.

## Part 1: `alwaysLoad` on `search_symbols` and `get_symbol`

**Evidence.** In decision 0016 the Loupe runs cost 40-100% more than the run without
Loupe (9 turns without, 13 and 18 with). Claude Code defers MCP tools by default, so the
first Loupe call is preceded by a `ToolSearch` turn that loads the tool. I measured the
other suspect, the tool definitions themselves: all 10 tools are 3,694 tokens together;
the two lookup tools are 413 (`search_symbols`) and 279 (`get_symbol`), under 700 in total.
That is small beside the turns: each extra turn re-reads a context of tens of thousands of
cached tokens (cache reads were 544k and 832k tokens in the Loupe runs against 316k).

**Decision.** The server marks only `search_symbols` and `get_symbol` with
`_meta["anthropic/alwaysLoad"] = true`, which Claude Code honors by loading them at
session start. The other eight tools stay deferred, so the up-front cost is about 700
tokens, not 3.7k.

**Verification.** Tests assert the two tools carry the hint and the rest do not (mcp_server
tests). One real probe with Claude Code (0.23 USD): with the hint it called
`search_symbols` directly, with no `ToolSearch` turn (3 turns), where the earlier runs had
one. This shows the turn is gone, not that total cost is lower; that needs a rerun of 0016
and is not claimed.

**Trade-offs.** 700 extra tokens in every request of every session that connects to
Loupe, used or not (cached after the first request, so about a tenth of the price), against
one model turn saved only in sessions that use it. It pays off when Loupe is used; it is a
small tax when it is not. Relies on a Claude Code feature (`alwaysLoad`) that other MCP
clients ignore harmlessly.

**Not done:** steering the agent to read only a function's lines (`Read` with an offset and
limit) after a search. Edits still need a read first, and the whole-file reads in 0016 are
the other large cost. Testing a CLAUDE.md tip for that would cost real usage; left as an
option.

## Part 2: fixture symbol ids no longer depend on where the repo is checked out

**Evidence.** In run L2 of decision 0016, `test_fused_recall_at_3_beats_or_matches_either_signal_alone`
failed on the unmodified code when the repository sat at that run's path, and passed at
other paths. Symbol ids are a hash of the file path, and ties in fusion break by id, so
absolute fixture paths made the test's result depend on the checkout directory. It has
passed in CI and locally only because those paths happened to work.

**Decision.** Tests parse the phase-1 fixtures with paths relative to the fixtures folder
(`core/tests/conftest.py`), and `test_fusion.py` uses that shared fixture instead of its own
absolute-path copy. Other tests that parse with absolute paths are unchanged; they do not
fail at any path tried, but the same risk exists wherever ranking ties decide an assertion.

**Verification.** The test fails at the old failing path before the change and passes after;
the full core suite passes (365).

**What it does not fix.** The underlying sensitivity is real: on a 9-query fixture, a single
tie can move fused recall@3 below either signal alone. The test is honest about that; it
should not be weakened. A larger labeled set would make it robust.

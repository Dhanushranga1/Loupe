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

## Rerun of decision 0016 with the hint (rule written before the runs)

Same task, prompt, tree (`86b62bb`), permissions, budget cap and scoring as 0016; the
server now carries the `alwaysLoad` hint. Three fresh runs: `W2` without Loupe, `L3` and
`L4` with Loupe. Existing tests are judged after removing the path effect from part 2 only
in the sense that the test fixture fix is in the server tree, not in the served copy, so a
failing `test_fused_recall...` at a run's path is reported as the known path effect and
not counted against the run.
- **Rule (same as 0016):** Loupe passes if both `L` runs pass the hidden test and their mean
  cost is at most 70% of the mean cost without Loupe. The without-Loupe cost used is the
  mean of `W1` (0016) and `W2`, since one run is too noisy.
- **Also reported, not part of the rule:** turns, whether a `ToolSearch` turn occurred,
  and Loupe calls.
- Run once; no changes afterwards to improve the result.

### Result of the rerun (2027-01-01)

Raw rows: `benchmarks/results/20270101-end-to-end-search-task-with-hint-official.json`.

| Run | Hidden test | Cost (USD) | Turns | Loupe calls | ToolSearch turn |
|---|---|---|---|---|---|
| W2 without Loupe | pass | 0.609 | 20 | 0 | n/a |
| L3 with Loupe + hint | pass | 0.531 | 13 | 2 | none |
| L4 with Loupe + hint | pass | 0.568 | 15 | 3 | none |

All existing tests passed in all three runs.

**Verdict by the rule: FAIL.** Without-Loupe cost is the mean of `W1` ($0.310) and `W2`
($0.609), $0.460. The Loupe runs' mean, $0.550, is 120% of that, not at most 70%.

All six runs of this task so far:

| | Cost range | Turns |
|---|---|---|
| Without Loupe (W1, W2) | $0.31 to $0.61 | 9 and 20 |
| With Loupe, no hint (L1, L2) | $0.44 to $0.62 | 13 and 18 |
| With Loupe + hint (L3, L4) | $0.53 to $0.57 | 13 and 15 |

What this shows:
- **The hint did what it was meant to:** no `ToolSearch` turn in either run; the agent
  called `search_symbols` directly.
- **It did not make Loupe cheaper than not using it.** With or without the hint, Loupe
  runs took 13 to 18 turns and cost $0.44 to $0.62.
- **The baseline is very noisy.** The same prompt without Loupe cost $0.31 in 9 turns once
  and $0.61 in 20 turns once, a factor of two. So the earlier "171%" (0016) overstated the
  gap: against the mean of both baseline runs, Loupe is about 120%, and with two runs per
  arm the difference is not distinguishable from noise.
- **Loupe runs were more consistent** (13 to 18 turns) and never had the cheap 9-turn
  path; plain Grep and Read sometimes got lucky and sometimes wandered.
- **Each Loupe run still read the file** (Read 1 to 2) before editing, as Claude Code
  requires, and often grepped for callers as well.

Conclusion: on a small single-file edit Loupe is not cheaper and may be slightly dearer,
but the evidence (six runs, one task) cannot separate a small difference from noise.
Making a difference needs a task where exploration dominates the cost; that is the
exploration test (checklist P3).

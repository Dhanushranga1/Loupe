# 0016: End-to-end test on a task that needs search (written before the runs)

**Status:** requested by the owner on 2027-01-01 ("a task where it uses Loupe"); same budget
style as 0015: three runs.

**Context:** In decision 0015 the agent never called Loupe because one Grep found the code.
This task is chosen so that the words in the request do not name the code.

**Setup:** as in 0015 (copies from `git archive 86b62bb`, headless Claude Code, same model,
`--strict-mcp-config`, 3 USD cap per run, runs `W1` without Loupe, `L1` and `L2` with
Loupe plus the sentence "Loupe's MCP tools are available; use them to find code instead of
reading whole files."). Differences: the task, the tests, and the Bash permission (the
core virtual environment's Python).
- Prompt, word for word: "Let whoever calls the step that combines keyword search
  results with meaning-based search results make the keyword side count more: add an
  optional `lexical_weight` (default 1.0), so that at 2.0 a keyword rank counts double.
  Run the existing tests that cover what you changed, with
  `HF_HUB_OFFLINE=1 PYTHONPATH=core <core python> -m pytest <paths> -q -p no:cacheprovider`
  from the repository root."
- The function is `fuse` in `core/loupe_core/retrieval/fusion.py`; the words "fuse",
  "fusion" and "rank fusion" are not in the prompt.
- Hidden test (outside the copies until the run ends): `fuse` with one keyword-only and one
  semantic-only candidate; the default and `lexical_weight=1.0` give the same order, and
  `lexical_weight=2.0` puts the keyword candidate first. Checked beforehand: it fails on the
  unchanged code and passes with a reference change, together with `test_fusion.py`.
- Existing tests: `core/tests/test_fusion.py` and `core/tests/test_scope.py` must still pass.

**Measured:** as in 0015, plus which Loupe tools were called and in what order.

**Rule, fixed now:** Loupe is "used" in a run if it made at least one Loupe call. Loupe
passes if both `L` runs pass the hidden test and the existing tests and the mean `L` cost
is at most 70% of `W1`'s. If `W1` fails, the cost comparison is void. Run once each.

**Caveats:** one task, one repository, one baseline run; about 30% cost noise between
identical runs was seen in 0015, so a saving under that cannot be shown. The prompt names
behavior, not code, which is friendlier than no hint but more honest than naming the file.

## Update: result (2027-01-01)

Run once each as written. Raw rows: `benchmarks/results/20270101-end-to-end-search-task-official.json`.

| Run | Hidden test | Existing tests | Cost (USD) | Turns | Loupe calls | Other calls |
|---|---|---|---|---|---|---|
| W1 without Loupe | pass | pass | 0.310 | 9 | 0 | Grep 1, Read 1, Edit 4, Bash 1 |
| L1 with Loupe | pass | pass | 0.441 | 13 | 1 (`search_symbols`) | ToolSearch 1, Read 2, Edit 5, Grep 1, Bash 1 |
| L2 with Loupe | pass | fail* | 0.622 | 18 | 2 (`search_symbols`, `get_symbol`) | ToolSearch 1, Grep 2, Read 1, Edit 5, Bash 5 |

**Verdict by the rule: FAIL.** Loupe was used (1 and 2 calls), but the mean cost of the Loupe
runs, $0.531, is 171% of the run without it, not at most 70%. The L2 existing-test failure
alone also fails the rule, but see the note.

*Note on L2: its change is correct (the hidden test and the change match the reference).
The one failing existing test, `test_fused_recall_at_3_beats_or_matches_either_signal_alone`,
fails on the **unmodified** code too when the repository sits at that run's directory path.
Symbol ids depend on the path, and ties are broken by id, so the test's outcome depends on
where the repo is checked out. That is a latent bug in the existing test suite, found by
this run, and is on the checklist.

What the runs show:
- **Loupe worked as a locator.** Both times the agent searched in code words ("rank
  fusion combine BM25 and embedding results") and got the right function first.
- **It did not save anything, because the task was an edit.** The agent still read the
  whole file afterwards: Claude Code's Edit tool needs the file to have been read first, so
  an exact symbol cannot replace the read when the goal is to change code.
- **It added steps.** Loupe's tools are loaded on demand, which costs a ToolSearch turn,
  and the agent then also grepped for callers. Turns went from 9 to 13 and 18.
- **The task was still too easy without Loupe:** one Grep found `fusion.py` although the
  prompt never named it. Plain words were enough for Grep.
- **Noise:** runs that behave alike differed by about 30% in cost in 0015; the gap here
  (40% to 100%) is larger but from three runs, so it is suggestive, not proven.

What this suggests, not proves: for small, single-file edits in a repo this size, Claude
Code with Grep and Read is cheaper than with Loupe. Loupe's case, if it has one, is in
tasks where the reading is large and exploratory (understanding across many files), not in
locating one function to edit. The next test, if wanted, is an exploration task ("explain
how X works across the codebase") scored on answer quality and tokens.

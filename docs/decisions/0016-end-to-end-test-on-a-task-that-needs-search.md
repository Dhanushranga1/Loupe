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

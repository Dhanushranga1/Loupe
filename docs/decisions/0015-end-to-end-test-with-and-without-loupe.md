# 0015: Does Claude Code do better with Loupe? A three-run test (written before the runs)

**Status:** approved by the owner on 2027-01-01 with a budget of 2 to 3 runs.

**Context:** Every test so far measures context quality, not whether an agent finishes a
real task with less effort (docs/PURPOSE.md). This is the first end-to-end test. With three
runs it is a smoke test, not a statistical result, and is reported as one.

**Setup:**
- Task, given word for word as the prompt: "When the lookup agent shows the model a long
  function that had to be cut off, say how many characters were left out instead of just
  '(truncated)'. Run the existing agents tests when you are done."
- Two identical copies of the repository made with `git archive` at commit `86b62bb`.
  Both runs start from the same files, in a new copy each.
- Headless Claude Code, same model, same settings, `--strict-mcp-config`, one budget cap
  of 3 USD per run, edits and a fixed list of commands allowed.
- Runs: `W1` without Loupe (empty MCP config). `L1`, `L2` with Loupe: its MCP server
  serving that copy, plus one added sentence in the prompt ("Loupe's MCP tools are
  available; use them to find code instead of reading whole files."). So the claim tested
  is "Loupe with a one-line instruction", not "Loupe with no mention".
- A hidden test, kept outside the copies until the run ends: a `read_symbol` result for a
  3,000-character source must contain 1400 and start with the first 1,600 characters, a
  short source must come back unchanged, and the existing agents tests must pass.

**Measured per run:** hidden test pass or fail, total cost in USD, input plus cache plus
output tokens, number of turns, number of calls to Loupe tools (from the event stream).

**Rule, fixed now:** Loupe passes if both `L1` and `L2` pass the hidden test and the mean
cost of `L1` and `L2` is at most 70% of `W1`'s cost. If an `L` run makes zero Loupe calls
that is reported separately as "not used", and the run still counts in the rule.
Run once each; no reruns to improve the result. If `W1` fails the hidden test the
cost comparison is void and reported as such.

**Caveats, stated in advance:** one task, one repository, one run without Loupe, so
run-to-run noise (often large for agents) cannot be separated from the effect. Cost
includes Loupe's tool descriptions in the prompt, which is a real cost of using it. The
task is small and touches one function, which favors plain grep. A pass would not prove
Loupe helps on large tasks; a fail would not prove it does not.

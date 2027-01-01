# 0020: Exploration test with and without Loupe (written before the runs)

**Status:** approved by the owner on 2027-01-01 ("continue with these testings and document
all the results"). Four runs, one per cell, about 2 to 4 USD in total; a repeat needs a new
go-ahead.

**Context:** Decisions 0015-0017 tested small edits, where one Grep finds the code and Claude
Code must read the file anyway; Loupe showed no saving. Loupe's case, if it has one, is
reading across many files to understand something. This is the first test of that case.

**Setup.** Same as 0015/0016: copies of the repository from `git archive 86b62bb`, headless
Claude Code, same model and settings, `--strict-mcp-config`, 3 USD cap per run. Read-only:
`Read`, `Grep`, `Glob` (plus Loupe's tools in the Loupe runs); no edits, no shell. The
Loupe runs add the sentence "Loupe's MCP tools are available; use them to find code instead
of reading whole files." and use the server with the `alwaysLoad` hint (0017).
- **Task A, word for word:** "Explain, step by step, how a search query becomes the ranked
  list of symbols that the search tool returns. Name the module and function for each step,
  in order. Answer in under 400 words."
- **Task B, word for word:** "Explain what happens, step by step, when a tool call asks for a
  symbol's source and the session's token budget is involved: how its cost is worked out, how
  it is charged, what gets dropped, and what the caller sees when the budget runs out. Name
  the module and function for each step. Answer in under 400 words."
- Runs: `A-W`, `A-L`, `B-W`, `B-L` (W without Loupe, L with).

**Scoring (automatic, rubric written from the code before any run).** An item counts if the
answer contains one of its terms (case-insensitive):
| Task | Item | Terms |
|---|---|---|
| A | entry point | `search_symbols_impl` |
| A | keyword search | `LexicalIndex`, `lexical` |
| A | embedding search | `SemanticIndex`, `semantic` |
| A | fusion | `fuse`, `fusion`, `reciprocal rank` |
| A | centrality | `pagerank` |
| A | reranking | `rerank` |
| A | diversity | `mmr_select`, `mmr` |
| A | order | first mention of fusion before reranking before MMR |
| B | entry point | `get_symbol_impl` |
| B | cost estimate | `symbol_extraction_cost`, `estimate_tokens` |
| B | charging | `request_symbols`, `knapsack` |
| B | dropping | `EvictionCache`, `eviction`, `evict` |
| B | refusal | `DeniedResponse`, `session_budget_exhausted`, `exceeds_hard_ceiling` |
| B | big symbols | `decompos`, `outline` |
8 items for A, 6 for B. Also measured: identifiers in backticks that appear nowhere in the
tree's source (a count of invented names), cost in USD, turns, Loupe calls.
A keyword rubric rewards naming things, not explaining them well; the invented-name count
is the check against rewarding bluff. Answers are also saved in full for a human read.

**Rule, fixed now.** For each task, Loupe is:
- **a win** if its rubric score is at least the no-Loupe score, its invented names are no
  more than without Loupe, and its cost is at most 70% of the no-Loupe cost;
- **no worse** if the score and invented names are as above and the cost is at most 100%;
- **worse** otherwise.
The test counts as supporting Loupe only if both tasks are wins. Run once; no reruns to
improve the result.

**Caveats.** Four runs cannot separate effects under about 30% from noise (0015-0017 saw a
factor of two between identical runs). Two tasks, one repository. The rubric is mine and
the tasks were written by the person who knows the code. A null or negative result would
say Loupe does not help even here, for this agent and this repository; a positive one would
be a hint to repeat with more runs, not a proof.

**Setup correction, made before any valid result (2027-01-01).** The first run (`A-W`,
$0.36) was discarded: the repository's own stop hook (`.claude/settings`) ran inside the
copy, failed because the copy is not a git repository, and the agent's final message
reported the hook failure instead of answering the question. The runner now deletes the
copy's `.claude/` folder, so no project hooks run, in all four runs alike. Nothing else in
the design or the rule changed. Note: the edit-task runs of 0015-0017 had the same hooks
active in every run, with and without Loupe, and scored tests rather than final messages,
so their results are not affected.

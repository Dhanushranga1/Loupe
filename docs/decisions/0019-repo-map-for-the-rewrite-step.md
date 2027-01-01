# 0019: A compact repository map for the rewrite step (proposal, written before any code)

**Status:** approved by the owner on 2027-01-01 ("the compact map is quite important, go
ahead"). The pass rule is fixed before the run.

**Context:** Decision 0018 showed query rewriting is the part of the pipeline that pays:
10 of 12 targets against 7 for file expansion. Its two misses were both queries that
drifted from the code's vocabulary ("endpoint input schema" for `extract_route_contracts`;
"type hints usage" for `compute_convention_facts`). The model writes queries without ever
seeing which names exist in the repository.

**Decision.**
1. **The map.** A plain-text list built from the server's own symbol listing
   (`list_symbols`, compact, glob `*.py`), with no model call. One line per source file:
   `path: name name name`. Rules, all fixed here:
   - Test files are left out (a path component `tests`, a file name starting `test_`, or
     `conftest.py`).
   - Names are the file's public top-level functions and classes (no dot in the qualified
     name, no leading underscore), in source order, at most K per file.
   - K starts at 6 and is lowered until the whole map is at most 2,500 tokens (same token
     counter as the rest of the run). If K = 1 is still too large, files are cut from the
     end of the sorted path list. Files are sorted by path.
2. **The strategy `loupe_mapped`.** Exactly `loupe_rewrite` with interleave merge
   (decision 0018), except the rewrite call also receives the map and one added sentence:
   "These are the files of the repository and their main names. Use names that appear here
   when the task matches them." Same model, same prompt otherwise, 3 queries, same expansion
   (6 source files) and 20,000-token cap. The map's tokens are counted as model tokens of
   every task (it is built once per repository in practice, so this is conservative).
3. **New, unseen tasks** (plain words, none used in 0013 or 0018; a target is found only if
   `def <name>` is in the context text):
   | # | Task | Target |
   |---|---|---|
   | 1 | Flag classes that do too many things | `check_god_object` |
   | 2 | Rank symbols by how many others depend on them | `compute_pagerank` |
   | 3 | Catch slow synchronous calls inside async endpoints | `check_blocking_calls_in_async` |
   | 4 | Read the columns of a database model from its code | `extract_model_fields` |
   | 5 | Summarize the big pieces of the system for the project instructions | `compute_architecture_overview` |
   | 6 | Learn how docstrings are usually written here | `mine_docstrings` |
   | 7 | Split identifiers like camelCase and snake_case into separate search words | `tokenize` |
   | 8 | Check whether the retrieved code contains the code that was actually changed | `chunk_containment` |
   | 9 | Decide what text represents a symbol when turning it into an embedding | `embed_text_for_symbol` |
   | 10 | Search using an imagined answer instead of the question | `hyde_search` |
   | 11 | Compare an API's contract before and after a change | `diff_contracts` |
   | 12 | List risky code that has no tests | `find_untested_high_impact_symbols` |
   Run on the tree of the commit that contains only this file.
4. **Strategies:** `whole_files`, `grep_defs`, `loupe`, `loupe_files`, `loupe_rewrite`
   (interleave, no map), `loupe_mapped`.
5. **Rule, fixed now.** `loupe_mapped` passes only if all hold:
   - targets found at least 2 more than `loupe_rewrite`;
   - targets found at least as many as `loupe_files`;
   - tokens, model tokens and map included, at most 70% of each baseline's;
   - targets found at least 80% of each baseline's count.
   Run once; the result is recorded whatever it is; nothing is tuned afterwards.

**Why this and not more.** Giving the model the real vocabulary is the smallest change that
targets the observed failure. It is not a retrieval change and adds no tool. The map is also
what Claude Code could read as an MCP resource later (an approval-gated change, not made here).

**Caveats.** Names in source order can miss the target in a file with many functions (the
cap forces this); the file paths alone carry much of the vocabulary. 12 tasks, one
repository, wording by the person who knows the code. The map costs up to 2,500 tokens per
task; if it lifts recall only slightly it may not be worth that.

## Update: result (2027-01-01)

Run once on the tree at `9d783ac`, as written. The map was 2,486 tokens (111 files). Output:
`benchmarks/results/*-practical-tasks-0019-official.{md,json}`.

| Strategy | Mean tokens | Targets found (of 12) |
|---|---|---|
| whole_files | 42,431 | 1 |
| grep_defs | 31,460 | 0 |
| loupe (single shot) | 2,033 | 9 |
| loupe_files | 10,538 | 10 |
| loupe_rewrite (no map) | 8,414 | 9 |
| loupe_mapped | 13,158 | 9 |

**Verdict by the rule: FAIL.** `loupe_mapped` found 9, the same as `loupe_rewrite` (needed
2 more) and one fewer than `loupe_files`. It also cost about 4,700 tokens more than
`loupe_rewrite`, almost all of it the map. The design was not changed afterwards.

**What happened, task by task.** The map changed four outcomes: two gains and two losses.
- Gained: "rank symbols by how many others depend on them" (plain queries stayed in the
  task's own words; mapped ones named `compute_pagerank`) and "search using an imagined
  answer" (plain queries drifted to "mock search result").
- Lost: "summarize the big pieces of the system" (plain: "architecture overview"; mapped:
  "graph builder", "retrieval semantic", names from the map that pointed at the wrong
  files) and "check whether the retrieved code contains the code that was changed" (mapped
  picked `diff_hunks_between_commits` from the map). So grounding in real names helps when the
  task matches a name in the map and misleads when the model grabs a nearby name.
- Unchanged miss: "list risky code that has no tests" (all strategies).

**What this set shows about the whole approach.** This set was easier: a single search alone
found 9 of 12 at 2,033 tokens, so there was little room for anything to help. Across the
three task sets run so far (37 targets), single search found 20, file expansion 25, rewriting
28; the baselines found 0 to 1. Differences between rewrite variants (merge, map) have all
been within two targets of each other in either direction, which twelve tasks cannot
separate from noise.

**Conclusion.** The map is not adopted. Rewriting queries is the one change that has paid
in two of three sets and is cheap (about 8-10k tokens including the model call); merge
variants and the map add cost or complexity without a shown gain. Further tuning of this
agent-side pipeline on twelve-task sets would mostly measure noise. The remaining gain is
more likely in evaluating outcomes (does the agent finish the task correctly with this
context) than in finding one more target per set.

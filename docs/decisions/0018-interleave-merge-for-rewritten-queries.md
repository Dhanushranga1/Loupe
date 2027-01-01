# 0018: Interleave merge for rewritten queries (proposal, written before any code)

**Status:** approved by the owner on 2027-01-01 ("fix the merge step, even if the savings
are less"). The pass rule below is fixed before the run.

**Context:** Decision 0013 found that merging the results of several rewritten queries
with reciprocal rank fusion (RRF) cut a well-ranked symbol: for "dead code" the server
ranked `find_dead_code` second, but the other two queries returned overlapping noise and
RRF rewards showing up in several lists over ranking high in one. The rewrite strategy
then found 9 of 13 targets against 8 for plain file expansion, too small a gain to justify
its model call.

**Decision.**
1. **The fix.** Replace the merge with a round-robin interleave: take rank 1 of each
   query's list (in query order), then rank 2 of each, and so on, skipping symbols already
   taken, until 10 symbols are chosen. Every query is guaranteed its best hits; nothing is
   decided by agreement between queries. Everything else stays as in `loupe_rewrite`:
   same model, same prompt, same 3 queries, 6 source files of siblings, 20,000-token cap.
   New strategy name: `loupe_interleave`.
2. **Fair comparison.** For each task the queries are written once, and both
   `loupe_rewrite` (RRF) and `loupe_interleave` are built from those same queries.
   Each is charged the model tokens of the one rewrite call.
3. **New, unseen tasks** (all in plain words, targets fixed now, none used in 0013).
   A target is found only if `def <name>` is in the context text.
   | # | Task | Target |
   |---|---|---|
   | 1 | Warn when an endpoint does not declare what it returns | `check_missing_response_model` |
   | 2 | Group related symbols into modules automatically | `compute_clusters` |
   | 3 | Make the importance score depend on the current question instead of the whole repo | `compute_personalized_pagerank` |
   | 4 | Learn how this project usually handles errors | `mine_error_handling` |
   | 5 | Decide whether a decorated function is a web endpoint | `looks_like_http_route` |
   | 6 | Split historical tasks into older ones for training and newer ones for testing | `temporal_split` |
   | 7 | Work out which symbols belong to the area the user is working in | `resolve_scope_membership` |
   | 8 | Give every symbol a stable unique identifier | `compute_symbol_id` |
   | 9 | Turn user ratings into a training label for the ranker | `resolve_training_label` |
   | 10 | Record what each API endpoint accepts and returns | `extract_route_contracts` |
   | 11 | Pull out facts about how this codebase is written, for the project instructions file | `compute_convention_facts` |
   | 12 | Measure how much two groups of symbols overlap | `jaccard_similarity` |
   12 targets. Run on the tree of the commit that contains only this file (so neither the
   implementation nor the task list can leak into retrieval).
4. **Strategies:** `whole_files`, `grep_defs`, `loupe` (single shot, cap 3000),
   `loupe_files`, `loupe_rewrite` (RRF), `loupe_interleave`.
5. **Rule, fixed now.** `loupe_interleave` passes only if all hold:
   - targets found at least 2 more than `loupe_rewrite` (the merge change must matter);
   - targets found at least as many as `loupe_files` (the model call must not hurt);
   - tokens, model tokens included, at most 70% of each baseline's (`whole_files`, `grep_defs`);
   - targets found at least 80% of each baseline's count.
   Run once. The result is recorded whatever it is; the design is not tuned afterwards.

**Why interleave, and what else was considered.** A weighted RRF (counting the first query
double) still lets noise shared between lists win. Taking the top k of each query then
filling by RRF adds a parameter to tune. Round-robin has none and guarantees exactly the
property that failed. It does spend more of the 10 slots on weaker queries; with file
expansion and a 20,000-token cap the extra hits are cheap.

**Caveats.** 12 tasks, one repository, wording by the person who knows the code. The merge
fix cannot help when no query finds the target at all (several misses in 0013 were that),
so a small gain is the expected outcome; a large one would be a surprise.

## Update: result (2027-01-01)

Run once on the tree at `7a56014`, as written. Output:
`benchmarks/results/*-practical-tasks-0018-official.{md,json}`.

| Strategy | Mean tokens | Targets found (of 12) |
|---|---|---|
| whole_files | 42,685 | 0 |
| grep_defs | 33,524 | 0 |
| loupe (single shot) | 2,474 | 6 |
| loupe_files | 12,572 | 7 |
| loupe_rewrite (RRF merge) | 10,052 | 10 |
| loupe_interleave | 9,328 | 10 |

**Verdict by the rule: FAIL.** `loupe_interleave` found 10, the same as `loupe_rewrite`; the
rule required 2 more. The design was not changed afterwards.

**What happened.** On every one of the 12 tasks the two merges found the same targets.
The failure RRF showed in decision 0013 (a well-ranked hit pushed out by noise shared
between queries) did not occur on these tasks, so the fix had nothing to fix. It is sound
as designed (unit tests reproduce the 0013 case), and it used 7% fewer tokens, but this
run gives no evidence that it finds more.

**What the run does show, about rewriting itself.** Rewriting the task into code-word
queries found 3 more targets than plain file expansion (10 against 7) and 4 more than a
single search (6), for about 1,000 fewer tokens than file expansion. In decision 0013 the
gain over file expansion was 1 (9 against 8). Across both sets (25 targets) rewriting
found 19, file expansion 15, single search 11, both baselines 0.

**Where it still fails.** Two tasks were missed by every strategy. In both the model's
queries drifted away from the code's vocabulary: "Record what each API endpoint accepts and
returns" became "endpoint input schema", "request parameters documentation" (the function
is `extract_route_contracts`); "facts about how this codebase is written" became "type hints
usage", "unit test coverage" (the function is `compute_convention_facts`). The model never
saw the code's vocabulary; it guessed it.

**Next (needs its own decision and new tasks):** give the rewrite step a compact map of the
repository (module and file names plus the most central symbol names, a few hundred to
about two thousand tokens) so its queries use words that exist in the index. That targets
the observed failure, is the standard context-engineering move (ground the model in real
names before it searches), and costs a small fixed number of tokens per task.

**Scope note.** These strategies live in the agents package. Claude Code does its own query
writing and calls the server's `search_symbols`; nothing here changes what Claude Code
receives. A repo map would also help Claude Code if exposed as an MCP resource, which is a
separate, approval-gated change.

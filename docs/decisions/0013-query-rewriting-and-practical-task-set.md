# 0013: Query rewriting, tested on hand-written tasks (proposal, written before any code)

**Status:** approved and run once (result below).

**Context:** A practical check (progress checklist, 2026-12-30) showed Loupe finds the
right code when a task uses the code's own words, and finds nothing when the task is in
plain words, even though a short keyword query ("eviction cache decay") ranks the right
file in the top 3. The lookup agent did not recover from this in six steps. Commit
messages, the current benchmark's tasks, are not how people ask for work.
**Decision (proposed):**

1. **Change.** A rewrite step before the first search: one model call turns the task
   into at most 3 short keyword queries (identifiers and domain terms, no sentences).
   Each query is searched (top 10); results are merged by reciprocal rank fusion
   (k=60) and fed to the existing `build_from_hits` with file expansion of 6 source
   files, cap 20,000. Prompt, merge rule and numbers are fixed here. Model tokens count
   against the strategy. New strategy name: `loupe_rewrite`. Nothing else changes.
2. **Development set (already seen, used only to write the rewrite prompt):** the four
   tasks in the progress checklist. They are not scored again.
3. **Evaluation set (written now, unseen by any strategy).** Target = the function whose
   full source must appear in the context. A target is found only if `def <name>`
   (or `class <name>`) appears in the context text; an outline line does not count.
   | # | Task | Target |
   |---|---|---|
   | 1 | Stop the diversity step from throwing away near-duplicate results so aggressively | `mmr_select` |
   | 2 | Re-order the final results with a different scoring model after the first ranking | `rerank` |
   | 3 | Make the estimate of how many tokens a piece of text costs more cautious | `estimate_tokens` |
   | 4 | Choose which symbols fit in the budget when the quick greedy choice is poor | `knapsack_greedy` |
   | 5 | Handle a question that names a function differently from a vague question | `detect_symbol_reference`, `classify_intent` |
   | 6 | Treat recently changed code as more important in the ranking | `compute_churn_scores` |
   | 7 | Report unused functions in the repo | `find_dead_code` |
   | 8 | Skip files the user asked not to be indexed | `load_loupeignore_patterns` |
   | 9 | Record how long each tool call took | `log_tool_call` |
   | 10 | Decide whether to use the GPU for the embedding model | `detect_gpu` |
   | 11 | Find copy-pasted code | `find_duplicates` |
   | 12 | Read the repository settings, falling back to the user-wide ones | `load_config` |
   13 targets. Run on the repository at the commit that contains this file.
4. **Strategies compared:** `whole_files` (existing word-count baseline), `grep_defs`
   (a smarter baseline: top 5 files ranked by task words found in file paths and in
   `def`/`class` lines, read whole), `loupe` (single shot, cap 3000), `loupe_files`
   (existing), `loupe_rewrite` (new).
5. **Rule, fixed before the run.** `loupe_rewrite` passes if all hold:
   - tokens (including model tokens) at most 70% of each of the two baselines;
   - targets found at least 80% of each baseline's count;
   - at least 3 more targets found than `loupe_files` (otherwise the rewrite step
     is not earning its model call).
   The rule in `measure/metrics.py` is untouched; this is an additional rule for this
   task set. Run once. The result is recorded here whatever it is; the prompt is not
   adjusted afterwards, and a different design needs a new decision and new tasks.
6. **Not done:** no change to server retrieval, ranking or the lookup agent.

**Why:** It targets the one failure observed, in the cheapest place. Writing the tasks
and the rule first, with a stricter baseline, keeps the result honest.
**Caveats:** 12 tasks, one repository, targets chosen by one person; wording written by
the same person who knows the code, so the tasks are friendlier than real use. A pass
is evidence, not proof.

**Files (if approved):** `agents/loupe_agents/context/rewrite.py` (prompt, parse, merge),
`context/grep_baseline.py`, a task-set file `agents/loupe_agents/measure/practical_tasks.py`,
a runner option `--practical`, tests with `FakeClient`.

## Update: result (2026-12-30)

Run once on the tree at `ce995f9`, which has neither the implementation nor the task
file, so neither could leak into retrieval or the baselines. Output:
`benchmarks/results/*-practical-tasks-official.{md,json}`.

| Strategy | Mean tokens | Targets found (of 13) |
|---|---|---|
| whole_files | 43,831 | 0 |
| grep_defs | 29,119 | 0 |
| loupe (single shot) | 2,246 | 5 |
| loupe_files | 9,562 | 8 |
| loupe_rewrite | 9,941 | 9 |

**Verdict by the rule written above: FAIL.** `loupe_rewrite` found 1 more target than
`loupe_files`; the rule required 3. Tokens and recall against both baselines were met
(34% and 23% of their tokens). The prompt was not changed afterwards.

What the numbers say:
- The rewrite step is not worth its model call as designed: +1 target for about 380
  extra tokens. The only gain was `load_config`.
- Loupe (any variant) is far ahead of both baselines here, but both baselines found
  nothing: they rank files by word counts and pick test files, whose names echo the task.
  They are weak opponents, so this says little about a competent human or agent using grep.
- Four targets were found by no strategy: `classify_intent`/`detect_symbol_reference`,
  `compute_churn_scores`, `find_dead_code`.

Exploratory, after seeing the results (not part of the verdict):
- The model's queries were reasonable ("dead code", "unreferenced function"). For
  "dead code" the server ranks `find_dead_code` second, yet the merged context lacked
  its source. So at least one miss is lost after retrieval (merging, expansion or the
  token cap), not in the query. Not yet diagnosed.
- A shared session was ruled out: the single-shot results are identical with a fresh
  session per task (5 of 13).
- Other misses: "recently modified functions" and "function naming mismatch" do not
  surface the target at all, so wording still matters there.

Diagnosis (exploratory, same day): for `find_dead_code` the three queries each return
10 hits. "dead code" ranks it 2nd, but the other two queries return noise that overlaps
across lists (`rerank`, `align_clusters`, `_resolve_scope` appear in two or three lists).
Reciprocal rank fusion rewards appearing in several lists over ranking high in one, so
the merged top 10 contains none of "dead code"'s top hits except `dead_code_repo`, and
`find_dead_code` is cut. Expansion and the token cap are not at fault: the symbol was
never in the merged list. The merge rule is the flaw, not the queries.

Next (needs a new decision and new, unseen tasks): replace RRF with an interleave that
guarantees each query its best few hits (for example the top 4 of each, then fill by
fusion score). This is a hypothesis from one example, not a result.

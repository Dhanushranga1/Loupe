# 0011: Why single-shot Loupe missed the changed symbols

**Context:** Decision 0010 recorded that Loupe's context had the changed symbols
24% of the time against 67% for reading whole files, and that a lookup agent only
moved this to 27%. Before building more agent layers we looked at each miss.
**Method:** A one-off script replayed the 7 scorable tasks (23 changed symbols,
all of which exist in the parent commit). For each symbol it recorded: whether it
was in the 3,000-token context, its search rank for the task text (top 50), and
its rank when searched by its exact name (top 10). Script and raw rows are not
kept in the repo; the numbers below are the result.
**Findings:**
- 6 of 23 were in the context. 2 were close (task-text rank 15 and 16). 15 (65%)
  were not in the top 50 for the task text, yet ranked 1 to 3 when searched by
  exact name. The index and ranking work; the task text simply does not name the
  code ("Fix retrieval-tool response efficiency" names a behaviour, not the six
  route and impl functions that changed).
- The task text contained a word from the symbol name for 13 of 23 symbols and
  the file name for none.
- 8 of 23 are test functions, of which 2 were found. 15 are source symbols, of
  which 4 were found. The source misses are routes and impls in the 1,140-line
  `mcp_tools.py`, `main.py` and `IndexerWorker`.
- File recall was 68% while symbol recall was 24%: when Loupe finds the right
  file, it usually picks the wrong symbols inside it.
- Reading whole files covers every changed symbol in a file it opens, so the
  baseline's 67% is close to its file recall (73%). The gate asks whether each
  changed symbol was handed over up front, which is stricter than whether the
  agent could find it while working.
**Decision:**
1. Do not build more query-rewriting layers. The lookup agent cannot invent names
   that neither the task nor the first search shows.
2. Next experiment, free and with no model: raise `top_k` from 10 to 25 with the
   same cap. At most it recovers the 2 near misses (about 9 points of recall).
   Measure it with the unchanged gate and record the result either way.
3. The gate is not changed. If a second metric is wanted (for example file-level
   recall), it must be written down and approved before the next measurement and
   never applied to results already seen. This is an open question for the owner.
**Why:** The cheap path was blamed on the wrong layer. The retrieval index is fine;
the input is under-specified and the selection inside a file is weak. Fixing that
is cheaper than another agent loop, and it keeps the claim honest: Loupe saves
tokens when the task points at the code, and the benchmark does not yet show more.
**Caveat:** 23 symbols over 7 tasks, one repository. Treat the percentages as
direction, not precision.

**Update (same day, exploratory runs, unchanged gate):**
| `top_k` | cap | tokens | symbol recall | file recall | gate |
|---|---|---|---|---|---|
| 10 | 3000 | 2,538 | 24% | 68% | fail |
| 25 | 3000 | 2,988 | 24% | 68% | fail |
| 10 | 6000 | 2,860 | 24% | not recorded here | fail |
| 25 | 6000 | 5,140 | 34% | 89% | fail (51% of baseline recall, need 80%) |
| 50 | 15000 | 5,329 | 34% | 89% | fail, identical: see below |
Each limit hid the other: raising only `top_k` ran into the cap, raising only the
cap ran out of candidates. Together they lift symbol recall by 10 points and file
recall above the baseline's 73%, at 13% of its tokens. The remaining gap is the
15 symbols that only an exact name finds. Results are in `benchmarks/results/`
with `exploratory` in the file name. The official configuration is unchanged
(`top_k` 10, cap 3000); changing the default needs a recorded decision.

**Correction found by the `top_k` 50 run:** results above 20 change nothing. The
server fuses candidates, reranks the top 20 (`FINAL_TOP_K` in
`core/loupe_core/retrieval/fusion.py`) and then selects `top_k` of those, so
asking for 25 or 50 yields at most 20. The "25" rows really ran with 20. Raising
the ceiling is a core change and needs its own measurement against reranking cost.

**Update 2 (file-aware expansion; all variants, in the order tried):**
Strategy `loupe_files`: take the search hits, then add the other symbols of the
best-ranked files, under a token cap (`agents/loupe_agents/context/expand.py`).
Servers ran with the candidate ceiling and the per-session read budget raised only
where stated; the repository defaults are unchanged.
| Variant | Tokens | Symbol recall | File recall | Share of baseline recall |
|---|---|---|---|---|
| Candidate ceiling 40, `top_k` 40, cap 12000 | 9,902 | 34% | 85% | 51% |
| Expand 3 files incl. test files, cap 12000 | 11,260 | 24% | 73% | 36% |
| Expand 3 **source** files, cap 12000 | 8,989 | 39% | 73% | 58% |
| Expand 6 source files, cap 20000 | 11,863 | 53% | 73% | 79% (need 80%) |
Findings:
- A larger candidate ceiling does not help. The missing symbols are not in the top
  40 for the task text either.
- Expanding test files wastes the budget: they match task words and are large
  (one has 70 symbols), so they crowd out the source file that actually changed.
- Source-only expansion is the first thing that moves recall a lot. The best
  variant reaches 53% at 31% of the baseline's tokens, one point short of the rule.
Honesty note: the last two variants were chosen after looking at per-task output,
and four variants were tried, so a pass found this way would not be trustworthy.
No variant is adopted. The next step is to fix one configuration in writing, then
evaluate it once on tasks not used so far. File recall is 73% here because these
runs score the same 7 tasks as before; it is not comparable to the 89% runs, which
counted outline lines as file hits.

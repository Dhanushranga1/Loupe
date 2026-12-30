# 0012: Held-out evaluation of file expansion (written before the run)

**Context:** Decision 0011 found that expanding the best source files lifted
symbol recall from 24% to 53% on the 12 tasks used so far (79% of the baseline's,
the rule needs 80%). That configuration was chosen after looking at those tasks,
so it may only fit them.
**Decision:** Evaluate exactly one configuration, once, on tasks not used before.
- Strategy `loupe_files`: `top_k` 10, expand 6 source files (tests excluded),
  token cap 20,000. No other setting is changed.
- Tasks: every qualifying commit strictly older than `24eb7ec965`, the oldest of
  the 12 already used (`--older-than 24eb7ec965 --limit 100`); 19 tasks at the time
  of writing. The same miner and the same scoring as before. (A first draft used a
  skip count from HEAD; that drifts with every new commit and overlapped the used
  set, so it was replaced before any run produced results.)
- Rule: unchanged. Tokens at most 70% of the whole-file baseline and symbol recall
  at least 80% of the baseline's.
- Whatever the result, it is recorded in this file as an update, and the
  configuration is not adjusted afterwards to chase a pass. A different
  configuration needs a new decision and new unseen tasks.
**Why:** A result on the data used to choose the settings is a fit, not a test.
Writing the protocol down first, and committing it before the run, is what makes
the outcome mean something either way.
**Caveat:** The tasks come from one repository. A pass here shows the idea works on
this project's history, not on other codebases.

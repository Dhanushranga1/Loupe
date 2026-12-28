# 0010: One search from a task description is not enough context for an agent

**Context:** The slice 2 gate (fixed before running) compared Loupe-built context
with reading the 5 best-matching files whole, over 12 tasks from this repo's
history. Pass needed at most 70% of the baseline's tokens and at least 80% of its
symbol recall.
**Result:** Failed on recall. Loupe used 7% of the baseline's tokens (2,538 vs
38,449) but included the changed symbols 24% of the time against 67%. File recall
was close (68% vs 73%). Raising the cap from 3,000 to 6,000 changed nothing, so
the limit is search quality for a vague one-line task, not the budget.
**Decision:** Do not tune the single-shot builder further. Agents will first turn
a task into several specific lookups (names, files, call relationships) and fetch
iteratively, then be measured again with the same gate.
**Why:** It is cheap to be small and wrong. The gate exists to stop that.
Caveat: only 7 of 12 tasks were scorable, so the numbers are indicative.

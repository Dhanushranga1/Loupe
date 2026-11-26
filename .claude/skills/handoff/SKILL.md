---
name: handoff
description: Record progress, architecture changes and decisions before a chat ends.
---

1. Check what changed: `git status` and `git diff`.
2. Update docs/PROGRESS.md: Done, In progress, Next, Verification state. Report
   only checks you actually ran. Replace stale lines instead of appending.
3. Update docs/ARCHITECTURE.md if modules or data flow changed, and the nested
   CLAUDE.md files if local rules changed. Run `python3 tools/module_map.py`.
4. For each new design decision add `docs/decisions/NNNN-title.md` with
   Context, Decision, Why.
5. If violations were fixed, run `python3 tools/check_architecture.py --update-baseline`.
6. Summarise what the next session should do first.

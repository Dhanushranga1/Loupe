# 0008: Layered agent context, rules enforced by tools

**Context:** New chats lose architecture and past decisions, and agents create
files wherever it is convenient. Long instruction files get partly ignored.
**Decision:** A small always-loaded core, directory guides loaded on demand, a
generated module map, line budgets, and hooks that check every edit and turn.
`import-linter` is not used: `tools/boundaries.py` is the one Python rule set.
**Why:** Context is limited and prose is advisory. Checks hold when memory does not.

# 0003: Conservative call resolution

**Context:** Python calls often cannot be resolved without type inference.
**Decision:** Create an edge only when confident; record the rest as unresolved.
**Why:** A wrong edge misleads retrieval and impact analysis more than a missing one.

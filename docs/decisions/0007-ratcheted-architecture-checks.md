# 0007: Ratcheted architecture checks

**Context:** The existing code already broke the size and layering rules.
**Decision:** A standard-library checker fails on new or grown violations only;
the baseline may shrink but not grow.
**Why:** Rules apply immediately without a big-bang refactor or new installs.
See 0008 on why `import-linter` is not used.

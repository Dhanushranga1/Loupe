# Context measurement

Loupe strategy token cap: 3000. Baseline: top 5 files by word matches, read whole.

| Strategy | Tasks | Mean tokens | of which model | Symbol recall | Scorable tasks | File recall |
|---|---|---|---|---|---|---|
| loupe | 12 | 2538 | 0 | 24% | 7 | 68% |
| loupe_lookup | 12 | 6462 | 4751 | 27% | 7 | 69% |
| whole_files | 12 | 38449 | 0 | 67% | 7 | 73% |

Gate for loupe: FAIL. tokens 7% of baseline (limit 70%), recall 36% of baseline (need 80%)
Gate for loupe_lookup: FAIL. tokens 17% of baseline (limit 70%), recall 40% of baseline (need 80%)

# Context measurement

Loupe strategy token cap: 6000. Baseline: top 5 files by word matches, read whole.

| Strategy | Tasks | Mean tokens | of which model | Symbol recall | Scorable tasks | File recall |
|---|---|---|---|---|---|---|
| loupe | 12 | 5140 | 0 | 34% | 7 | 89% |
| whole_files | 12 | 38449 | 0 | 67% | 7 | 73% |

Gate for loupe: FAIL. tokens 13% of baseline (limit 70%), recall 51% of baseline (need 80%)

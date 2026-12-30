# Context measurement

Loupe strategy token cap: 3000. Baseline: top 5 files by word matches, read whole.

| Strategy | Tasks | Mean tokens | of which model | Symbol recall | Scorable tasks | File recall |
|---|---|---|---|---|---|---|
| loupe | 12 | 2988 | 0 | 24% | 7 | 68% |
| whole_files | 12 | 38449 | 0 | 67% | 7 | 73% |

Gate for loupe: FAIL. tokens 8% of baseline (limit 70%), recall 36% of baseline (need 80%)

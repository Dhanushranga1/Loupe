# Context measurement

Loupe strategy token cap: 12000. Baseline: top 5 files by word matches, read whole.

| Strategy | Tasks | Mean tokens | of which model | Symbol recall | Scorable tasks | File recall |
|---|---|---|---|---|---|---|
| loupe | 12 | 2860 | 0 | 24% | 7 | 73% |
| loupe_files | 12 | 11260 | 0 | 24% | 7 | 73% |
| whole_files | 12 | 38449 | 0 | 67% | 7 | 73% |

Gate for loupe: FAIL. tokens 7% of baseline (limit 70%), recall 36% of baseline (need 80%)
Gate for loupe_files: FAIL. tokens 29% of baseline (limit 70%), recall 36% of baseline (need 80%)

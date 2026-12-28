# Context measurement

Loupe strategy token cap: 6000. Baseline: top 5 files by word matches, read whole.

| Strategy | Tasks | Mean tokens | Symbol recall | Scorable tasks | File recall |
|---|---|---|---|---|---|
| loupe | 12 | 2860 | 24% | 7 | 73% |
| whole_files | 12 | 38449 | 67% | 7 | 73% |

Gate: FAIL. tokens 7% of baseline (limit 70%), recall 36% of baseline (need 80%)

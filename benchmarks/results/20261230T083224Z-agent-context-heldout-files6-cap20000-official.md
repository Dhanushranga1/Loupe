# Context measurement

Loupe strategy token cap: 20000. Baseline: top 5 files by word matches, read whole.

| Strategy | Tasks | Mean tokens | of which model | Symbol recall | Scorable tasks | File recall |
|---|---|---|---|---|---|---|
| loupe | 19 | 2025 | 0 | 14% | 10 | 26% |
| loupe_files | 19 | 8678 | 0 | 27% | 10 | 26% |
| whole_files | 19 | 13588 | 0 | 26% | 10 | 22% |

Gate for loupe: FAIL. tokens 15% of baseline (limit 70%), recall 54% of baseline (need 80%)
Gate for loupe_files: PASS. tokens 64% of baseline (limit 70%), recall 101% of baseline (need 80%)

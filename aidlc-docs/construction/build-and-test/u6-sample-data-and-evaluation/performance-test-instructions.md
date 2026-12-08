# Performance Test Instructions (U6 Sample Data and Evaluation)

## Targets (requirements, U6-NFR-P)
- Journal time per day ≤ 90 s; answer time per question ≤ 30 s. A time metric passes when the median and the maximum are both within the target.
- Model warm-up is measured and printed, but not counted (U6-NFR-P.4).
- Full run expected 6-16 min on the team's MacBook (U6 NFR speed check).

## Run
`uv run python scripts/evaluate.py` prints every job's seconds; the results JSON keeps them (`journal_days[].seconds`, `answers[].seconds`, `organizer_runs[].seconds`).

## Results, run 2026-12-08T07:06:53Z (macOS 27.2, Apple M3 Pro, 11 cores, 18 GB; Ollama 0.40.3, qwen3:8b on the GPU)
| Check | Measured | Target | Status |
|---|---|---|---|
| Journal time (7 days) | median 23.9 s, max 30.2 s (18.7-30.2 s) | ≤ 90 s | **PASS** |
| Answer time (24 questions) | median 4.6 s, max 12.1 s (1.0-12.1 s) | ≤ 30 s | **PASS** |
| Organizer, whole trip | Kyoto 54.2 s (27 notes, 4 batches), Taipei 58.0 s (35 notes, 4 batches) | none | measured |
| Warm-up | 1.1 s (model already loaded) | not counted | |
| Full run | 6 min 40 s | 6-16 min estimate | within the estimate |

## Results, final run 2026-12-08T07:23:34Z (same machine, after the prompt fix round)
| Check | Measured | Target | Status |
|---|---|---|---|
| Journal time (7 days) | median 25.9 s, max 29.7 s (17.4-29.7 s) | ≤ 90 s | **PASS** |
| Answer time (24 questions) | median 4.0 s, max 12.5 s (1.5-12.5 s) | ≤ 30 s | **PASS** |
| Organizer, whole trip | Kyoto 55.1 s, Taipei 70.1 s | none | measured |
| Warm-up | 1.3 s | not counted | |
| Full run | 6 min 46 s | 6-16 min | within the estimate |

The longer prompts did not slow the journals or answers noticeably.

## Notes
- Much faster than the U4 and U5 runs on the Windows laptop (CPU-heavy). These numbers are for the M3 Pro with the model on the GPU; one run, a guide, not a benchmark.
- The fastest answers (1.0-1.8 s) are no-tool answers (follow-ups and not-in-records); t-q09 was fast because it guessed (see integration file).

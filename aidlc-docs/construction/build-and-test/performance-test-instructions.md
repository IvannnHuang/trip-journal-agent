# Performance Test Instructions (whole product, U1-U6)

## Targets
| Area | Target | Source |
|---|---|---|
| Import (sample, reference, large file) and review actions | U2-NFR-P.1..P.4, U3 P.5 (≤ 300 ms per review action) | `-m slow` tests |
| Journal time per day | ≤ 90 s (median and max) | requirements, U6 evaluation |
| Answer time per question | ≤ 30 s (median and max) | US-14, U6 evaluation |
| Page render | ≤ 300 ms warm | U4 / U5 P.7 |

## Run
```bash
uv run pytest -m slow -rA                      # import and review speed
uv run python scripts/evaluate.py              # journal, answer and organizer times with the real model
```

## Results (2026-12-08, macOS 27.2, Apple M3 Pro, 18 GB, Ollama 0.40.3, qwen3:8b 100% GPU)
| Check | Measured | Target | Status |
|---|---|---|---|
| Import and review speed (`-m slow`, 4 tests) | all within limits, 3.6 s for the 4 tests | P.1-P.5 | **PASS** |
| Journal time, 7 days | median 25.9 s, max 29.7 s | ≤ 90 s | **PASS** |
| Answer time, 24 questions | median 4.0 s, max 12.5 s | ≤ 30 s | **PASS** |
| Organizer, whole trip | Kyoto 55.1 s (27 notes), Taipei 70.1 s (35 notes) | none (per-batch limits from U3) | measured |
| Full evaluation run | 6 min 46 s | 6-16 min estimate | within |

## Notes
- On the Windows laptop used for U1-U5 (model mostly on the CPU) the same jobs were several times slower: U4 journal days missed the 90 s target, U5 answers took 3.4-78 s. The speed targets assume a machine with the model on a GPU, as in the M3 Pro run.
- One run each: a guide, not a benchmark.

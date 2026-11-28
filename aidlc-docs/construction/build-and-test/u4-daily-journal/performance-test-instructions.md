# Performance Test Instructions (U4 Daily Journal)

## Targets (U4-NFR)
- **P.4** one journal job: <= 120 s for a day with <= 5 stops; <= 300 s for about 10 stops; stretch <= 90 s. Per-call limit 300 s, job cap 1800 s.
- **P.7** page render, PUT edit and citation panel: each <= 300 ms server time on one reference large-trip day.

## Run
- P.4 needs the real model: start a job from the journal page (Write) or `POST /api/trips/{id}/days/{day}/journal` with `{"tone": "casual"}`, then poll `GET /api/jobs/{job_id}`. Time is the app log line `journal.end ... duration_ms=`.
- P.7: with the app running, time each request 5 times with `curl.exe -s -o NUL -w "%{time_total}"` (localhost, so wall time is close to server time):
  - `GET /trips/2/days/2026-06-14/journal` (14 paragraphs) and `/2026-06-13/journal` (busiest day, no draft)
  - `PUT /api/trips/2/days/2026-06-14/journal/paragraphs/stop:303` with JSON `{"text": "..."}`
  - `GET /trips/2/citations/stop/291` with header `HX-Request: true`

## Results (2026-11-28)
| Check | Measured | Target | Status |
|---|---|---|---|
| P.4 minimal day (4 stops, 5 slots, 1 call), casual | 171.2 s | 120 s | **over target** |
| P.4 minimal day regenerate (4 slots), concise | 142.0 s | 120 s | **over target** |
| P.4 reference day 2026-06-14 (14 stops, 15 slots, 3 chunks + summary = 4 calls) | **709.8 s** (chunks 254.8 / 283.3 / 108.0 s, summary 63.5 s) | 300 s (about 10 stops) | **over target**, under the 1800 s cap |
| P.7 journal page, 06-14 | 422 ms first request, then 133-145 ms | 300 ms | PASS warm; first request over |
| P.7 journal page, 06-13 (no draft) | 111-151 ms | 300 ms | PASS |
| P.7 PUT edit | 94-108 ms | 300 ms | PASS |
| P.7 citation panel | 4-6 ms | 300 ms | PASS |

## Why P.4 is over target
- `qwen3:8b` ran **61% on CPU / 39% on GPU** (`ollama ps`); free RAM was about 1.3 GiB, generation about 2.9 tokens/s. (Not checked whether the NFR estimates used the same CPU/GPU split.)
- Chunk 2 of 06-14 took **283 s, 17 s under the 300 s per-call limit**. On this laptop a slightly larger chunk would hit `call_timeout`.
- One run each on one laptop, so a guide, not a benchmark. Re-measure on a machine with the model fully on the GPU before changing chunk size or limits.

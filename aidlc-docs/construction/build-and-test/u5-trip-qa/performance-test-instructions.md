# Performance Test Instructions (U5 Trip Q&A)

## Targets (U5-NFR)
- **P.1 / P.2** limits: per-call 240 s, job 600 s.
- **P.3** answer time on this laptop: **≤ 180 s** for a one-tool question (2 model calls), **≤ 300 s** for any question.
- **P.4** stretch: US-14 ≤ 30 s (expected only on a GPU machine; a miss is a known limit).
- **P.7** non-model: Ask page render ≤ 300 ms on the reference large trip; 422 / 429 / 503 replies ≤ 100 ms.

## Run
- P.3: `.venv\Scripts\python.exe -m scripts.check_u5_model` (prints `seconds` per case), or the app log line `chat.end ... duration_ms=`.
- P.7: with the app running and the reference trip imported as trip 2, time 5 requests each with `curl.exe -s -o NUL -w "%{time_total}"`:
  - `GET /trips/2/ask`
  - `POST /api/trips/2/chat` with `{"question":"","history":[]}` (422)
  - `POST /api/trips/1/chat` while a chat job runs (429)

## Results (2026-12-01)
| Check | Measured | Target | Status |
|---|---|---|---|
| P.3 one-tool, day question (script, first call, model cold) | 78.2 s | 180 s | **PASS** |
| P.3 one-tool, day question (browser, 2 runs) | 38.4 s, 61.9 s | 180 s | **PASS** |
| P.3 one-tool with one re-ask (museum follow-up, 3 calls) | 31.4 s | 300 s | **PASS** |
| P.3 other cases (search, ratings, missing) | 11.3 / 19.9 / 13.5 s | 180 s | **PASS** |
| P.3 no-tool answers (follow-up, other-trip) | 3.4 / 5.3 s | 300 s | PASS |
| P.4 stretch 30 s (US-14) | 3.4-78.2 s | 30 s | met for 5 of 9 runs; **missed** for the day question (38-78 s) and the museum follow-up (31.4 s). Known limit |
| P.7 Ask page, reference trip | 469 ms first request, then 77-84 ms | 300 ms | PASS warm; first request over (same pattern as U4) |
| P.7 422 reply | 11 ms first, then 3-4 ms | 100 ms | **PASS** |
| P.7 429 reply (while the model was generating) | 294 ms first, then 38-41 ms | 100 ms | PASS warm; first request over |
| P.7 503 reply | not measured | 100 ms | **not verified** (Ollama not stopped) |

## Notes
- Much faster than the NFR estimate (90-210 s): the chat answers are short and `max_tokens = 512`; the longest model call was 31 s, far from the 240 s per-call limit.
- `qwen3:8b` ran 61% CPU / 39% GPU (`ollama ps`), as in U4.
- Both "first request" misses come from a cold start (first page render after import; first request while the CPU was busy with the model). One run each on one laptop: a guide, not a benchmark.
- The fast no-tool cases (3-5 s) are fast because they skip the lookup; the follow-up one was a wrong answer (see `integration-test-instructions.md`).

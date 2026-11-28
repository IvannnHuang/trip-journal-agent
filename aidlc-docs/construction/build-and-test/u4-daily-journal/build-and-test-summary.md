# Build and Test Summary (U4 Daily Journal)

Date: 2026-11-28. Laptop: Windows 11, Python 3.13.14 (`.venv`), Ollama 0.40.18 (auto-upgraded to 0.40.19 during the run) with `qwen3:8b`, running 61% on CPU.

## Build
- **Status**: Success. No new dependency; ruff, ruff format (118 files) and mypy --strict (111 files) clean on `trip_journal tests`.
- **Artifacts**: none (runs from source).

## Tests
| Type | Result |
|---|---|
| Unit + API + page + property | **427 passed**, 4 deselected, 1 warning; coverage 98% |
| Property, `ci` profile | 42 passed (754 s) |
| Integration (real model + real browser) | **10 of 11 pass**, J10 (reload during a job) is a known limitation the owner accepted |
| Performance P.7 (page, PUT edit, citation) | **pass** warm (max 145 / 108 / 6 ms vs 300 ms); first page request 422 ms |
| Performance P.4 (journal job time, real model) | **over target**: 171.2 s and 142.0 s (minimal day, target 120 s); 709.8 s (14-stop day, target 300 s); under the 1800 s cap |
| Quality smoke check G.3 (manual, non-blocking) | minimal day 6 unsupported, about 1 invented detail; 14-stop day 17 unsupported, about 13 invented details, 1 slot empty |
| U3 18-note re-run (JR-CI1) | category 89%, stop 89%, same as U3 after the U4 organizer prompt change (no regression; "8/10" still dropped); batches 91.1 s and 127.3 s |
| Contract / security / e2e | N/A: no external API consumers; Security extension opted out; e2e covered by the browser scenarios |

## Findings (none blocking; nothing fixed in this stage)
1. **P.4 speed misses** on this laptop. The model runs mostly on CPU (about 1.3 GiB free RAM, about 2.9 tokens/s). Chunk 2 of the 14-stop day took 283 s, **17 s under the 300 s per-call limit**: on this laptop a slightly bigger chunk would fail with `call_timeout`. Re-measure on a GPU machine before changing chunk size or limits.
2. **Reference-day quality**: 17 unsupported sentences, invented details (locals, souvenirs, photos, wrong "started / ended the day"), meta text "The notes mentioned ..." in stops 303-304, stop:302 left empty, and one unrequested slot dropped per chunk. The reference notes are synthetic keyword lists, so this is partly a data limit; prompt work for U6.
3. **Ollama environment failures** during the run (not app bugs; the app showed `model_error` correctly both times): a CUDA crash on the first load (low free RAM), and an automatic Ollama upgrade (0.40.18 -> 0.40.19) mid-job.
4. **Reload during a running job** shows no progress and leaves Write enabled (click returns 429). Outside the FD; **owner accepted it as a known limitation**.
5. **Focus on job failure** moves from an open, dirty editor to the error box (matches FD §4, but interrupts typing). a11y nit.
6. **Focus after Write**: the clicked button becomes disabled, so focus falls to `<body>`; the FD has no row for job start. a11y nit.
7. **Test-only ResourceWarning**: `tests/api/test_jobs_api.py:29` builds the app without its lifespan, so its SQLite connection is never closed. One-line fix needs the owner's OK.
8. Known items seen again: D-12 (minimal n6 with no stop is left out of the journal), D-15 (days with more than 50 stops, not exercised), the plural nit "1 unsupported sentences", "atmosphere was lively" embellishment on the minimal day.
9. Worktrees `../trip-journal-agent-wt/u4-backend` and `u4-frontend` kept until the owner OKs removing them.

## Overall
- Build: success. Automated tests: pass (1 test-only warning). Edit / page / citation speed: pass.
- Integration: pass apart from the accepted reload limitation. Journal job speed misses its targets on this CPU-bound laptop; quality on synthetic reference notes is weak. Open items: speed re-measure, prompt quality (U6), the a11y nits and the warning fix.

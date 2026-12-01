# Build and Test Summary (U5 Trip Q&A)

Date: 2026-12-01. Laptop: Windows 11, Python 3.13.14 (`.venv`), Ollama 0.40.19 with `qwen3:8b`, running 61% on CPU.

## Build
- **Status**: Success. No new dependency; ruff, ruff format (133 files) and mypy --strict (125 files) clean on `trip_journal tests`.
- **Artifacts**: none (runs from source).

## Tests
| Type | Result |
|---|---|
| Unit + API + page + property | **493 passed**, 4 deselected, 0 warnings; coverage 98% (U5 modules 95-99%) |
| Property, `ci` profile | 47 passed (earlier on 2026-12-01, not repeated) |
| Real-model smoke check (U5-NFR-T.5, `scripts.check_u5_model`) | 6 / 6 done, **0 unsupported, 0 invented**; 4 correct, **2 under-answers** (café search, its follow-up) |
| Browser integration | A1, A2 pass; A3 reload during a job = known limitation (as U4 J10); **A4 museum follow-up fails on quality** (invented rating) |
| Performance P.3 (answer time, real model) | **pass**: 3.4-78.2 s, all under 180 s; re-ask case 31.4 s |
| Performance P.4 stretch (30 s) | missed for the day question (38-78 s) and the museum follow-up (31 s); known limit |
| Performance P.7 | page 77-84 ms warm (469 ms first), 422 3-4 ms, 429 38-41 ms warm (294 ms first while the model ran); 503 not measured |
| Contract / security / e2e | N/A: no external API consumers; Security extension opted out; e2e covered by the browser scenarios |

## Findings (none fixed in this stage; owner decides)
1. **Museum follow-up (carried question) answered**: the note text was **not empty**. `get_stop_notes` returned n4 and n5 with text; the model said "You rated the Museu Nacional do Azulejo 5 [note:4]. That is not in your records." with **no rating in the database**. Invented fact that grounding cannot catch, because grounding checks cited ids, not sentence content.
2. **Café search under-answer**: "What did we have at the café?" -> `search_notes` (note text only; "café" is only in the stop name) found nothing, and the model gave the exemption sentence instead of trying `list_day_stops` / `get_stop_notes`. Its follow-up "How much did we pay for both?" then also said "not in your records" without a tool (n2 has "Paid 2.80 EUR for both.").
3. **Exemption sentence skips the F-1 re-ask**: an answer that is exactly "That is not in your records." with no tool is accepted, so a no-tool "not in records" is never re-checked (finding 2 follow-up, other-trip case). Correct for other-trip, wrong for the follow-up.
4. **Extra exemption sentence after a correct answer** (ratings case, museum case). Harmless in the ratings case, misleading in the museum case.
5. **Reload during a running chat job** loses the conversation and the progress view; Ask stays enabled and a new question gets a clear "Another AI task is running" message; the finished answer is never shown. Same class as U4 J10 (owner accepted that one).
6. **First-request latency** over P.7 targets once each (Ask page 469 ms, 429 294 ms), warm requests well under; same pattern as U4.
7. **Port 8791** was held by another app process from this project (PID 27952); this run used a new `.claude/launch.json` entry `trip-journal-u5-bt` on port 8793. The owner may stop that process and remove the entry.
8. Not verified: 503 reply time, real `call_timeout` / `job_timeout`, citation panel and focus behaviour (checked in the Code Generation recheck only), screen readers.

## Possible fixes for the owner to choose from (not applied)
- Findings 1, 2, 4: prompt work (e.g. "for a place name, look up the day's stops first"; "do not add the exemption sentence after an answer"; "quote what the note says, never a rating unless a rating tool returned it"). Could be done in U6 with the other prompt work.
- Finding 2: let `search_notes` also match stop names, or fall back to stops on an empty search (code change, needs FD update).
- Finding 3: re-ask once when the exemption sentence comes with no tool on a question that is not obviously off-trip (adds one model call, about 10-30 s).
- Finding 5: keep the running job id in `sessionStorage` and resume polling after reload (small `chat.js` change).

## Overall
- Build: success. Automated tests: pass, no warnings. Speed: P.3 pass, much faster than the NFR estimate.
- Grounding by citation works (0 unsupported in 9 real answers), but answer quality is uneven: 2 under-answers and 1 invented rating in 9 real answers. Open items: the quality findings above (owner decides now or in U6), the reload limitation, the 503 timing.

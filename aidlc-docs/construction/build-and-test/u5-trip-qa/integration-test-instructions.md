# Integration Test Instructions (U5 Trip Q&A)

**Purpose**: check the chat job end to end with the real model (Ollama 0.40.19, `qwen3:8b`, 61% CPU / 39% GPU), run the manual smoke check (U5-NFR-T.5) and check `chat.js` in a real browser (Claude desktop browser pane, Chromium; the pane was hidden, so checks used the accessibility tree and page scripts, no screenshots).

## Setup
1. Real-model smoke check: `.venv\Scripts\python.exe -m scripts.check_u5_model` (in-memory database, minimal sample trip, one accepted rating "Bacalhau à Brás" 5 on note n7, and a second "Kyoto trip" with one note). Prints one JSON line per case.
2. Browser: start the app with a fresh database and import `sample_data/minimal_trip.json` (trip 1) and `sample_data/generated/reference_trip.json` (trip 2) with `curl.exe -F "file=@<file>" http://127.0.0.1:<port>/api/trips`. No rating was added in this database.
   - **Port note**: port 8791 was held by another app process from this project (PID 27952, likely left from an earlier session), so this run added the `.claude/launch.json` configuration `trip-journal-u5-bt` on **port 8793** (temp database `bt-u5-bt.db`). The other process was not touched.

## Smoke check (U5-NFR-T.5, manual, non-blocking), 2026-12-01T19:22-19:24Z
| Case | Question | Time | Tools | Unsupported | Answer | Verdict |
|---|---|---|---|---|---|---|
| day | Where did we go on day 1? | 78.2 s | `list_day_stops` | 0 | 4 real stops, each cited | **correct** |
| search | What did we have at the café? | 11.3 s | `search_notes` | 0 | "That is not in your records." | **under-answer**: n1 (stop s1, Café A Brasileira) says "Pastel de nata and a bica". `search_notes` searches note text only and "café" is only in the stop name, so the search found nothing; the model did not try `list_day_stops` / `get_stop_notes` |
| follow-up | How much did we pay for both? | 3.4 s | none | 0 | "That is not in your records." | **under-answer**: n2 "Paid 2.80 EUR for both." Follows from the failed search (history had no café answer). The exemption sentence skips the F-1 re-ask, so no tool was called |
| ratings | Which dish did I rate most highly? | 19.9 s | `list_rated_notes` | 0 | "I rated "Bacalhau à Brás" most highly [note:7]. That is not in your records." | correct fact; the trailing exemption sentence is not needed (prompt allows it after a partial answer) |
| missing | What was the ferry ticket price? | 13.5 s | `search_notes` | 0 | "That is not in your records." | **correct** |
| other-trip | Which platform did we use on the Kyoto trip? | 5.3 s | none | 0 | "That is not in your records." | **correct** (other trip's note not leaked); answered without a tool, allowed because the exact exemption sentence is exempt from the re-ask |

Summary: 6 / 6 jobs `done`, **0 unsupported sentences**, **0 invented facts**, 4 / 6 fully correct, **2 under-answers** (search + its follow-up). Exemption sentence used correctly in 3 cases, unnecessarily in 1, wrongly (fact was in the records) in 2.

## Browser scenarios (2026-12-01T19:25-19:28Z)
| # | Scenario | Expected | Result |
|---|---|---|---|
| A1 | Ask "Where did we go on day 1?" | progress text with elapsed seconds, then the cited answer and a collapsed "How this was made" trace | **PASS**: "Thinking (step 1 of 4)… (1 s)"; answer with 4 stop citations, 0 unsupported; 38.4 s and 61.9 s (two runs) |
| A2 | Second question while a job runs (API) | 429 `busy` with message and action | **PASS**: `{"code":"busy","message":"Another request is still running.", ...}` |
| A3 | **Reload while a chat job runs** | (outside the FD) | **Known limitation, same as U4 J10**: after reload the conversation and progress are gone (history lives only in page memory; nothing in session / local storage); Ask is enabled; asking again shows "Another AI task is running. Try again when it finishes." The job finished in the background (`done`), but its answer is never shown |
| A4 | **Museum follow-up** "What did I think of the museum?" after A1 | answer from notes n4 / n5 | **FAIL (quality)**: one re-ask (`chat.retry reason=no_tool`), then `get_stop_notes` returned **2 non-empty notes** (n4 "The long Lisbon panorama tile panel is the highlight.", n5 gift shop, 12 EUR). Answer: "You rated the Museu Nacional do Azulejo 5 [note:4]. That is not in your records." This database has **no ratings**, so "rated 5" is invented; the real opinion (panel is the highlight) is left out. 31.4 s, 0 unsupported |

**A4 conclusion (carried question from Code Generation)**: the note text was **not empty**. The model under-answered and invented a rating. Grounding marked the invented sentence as supported because it cites a real note id from this run (grounding checks cited ids, not sentence content).

## Not verified
- 503 (model unreachable) reply time and page: Ollama was not stopped in this run.
- Citation panel open / Escape, focus moves and the trace content in the page: not re-checked in this stage (checked in the Code Generation browser recheck).
- A real `call_timeout` or `job_timeout`; `finish_reason="length"` (covered by fake-model tests only).
- Screen-reader output, browsers other than Chromium.
- Verdicts are one reader's judgement on one run each.

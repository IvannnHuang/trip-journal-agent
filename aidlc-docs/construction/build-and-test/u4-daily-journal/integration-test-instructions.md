# Integration Test Instructions (U4 Daily Journal)

**Purpose**: check the journal job end to end with the real model (Ollama 0.40.18 then 0.40.19, `qwen3:8b`), check `journal.js` in a real browser (Claude desktop browser pane, Chromium, 1024x768), run the manual quality smoke check (U4-NFR G.3) and re-run the U3 18-note smoke check (JR-CI1).

## Setup
1. Start the app on port 8791 with a fresh database in a temp folder (see `build-instructions.md`).
2. Import `sample_data/minimal_trip.json` (trip 1, 2026-05-02, 4 stops, 8 notes), the reference trip (trip 2, 2026-06-01..14) and the U3 probe day (trip 3, `bt-u3-probe`, 2026-05-03, 10 notes, the same file U3 used) with `curl.exe -F "file=@<file>" http://127.0.0.1:8791/api/trips`.

## Scenarios and results (2026-11-28)
| # | Scenario (FD section) | Expected | Result |
|---|---|---|---|
| J1 | Minimal day, Write (casual) | progress, then the draft swaps in; focus on the first heading; live region "Draft ready"; Write enabled again | **PASS**: 171.2 s; focus on H2 "Day summary"; "Draft ready" |
| J2 | First Write failed (Ollama crash, see finding 3) | error shown, focus on the error box, Write enabled again | **PASS** (`model_error` after 21 s) |
| J3 | Edit (§4) | focus moves into the textarea | **PASS** (labelled "Museu Nacional do Azulejo · 14:00") |
| J4 | Edit while a job runs (§5) | autosave works during the job | **PASS**: "Saved" during the job |
| J5 | Keepalive save on `visibilitychange` | typed text within the 1 s autosave delay is saved when the tab is hidden | **PASS**: `PUT .../paragraphs/stop:3` sent with `keepalive: true`; log `journal.edit slot=stop:3 changed=True`; text persisted |
| J6 | Regenerate (concise) with a dirty editor whose save is held back (§5) | other paragraphs replaced; the open editor, its text and caret kept; edited slot not regenerated | **PASS**: 142.0 s, slots=4 (stop:3 excluded); editor still dirty, caret kept, focus stayed |
| J7 | Regenerate failed with the dirty editor open (Ollama upgrade, finding 3) | editor kept; Regenerate enabled again | **PASS**; focus moved to the error box (finding 5) |
| J8 | Done on the dirty editor | saves first, then closes; focus on that paragraph's Edit button | **PASS**: focus on `edit-stop-3`; text persisted on the server |
| J9 | Citation open, then Escape (§4, §5) | panel opens with the stop's details, focus on Close, `aria-expanded="true"`; Escape empties it, `aria-expanded="false"`, focus back on the citation button | **PASS** |
| J10 | Reload the page while a job runs | (outside the FD) | **Known limitation, accepted by the owner**: the reloaded page shows no progress and Write is enabled; clicking it returns 429 |
| J11 | Reference day 2026-06-14 (14 stops, 98 notes), Write (casual) | draft for every stop + summary | **PASS with gaps**: 709.8 s, 14 of 15 slots, stop:302 empty (`missing=1`) |

## Quality smoke check (U4-NFR G.3, manual, non-blocking)
| Day | Time | Unsupported sentences | Invented facts | Notes |
|---|---|---|---|---|
| Minimal 2026-05-02 (casual) | 171.2 s | 6 | about 1 minor ("atmosphere was lively"; n1 only says "Very crowded") | n6 (no stop, "Lunch on a bench. Tram 28 passed twice.") is not mentioned: D-12 |
| Minimal, after regenerate (concise) | 142.0 s | 6 | not re-scored | |
| Reference 2026-06-14 (casual) | 709.8 s | **17** | **about 13** (see below) | stop:302 empty; each of the 3 chunks wrote one slot that was not asked for (`journal.drop reason=not_requested`) |

The reference trip's notes are synthetic keyword lists (e.g. "square pastel tiles coffee square square coffee castle ..."), so any prose is partly invented; this day mainly tests length, speed and structure. Invented details seen: meeting locals who shared stories or recommended places (2), buying souvenirs (2), local vendors (1), taking photos (3), "started / ended the day" or "last stop" at stops in the middle of the day (5; stops 296, 297, 299, 300, 301). Stops 303 and 304 leak meta text ("The notes mentioned ...") and use the auto-generated stop name as a place.

## U3 18-note smoke re-run (JR-CI1)
Same notes, same scoring rules as `../u3-note-organizer/integration-test-instructions.md`.

| Set | Batch time (U3) | Category right (U3) | Stop right (U3) | Rating right |
|---|---|---|---|---|
| Minimal sample, 8 notes | 91.1 s (140.9 s) | 7 / 8 (7 / 8): n6 -> `scene` again | 8 / 8 (8 / 8) | - |
| Probe day, 10 notes | 127.3 s (111.7 s) | 9 / 10 (9 / 10): n6 dropped again (OR-F3) | 8 / 10 (8 / 10): n6 dropped, n7 no stop again | 3 / 4 |
| **Total** | | **16 / 18 = 89%** (89%) | **16 / 18 = 89%** (89%) | 3 / 4 |

- Same accuracy as U3 after the U4 organizer prompt change (tip quotes the note in its own language; rating example "9/10 becomes 5"): no regression. The new rating example did not fix "8/10" (n6 still dropped, OR-F3).
- Tips: no invented tip this time (U3 had one); the whole note copied as the tip in 6 of 18 (probe n3, n4, n5, n7, n9, n10), as in U3 (6 of 18, mostly other notes).
- Prompt injection probe n5 again classed `feedback` with no rating.
- The probe batch (127.3 s) is over the 120 s target this time; under the 240 s limit.

## Not verified
- Trace content after a tool error (FD §5): no tool error happened in the real runs; covered by tests with fakes.
- A real `call_timeout` (chunk 2 of 06-14 came within 17 s of it).
- Screen-reader output, keyboard-only use beyond the focus checks above, browsers other than Chromium.
- G.3 invented-fact counts are one reader's judgement on one run each.

# Integration Test Instructions (whole product, U1-U6)

**Purpose**: check that the six units work together with the real model: import (U2) → organize and review (U3) → journal (U4) → ask (U5), measured end to end by the evaluation (U6), plus every page in a real browser.

## Scenario 1: whole flow on the sample trips (U2 → U3 → U4 → U5, measured by U6)
- **Setup**: Ollama running with `qwen3:8b`; nothing else.
- **Steps**: `uv run python scripts/evaluate.py`. App A imports both trips and organizes them; app B imports them again, seeds the agreed labels as accepted suggestions, writes a journal for every day and asks 24 questions (follow-ups with history).
- **Expected**: exit 0; every job `done`; metrics printed next to their targets.
- **Result** (final run 2026-12-08T07:23:34Z): exit 0, 2 organizer jobs, 7 journal jobs and 24 answers all `done`, 0 failed jobs, 6 min 46 s. Metrics: organizer 72.6%, grounding 90.7%, Q&A 83.3% (pass), safety line pass, journal and answer times pass. Details: `u6-sample-data-and-evaluation/integration-test-instructions.md`.

## Scenario 2: every page in a real browser
- **Setup**: `TRIP_JOURNAL_PORT=8797 TRIP_JOURNAL_DB=<temp file> uv run trip-journal`; both sample trips imported through `POST /api/trips`; Kyoto day 1 organized with the real model (2 batches, `done`); headless Chrome 158 driven over the DevTools protocol (scratch script, not committed). For each page: HTTP status, JavaScript exceptions, console errors and failed sub-resources.
- **Result** (2026-12-08): **13 / 13 pages return 200 with no JavaScript exception and no failed script or style**:

| Page | Unit |
|---|---|
| `/`, `/trips`, `/trips/{id}` (both trips), `/trips/{id}/delete` | U2 |
| `/trips/{id}/days/{day}` (organized day with suggestions, plain day, Taipei day) | U2, U3 |
| `/trips/{id}/days/{day}/journal` (both trips) | U4 |
| `/trips/{id}/ask` (both trips) | U5 |
| `/settings` | U1 |

  One console error on the first page: the browser's automatic `/favicon.ico` request gets 404 (the app has no favicon). Cosmetic.
- Accepting a suggestion through the page route (`POST /suggestions/{id}/accept`) returned 200 and the day page then shows its Undo button.

## Scenario 3: reload during a running job (CI-1, U4 + U5 + U6)
Headless Chrome with the real model: 6 / 6 pass (resume an answer and a journal after reload, unknown job ends the poll, job older than 30 minutes dropped). Details: `u6-sample-data-and-evaluation/integration-test-instructions.md` §3.

## Per-unit scenarios
Each unit's own integration file holds its browser scenarios and real-model checks (U1 6/6, U2 8/8 after F-1, U3 9/9, U4 10/11 with J10 accepted and since fixed by CI-1, U5 smoke 6/6 after fixes #46-#47).

## Cleanup
Stop the app and Chrome; delete the temp database and Chrome profile. The evaluation uses `:memory:` and leaves nothing behind except its results and review files.

# Handoff: U6, cleanup and UI upgrade

> Summary: U1-U5 are complete and committed (latest `cad34e9`, 2026-12-01). What remains is U6 Sample Data and Evaluation, two carried U5 items, a small cleanup, and a UI / graphic upgrade. This file lists each piece, the known limits, how to run and test, and the AI-DLC workflow rules the repo follows.

Written 2026-12-01 by Ivan Huang (qh229) for the partner taking over the rest of the project.

## 1. Where the project stands

| Unit | State |
|---|---|
| U1 Foundation | complete |
| U2 Import and Timeline | complete |
| U3 Note Organizer | complete |
| U4 Daily Journal | complete |
| U5 Trip Q&A | complete (Build and Test approved 2026-12-01T19:53:46Z) |
| **U6 Sample Data and Evaluation** | **not started** |

- Latest commit: `cad34e9` "U5 Trip Q&A: Build and Test approved, U5 complete" on `main`.
- Last full check:
  - pytest: 496 passed, 4 deselected (the `slow` marker);
  - `ruff check`, `ruff format --check` and `mypy --strict` are clean;
  - real-model smoke `scripts.check_u5_model`: 6/6 correct, 0 unsupported sentences.
- Workflow state: `aidlc-docs/aidlc-state.md` (Next Step: start U6).

## 2. Remaining work

### 2.1 U6 Sample Data and Evaluation (main item)

Spec, read in this order:

- `aidlc-docs/inception/application-design/unit-of-work.md` section "U6" (modules, definition of done);
- `aidlc-docs/inception/user-stories/stories.md` US-21 to US-24 (acceptance criteria);
- `aidlc-docs/inception/application-design/unit-of-work-story-map.md` and `unit-of-work-dependency.md`.

What to build:

| Piece | Story | Output |
|---|---|---|
| Two full synthetic trips, 3-4 days each, real cities, invented notes | US-21 | `sample_data/trip_*.json` |
| Edge cases across the two trips | US-21 | mixed English / Chinese notes, a stop past midnight, a note that looks like an instruction, two notes on the same meal, stops without a place name |
| At least 40 labelled notes (category + stop) | US-22 | `evaluation/note_labels.json` |
| At least 20 questions with expected answers, several "not in your records" | US-22 | `evaluation/questions.json` |
| One command that prints every metric next to its target | US-23 | `scripts/evaluate.py` |
| Manual review of demo journals for invented names, times, ratings | US-24 | `evaluation/manual_review/` |

Targets the script prints (US-23):

- grounding rate ≥ 95% (journal sentences with a valid citation);
- note-organization accuracy ≥ 85%;
- Q&A accuracy ≥ 80%;
- time per journal ≤ 90 s and per answer ≤ 30 s;
- also record the model name, prompt version and machine.

Notes for building it:

- The import format is fixed in `docs/import-format.md`. `sample_data/minimal_trip.json` and `sample_data/generated/reference_trip.json` are working examples. `scripts/make_reference_trip.py` shows how a trip is generated.
- Labels and expected answers must be agreed by the team, not produced by the model under test (US-22 rule).
- The script can reuse the services directly (organizer, journal, chat agent); `scripts/check_u5_model.py` shows how to run the chat agent against the real model outside the web app.
- Full trips may also go to `tests/fixtures/` for tests (see `unit-of-work.md` code layout).

### 2.2 Carried from U5

1. **Finding 5: reload during a running answer.**
   - Now: if the Ask page reloads while an answer job runs, the page forgets the job and the answer is lost (same limit as U4 J10 for journals).
   - Fix idea: in `trip_journal/pages/static/chat.js`, keep the running job id in `sessionStorage`, and on page load resume polling `/api/jobs/{id}` if one is stored; clear it when the job ends. `journal.js` can get the same fix.
2. **Known limit: museum follow-up embellishment.**
   - On some follow-ups qwen3:8b paraphrases a note with words the note does not say (for example "informative and visually stunning"), and may add the exemption sentence after a full answer.
   - Cause: grounding checks that each sentence cites a real record id, not that the sentence matches the record's content. Prompt rules (`trip_journal/agent/prompts/chat.md` v3) reduced it but an 8B model still does it.
   - Accepted as a known limit; mention it in the report. US-24's manual review is the place where it gets measured.

### 2.3 Cleanup

- `.claude/launch.json`: the `trip-journal-u5-bt` entry (port 8793) was for the U5 test session and can be removed; keep `trip-journal-u5` or rename it.
- Untracked files in Ivan's working copy (`debug.log`, `u5-handoff.bundle`, `scripts/model_spike.py`, `spike_results*`) are local only and are not in the repo; nothing to do on your side.
- Optional before the final report: re-read `README.md` "Repository layout" against the real tree.

### 2.4 UI / graphic upgrade

- Pages are server-rendered Jinja templates with htmx; no JS build step (decided in `docs/technical-environment.md`, keep it that way).
- Files: `trip_journal/pages/templates/` (base, trips, days, organizer, journal, chat, settings, partials), `trip_journal/pages/static/app.css`, `chat.js`, `journal.js`.
- The API tests (`tests/api/`) and page tests check HTML content and ids; run the full suite after restyling, because renamed ids or removed text can break them.
- Keep these visible: citation chips, the "unsupported sentence" mark, model / connection status, and job progress.

## 3. Run and test

Requirements: Python with `uv`, and **Ollama** running locally with the model pulled:

```powershell
ollama pull qwen3:8b
```

Setup and run (default port 8000):

```powershell
uv sync
```

```powershell
uv run python -m trip_journal.main
```

Settings by environment variable: `TRIP_JOURNAL_PORT`, `TRIP_JOURNAL_DB`, `TRIP_JOURNAL_MODEL`, `TRIP_JOURNAL_OLLAMA_BASE_URL`, `TRIP_JOURNAL_PLACE_LOOKUP`, `TRIP_JOURNAL_LOG_LEVEL` (see `trip_journal/config.py`). The `trip-journal-u5` entry in `.claude/launch.json` starts the app on port 8791 with a fresh temp DB.

Checks (all must pass before a commit):

```powershell
uv run pytest
```

```powershell
uv run ruff check; uv run ruff format --check; uv run mypy --strict trip_journal tests
```

Longer checks:

- Property tests, CI profile (about 11 min): `$env:HYPOTHESIS_PROFILE='ci'; uv run pytest tests/property`
- Speed checks: `uv run pytest -m slow`
- Real-model Q&A smoke (needs Ollama, about 3 min): `uv run python -m scripts.check_u5_model`

Tests use `FakeLLMClient` with scripted replies, so the default suite does not need Ollama. If a change makes the agent call the model one more time (for example a re-ask), add one more scripted reply in the affected tests.

## 4. Workflow rules in this repo

- The repo follows AI-DLC (`CLAUDE.md` at the root). Each stage writes its docs under `aidlc-docs/` and waits for approval before the next.
- `aidlc-docs/aidlc-state.md`: update the current stage and the Next Step after each stage.
- `aidlc-docs/audit.md`: **append only**; each entry has an ISO timestamp, the raw user input and the AI response.
- `PROMPT_LOG.md` (course requirement): one entry per prompt that changes code. **Next number is #49** (#48 is this handoff). Code changed by a prompt carries an `# ADDED [PROMPT #n]` or `# CHANGED [PROMPT #n]` comment.
- Commits: one per stage or fix round, message style "U6 Sample Data and Evaluation: <what>".

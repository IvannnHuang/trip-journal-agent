# U6 Sample Data and Evaluation - Code Generation Plan

**Unit**: U6 Sample Data and Evaluation (owner Edwin Chen, reviewer Ivan Huang; driver this session Zarif Karim)
**Stories**: US-21 demo with synthetic sample trips, US-22 labelled evaluation set, US-23 evaluation script, US-24 manual review of the demo journals (`unit-of-work-story-map.md`, U6 rows); carry-in CI-1 (U5 Build and Test finding 5, U4 J10)
**Inputs**: `construction/u6-sample-data-and-evaluation/functional-design/` (5 files: BR-S, BR-F, BR-O, BR-G, BR-Q, BR-T, BR-R, BR-M, CI-1, testable properties), `construction/u6-sample-data-and-evaluation/nfr-requirements/` (2 files: U6-NFR-*, N-1..N-8), `docs/import-format.md`, `scripts/check_u5_model.py`, existing code under `trip_journal/` and `tests/`
**Status**: Part 1 written 2026-12-08; team answers all A and plan approved 2026-12-08T06:37:09Z ("All A, team approves the plan"). This plan is the single source of truth for Part 2.
**Layout**: monolith package `trip_journal/` + `tests/` (U1 D-1). New subpackage `trip_journal/evaluation/` (U6-NFR-M.1). No new dependency (U6-NFR-M.2). **No schema change**.

Legend: **[U1]**..**[U5]** = the step edits a file that unit created (modify in place). Every other path is new. Commands: `uv run ...` on this Mac.

## Unit context

| Item | Value |
|---|---|
| Depends on | U1 `create_app`, `AppState` (`repos`, `jobs`, `settings`, `llm_factory`), `JobRunner.wait`, `FakeLLMClient`, `PromptLibrary.version()`, `config`; U2 import (`POST /api/trips`), `domain/import_schema.py` (trip file model), `domain/days.py` (local day of a record); U3 `POST /api/trips/{id}/organize`, `SuggestionRepository.save_batch / set_status / list_for_trip`, organizer categories; U4 `POST /api/trips/{id}/days/{day}/journal`, `JournalView` sentences with `supported`; U5 `POST /api/trips/{id}/chat`, `AnswerView` (`text`, `unsupported_count`), `scripts/check_u5_model.py` pattern |
| Owns | `sample_data/trip_kyoto.json`, `sample_data/trip_taipei.json`, `evaluation/` (labels, questions, README, results, manual review), `trip_journal/evaluation/`, `scripts/evaluate.py`; CI-1 changes in `chat.js` and `journal.js` |
| Interfaces | none changed in U1-U5 Python code; CI-1 is browser-only (FE-4) |
| Not in scope | README and Inception updates (after Build and Test), LLM-as-judge (FR-11.4), any prompt change (a missed target is decided at Build and Test, Q20) |

## Deviations and decisions

| ID | Item | Decision | Why |
|---|---|---|---|
| D-1 | Run through the API | The runner drives the app through its JSON API with `TestClient` (import, organize, journal, chat, jobs), as `check_u5_model.py` does, and reads repositories only to seed labels (N-3) and map ids (N-4) | same code path as a user (C24) |
| D-2 | Organizer per trip | One whole-trip organize job per trip (`POST /api/trips/{id}/organize` with no day); batch times from the job result's per-batch data when present, otherwise only the job time | OR-RUN0, FD §6 |
| D-3 | Warm-up (N-2) | `client = state.llm_factory(state.settings.get())`, then `await client.chat([{"role": "user", "content": "Reply with OK."}], reasoning_effort="none", max_tokens=8)` once before timing; seconds printed as `warm-up`; a failure here is treated as model unavailable (exit 1) | U6-NFR-P.4; cheapest real call |
| D-4 | CI-1 storage keys | Derived from the page path: Ask page `tj.job.ask.<trip id>` from `/trips/<id>/ask`; Journal page `tj.job.journal.<trip id>.<day>` from `/trips/<id>/days/<day>/journal`. No template change | FD frontend §2, FE-5 |
| D-5 | Prompt log | `PROMPT_LOG.md` continues at #49 (one entry per code-changing prompt) and changed code carries `# ADDED [PROMPT #n]` / `# CHANGED [PROMPT #n]` tags, as in U1-U5 | repo convention (`docs/HANDOFF-U6.md` §4) |
| D-6 | Team review gate for the data | After steps 1-4 the AI stops; Edwin Chen and Ivan Huang review the trips, every label and every expected answer; changes are applied and the agreement is logged in audit.md before step 6 starts | US-22 rule, Q2 |
| D-7 | Review-sheet fact finder | Pure regex and name matching in `review.py` (stop names from the trip, clock times, scores); it proposes candidates only, never a verdict | BR-M1 |

## Steps

### A. Sample data and evaluation set (US-21, US-22)
- [x] 1. `sample_data/trip_kyoto.json` - 3 days (2026-04-07..09, offset 540), stops and notes as `sample-data-design.md` §3, ids `k-s..`, `k-n..`, `k-p..`; about 26 notes; invented restaurant names (SD-1); edge cases of §5 — US-21, BR-S1..S4
- [x] 2. `sample_data/trip_taipei.json` - 4 days (2026-10-15..18, offset 480), §4, ids `t-..`; about 34 notes incl. the injection note on day 2 — US-21, BR-S1..S4
- [x] 3. `evaluation/note_labels.json` - one label per note of both trips (category, stop, dish, rating, checks) — US-22 S1, BR-F1..F5
- [x] 4. `evaluation/questions.json` - 24 questions, 12 per trip: 2 day, 2 search, 1 number, 1 rating, 1 cross-day, 1 follow-up pair (a search lead + its follow-up; 2 pairs in total, FD Q8), 3 not-in-records (incl. one fact from the other trip); term groups with alternatives — US-22 S2, BR-F6..F8
- [x] 5. **Team review gate (D-6)**: present the two trips, the labels and the questions; apply the team's changes; log the agreement in audit.md (agreed 2026-12-08T06:39:39Z, reviewed by Edwin Chen and Ivan Huang, no changes)

### B. Evaluation package (US-23, US-24)
- [x] 6. `trip_journal/evaluation/__init__.py`, `trip_journal/evaluation/files.py` - Pydantic models `NoteLabel`, `LabelSet`, `EvalQuestion`, `QuestionSet` (`extra="forbid"`), `load_labels`, `load_questions`, `load_trip` (U2 schema), `check_files(trips, labels, questions) -> list[FileIssue]` for BR-F1..F8 (local day of a note via U2 `domain/days.py`) — BR-F, U6-NFR-P.5
- [x] 7. `trip_journal/evaluation/scoring.py` - `normalize`, `group_matches`, `ratio`, `NoteOutcome` + `score_notes` (BR-O1..O5, safety line), `SentenceOutcome` / `JournalDayOutcome` + `grounding_rate` (BR-G3, G4), `AnswerOutcome` + `score_answer` (BR-Q4..Q7), `timing_summary` (median, max) — BR-O, BR-G, BR-Q, BR-T4
- [x] 8. `trip_journal/evaluation/machine.py` - `MachineInfo` and `describe_machine()` per N-5 (no host or user name); `app_commit()` per N-6 — BR-R4, BR-R5
- [x] 9. `trip_journal/evaluation/report.py` - `MetricResult`, `RunInfo`, `EvaluationReport` (with `complete`), `build_metrics`, `format_report` (console layout of business-logic-model §7), `write_results` / `load_results` (JSON, `evaluation/results/<UTC time>.json`) — US-23 S1-S3, BR-R2
- [x] 10. `trip_journal/evaluation/review.py` - `find_facts(text, stop_names)` (D-7), `write_review_sheet(trip, days, reviewers, path)` per domain-entities §5 with the BR-M2 reviewer split — US-24, BR-M1..M3
- [x] 11. `trip_journal/evaluation/runner.py` - `RunConfig`; `run(config, progress)`: file checks, app A import + organizer per trip, app B import + label seeding (N-3) + journals per day + Q&A in file order with follow-up history (BR-Q2, Q3), warm-up (D-3), progress lines (U6-NFR-U.2), early stop after 5 consecutive `model_unavailable` (N-7), id mapping (N-4) — US-23, BR-R1, U6-NFR-R.1..R.2
- [x] 12. `scripts/evaluate.py` - `argparse` (`--part`, `--trip`, `--verbose`), log level, runs `runner.run`, prints the report, writes results and (full run only) review sheets; exit codes 0 / 1 / 2 / 130 (BR-R6) — US-23
- [x] 13. `evaluation/README.md` (command, what each metric means, how to fill a review sheet, how to mark the final run `final-*`), `evaluation/manual_review/.gitkeep`, `evaluation/results/.gitkeep`; **[U1]** `.gitignore` adds N-8 — US-24, U6-NFR-M.4

### C. Carry-in CI-1 (frontend)
- [x] 14. **[U5]** `trip_journal/pages/static/chat.js` - store `{job_id, question, started_at}` when the progress fragment appears, clear on answer / failure / error / Clear, resume on load (insert the polling element, show the pending question, busy form), expire after 30 minutes, 404 / 410 message — FD frontend §2-§3
- [x] 15. **[U4]** `trip_journal/pages/static/journal.js` - same for the Journal page (busy Write button, U4 error box when gone) — FD frontend §2-§3

### D. Tests
- [x] 16. `tests/unit/test_sample_data.py` - both trips import through the API with zero issues and have 3 and 4 days; the edge-case checklist (§5) holds; `check_files` returns no issue for the committed files; at least 40 labels, at least 20 questions, at least 4 not-in-records — BR-T1, US-21 S1-S2, US-22
- [x] 17. `tests/unit/test_evaluation_files.py`, `tests/unit/test_evaluation_scoring.py`, `tests/unit/test_evaluation_report.py`, `tests/unit/test_evaluation_review.py`, `tests/unit/test_evaluation_machine.py` - example tests with fixed cases for each BR-F, BR-O, BR-G, BR-Q rule, the console layout, review-sheet content, machine info without host name (BR-R5) — BR-T2
- [x] 18. `tests/agent/test_evaluation_runner.py` - runner on a two-note mini trip with `FakeLLMClient` scripts: one organizer batch, one journal day, a normal question, a follow-up, a not-in-records question, a failed job, the early stop after 5 `model_unavailable` (results `complete: false`) — U6-NFR-T.2, R.1, R.2
- [x] 19. **[U1]** `tests/strategies.py` - trip skeleton, label set, question set and answer-text strategies (PBT-07); `tests/property/test_evaluation_props.py` - the 8 properties of business-rules "Testable Properties" (PBT-02 round-trips, PBT-03 invariants, normalization idempotence) — PBT-02, 03, 07, 08
- [x] 20. Page tests: the Ask and Journal pages still render `ask-form`, `ask-job`, `journal-job`, `write-journal`, and serve the changed scripts (FE-5) — CI-1

### E. Summary and checks
- [x] 21. `PROMPT_LOG.md` entries (D-5); `aidlc-docs/construction/u6-sample-data-and-evaluation/code/code-summary.md` (files, rules covered, tests, how to run)
- [x] 22. Run `uv run pytest`, `uv run ruff check`, `uv run ruff format --check`, `uv run mypy --strict trip_journal tests`; coverage of `trip_journal/evaluation/` ≥ 80% (U6-NFR-T.1); one short real-model smoke run `--part qa --trip kyoto` to prove the script works end to end (not a reported result; the full run is U6 Build and Test)

## Story traceability

| Story | Steps |
|---|---|
| US-21 | 1, 2, 16 |
| US-22 | 3, 4, 5, 6, 16 |
| US-23 | 7, 8, 9, 11, 12, 17, 18, 22 |
| US-24 | 10, 12, 13, 17 |
| CI-1 | 14, 15, 20 |

---

## Questions before generation

Answer each question by writing the letter after `[Answer]:`. Option A is the recommendation each time.

## Question 1
Who writes the code?

A) Claude Code (the team's coding agent) in this session, step by step, with a check-in after section A (the data review gate), after section B, and after the tests

B) Hand parts to another coding agent (Codex was used in U4); its AI-DLC rule files would then have to be committed

C) Other (please describe after [Answer]: tag below)

[Answer]: A - Claude Code in this session, check-ins after the data, the evaluation package and the tests

## Question 2
How does the team review the sample data before the code is written (D-6)?

A) The AI shows a compact table per trip (each day's stops, each note's text, its label and why) plus the 24 questions with their answer keys; Edwin and Ivan review it, the driver sends back changes or "agreed", and the agreement goes into audit.md

B) The team reads the JSON files directly

C) Other (please describe after [Answer]: tag below)

[Answer]: A - compact tables are easier to review than JSON; the agreement is logged

## Question 3
Do we keep the repo's prompt-log convention (`PROMPT_LOG.md` entries and `# ADDED [PROMPT #n]` tags) for U6 (D-5)?

A) Yes, continue at #49 as U1-U5 did, so the code stays consistent and every change is traceable

B) No, the audit.md record is enough

C) Other (please describe after [Answer]: tag below)

[Answer]: A - consistent with U1-U5 and traceable

## Question 4
Should step 22 include a short real-model smoke run?

A) Yes, `--part qa --trip kyoto` (about 1-2 minutes here), to prove the command works end to end before approval; its numbers are not reported

B) No, the first real run happens in Build and Test

C) Other (please describe after [Answer]: tag below)

[Answer]: A - proves the command works before approval

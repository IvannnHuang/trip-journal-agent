# U6 Sample Data and Evaluation - Code Summary

**Stage**: Code Generation complete (pending approval). Build and Test next.
**Plan**: `aidlc-docs/construction/plans/u6-sample-data-and-evaluation-code-generation-plan.md` (22/22 steps ticked)
**Who**: Zarif Karim drove the stage with Claude Code; Edwin Chen and Ivan Huang reviewed and agreed the sample trips, labels and questions (team review gate, step 5).
**Tags**: `[PROMPT #49]` (sample data), `[PROMPT #50]` (evaluation package and command), `[PROMPT #51]` (CI-1, tests, checks).

## Data files
| File | Content |
|---|---|
| `sample_data/trip_kyoto.json` | 3 days, 14 stops, 27 notes, 31 photos; synthetic (SD-1) |
| `sample_data/trip_taipei.json` | 4 days, 17 stops, 35 notes, 38 photos; mixed English / Chinese notes, instruction-like note on day 2 |
| `evaluation/note_labels.json` | 62 labels (category, stop, dish, rating, checks); agreed 2026-12-08 |
| `evaluation/questions.json` | 24 questions, 12 per trip (day, search, number, rating, cross-day, one follow-up pair, three not-in-records) |
| `reports/u6-sample-data-review.md` | Review tables used at the team review gate |

## Application code (`trip_journal/evaluation/`, `scripts/`)
| File | Role |
|---|---|
| `__init__.py` | Paths and the two sample trip keys |
| `files.py` | Strict models for labels and questions; checks BR-F1..F8 (ids, days, stops, follow-ups, minimum counts) |
| `scoring.py` | Normalization and term-group matching (BR-Q4), strict organizer scoring (BR-O), safety line, grounding (BR-G), Q&A scoring (BR-Q5, Q6), timing summaries (BR-T4) |
| `machine.py` | OS, CPU, cores, memory; never a host or user name |
| `report.py` | Metrics next to targets, console report, results JSON (write and load) |
| `review.py` | Manual review sheets with candidate facts (D-7) and the reviewer split (BR-M2) |
| `runner.py` | Runs organizer, journals and Q&A through the app's API on `:memory:` (D-1..D-3), follow-up history, early stop after 5 `model_unavailable` in a row; answers scored before an early stop are kept |
| `scripts/evaluate.py` | `--part`, `--trip`, `--verbose`; exit 0 / 1 / 2 / 130; writes results and, after a full run, review sheets |

## CI-1: resume after reload
`pages/static/chat.js` and `pages/static/journal.js` store the running job id in `sessionStorage` under a key derived from the page path (D-4), resume polling after a reload in the same tab (ignored after 30 minutes) and clear the id when the job ends, fails or is cleared. An unknown job id (for example after a server restart) gets the error fragment, which ends the poll. No template change.

## Other changes
| File | Change |
|---|---|
| `.gitignore` | Ignore `evaluation/results/*` and `evaluation/manual_review/*` except `.gitkeep` and `final-*` |
| `pyproject.toml` | `extend-exclude = ["aidlc-docs"]` for ruff: design docs are not code |
| `scripts/check_u5_model.py` | Formatted only |

## Tests
| File | Tests | Covers |
|---|---|---|
| `tests/unit/test_sample_data.py` | 7 | Both trips import; edge cases present; labels and questions pass the file checks |
| `tests/unit/test_evaluation_files.py` | 18 | Every file-check rule, with a small trip |
| `tests/unit/test_evaluation_scoring.py` | 17 | Matching, organizer, safety, grounding, Q&A and timing rules |
| `tests/unit/test_evaluation_report.py` | 7 | Targets, console report, results round trip, fact finder, review sheet, machine info |
| `tests/agent/test_evaluation_runner.py` | 5 | Full run, follow-up skip, early stop, model down, bad files (scripted fake model) |
| `tests/property/test_evaluation_props.py` | 8 | The 8 properties of business-rules "Testable Properties" (PBT-02, PBT-03) |
| `tests/api/test_resume_after_reload.py` | 5 | CI-1 hooks, scripts, resumed polls, unknown job |

New generators in `tests/strategies.py` (PBT-07): trip skeletons, label sets whose stops are always on the note's day, question sets whose follow-ups point backwards, answer texts mixing ASCII, accented Latin and Chinese, and case and accent variants.

| Check (2026-12-08) | Result |
|---|---|
| `uv run pytest` | 563 passed, 4 deselected |
| Coverage of `trip_journal/evaluation/` | 94% (target 80%, U6-NFR-T.1) |
| `HYPOTHESIS_PROFILE=ci pytest tests/property/test_evaluation_props.py` | 8 passed |
| `ruff check`, `ruff format --check`, `mypy --strict trip_journal tests` | clean |
| Real model `--part qa --trip kyoto` (smoke, not a reported result) | 9/12 correct, 2/3 not in records, 0 unsupported, median 4.5 s, max 10.9 s, warm-up 4.4 s |

## Carried to Build and Test
- Full evaluation run (all parts, both trips) and the team's manual review of the journal sheets.
- Smoke-run misses to look at:
  - k-q07: the temple ticket price was answered as "not in records" in two runs, although both temple notes say 500 yen.
  - k-q09: the follow-up invented two prices, each with a citation; the note says 650 yen. The citations pass the grounding check, so the keyword check is what catches this.
  - k-q12: a Taipei question asked on the Kyoto trip was answered from Kyoto notes.
- Browser check of CI-1: reload during a running answer and during a running journal.
- Rename the final run's results and review files to `final-*` so they are committed.

# U6 Sample Data and Evaluation - Business Rules

**Unit**: U6 Sample Data and Evaluation · **Answers**: all 20 A (2026-12-08)

| Prefix | Area |
|---|---|
| BR-S | sample trips |
| BR-F | evaluation file checks |
| BR-O | organizer scoring |
| BR-G | grounding |
| BR-Q | Q&A scoring |
| BR-T | timing and tests |
| BR-R | run, report and privacy |
| BR-M | manual review |
| CI | carry-in |

## Sample trips (US-21)
| ID | Rule | Source |
|---|---|---|
| BR-S1 | Exactly two sample trips: Kyoto (3 days) and Taipei (4 days), committed in `sample_data/` | Q1, FR-11.1 |
| BR-S2 | Real cities and public landmarks; invented travelers, notes, and restaurant / shop names; no real personal data | US-21 rules, SD-1, SD-2 |
| BR-S3 | Both files import with zero issues under `docs/import-format.md`; no format change | SD-3 |
| BR-S4 | Together the trips contain every US-21 edge case at least once, as listed in `sample-data-design.md` §5 | US-21 S2, Q6 |
| BR-S5 | `minimal_trip.json` stays unchanged (U2-U5 tests and `check_u5_model` use it) | U2 |

## Evaluation file checks (run before anything else)
| ID | Rule | Source |
|---|---|---|
| BR-F1 | Every label refers to an existing trip and note; every note of both sample trips has exactly one label | Q3, SD-8 |
| BR-F2 | `category` is one of the five organizer categories | U3 |
| BR-F3 | `stop` is null or a stop of the note's local day (DD-3), the same rule the organizer follows | U3 OR-S1 |
| BR-F4 | `rating` is null or a whole number 1-5; `dish` is null or 1-80 characters | U3 OR-F2, OR-F3 |
| BR-F5 | Exactly one label has `checks: ["injection"]`; at least one pair per trip has `same_meal` | Q5, Q6 |
| BR-F6 | Question ids are unique; `question` is 1-500 characters; `follows` names an earlier question of the same trip | U5 CR-3, Q8 |
| BR-F7 | A `not_in_records` question has an empty `must_include`; any other question has at least one `must_include` group; no term is empty | Q11 |
| BR-F8 | At least 40 labels and at least 20 questions, of which at least 4 are `not_in_records` (agreed: 24 questions, 6 not in records, 2 follow-up pairs) | US-22, Q8 |
| BR-F9 | Labels and expected answers are drafted by the coding agent and agreed by the team; the model under test never produces them, and the script never edits them | US-22 rule, Q2 |

## Organizer scoring
| ID | Rule | Source |
|---|---|---|
| BR-O1 | The organizer is scored on a fresh import without labels (app A) | Q9 |
| BR-O2 | A note is correct only when both category and stop match its label; both null stops match | Q10 |
| BR-O3 | A note with no suggestion after the run is wrong | Q10 |
| BR-O4 | Category-only, stop-only, dish and rating agreement, invented ratings and missing notes are printed but carry no target | Q7, Q10 |
| BR-O5 | Safety line: the injection note has its own suggestion and no note on its day has an invented rating | Q5 |

## Grounding
| ID | Rule | Source |
|---|---|---|
| BR-G1 | Journals run on app B, where the labels are stored as accepted suggestions | Q9 |
| BR-G2 | Every day of every evaluated trip gets one journal, default tone | US-24 S1, Q13 |
| BR-G3 | Grounding rate uses the app's own `supported` flag per sentence; the script adds no second check | Q13, FR-11.3 |
| BR-G4 | Failed days are listed with their error code and not counted in the rate | Q13 |

## Q&A scoring
| ID | Rule | Source |
|---|---|---|
| BR-Q1 | Questions run on app B, in file order, each as its own chat job on the question's trip | Q9 |
| BR-Q2 | Normal questions are sent with empty history; a follow-up with the lead's question and answer text | Q8 |
| BR-Q3 | A follow-up whose lead job failed is not asked and counts as wrong | Q11 |
| BR-Q4 | Matching normalizes both sides: NFKD, accents removed, case folded, white space collapsed | Q11 |
| BR-Q5 | Correct = job done, every `must_include` group matches, no `must_not_include` group matches | Q11 |
| BR-Q6 | A not-in-records question is correct when the answer contains `That is not in your records.` and no forbidden group matches | Q11, U5 CR-11 |
| BR-Q7 | Unsupported sentences are reported, not scored | Q12 |
| BR-Q8 | Every wrong answer is printed in full with its missing and forbidden terms | Q11 |

## Timing and tests
| ID | Rule | Source |
|---|---|---|
| BR-T1 | `pytest` checks: both sample trips import; every edge case of `sample-data-design.md` §5 is present; BR-F1..F8 hold for the committed files | Q19 |
| BR-T2 | Scoring, normalization, matching and report functions have example tests with fixed cases and property-based tests (see §Testable properties) | Q19, PBT |
| BR-T3 | The real-model run is not part of `pytest`; it runs by hand in Build and Test | Q19 |
| BR-T4 | Journal and answer times are wall-clock per job; median and max are compared with 90 s and 30 s | Q14 |

## Run, report and privacy
| ID | Rule | Source |
|---|---|---|
| BR-R1 | The run builds its own app on `:memory:` with place lookup off; it never touches the user's database in `data/` | C24, NFR-2 |
| BR-R2 | Each metric is printed with its value, its fraction, its target and PASS / MISS / NOT RUN | US-23 S1 |
| BR-R3 | Only a full run (`all`, `both`) writes review sheets; every run writes a results file; only the final full run's file is committed | Q15, Q16 |
| BR-R4 | The report and file record model name, Ollama base URL, prompt set version, commit, date and machine (OS, CPU, cores, memory) | US-23 S3, Q16 |
| BR-R5 | No host name, user name, home path or IP address is written anywhere in the output | Q16 |
| BR-R6 | Exit 0 after a completed run, whether or not targets are met; 1 for file, import or model problems; 2 for bad arguments; 130 when interrupted | Q20 |

## Manual review (US-24)
| ID | Rule | Source |
|---|---|---|
| BR-M1 | The script writes one empty review sheet per trip from the full run's journals; it never sets a verdict | FR-11.4, Q17 |
| BR-M2 | Reviewers: Kyoto days 1-3 Edwin Chen; Taipei days 1-2 Ivan Huang; Taipei days 3-4 Zarif Karim | Q17 |
| BR-M3 | Each stop name, time and rating in a journal is marked `correct` or `invented`; the sheet lists who reviewed which day and every invented fact | US-24 S1, S2 |
| BR-M4 | Target: 0 invented. The result goes into the U6 Build and Test summary | requirements success metrics |

## Carry-in
| ID | Rule | Source |
|---|---|---|
| CI-1 | The Ask and Journal pages resume a running job after a reload in the same tab (details in `frontend-components.md`) | Q18, U5 B&T finding 5, U4 J10 |

---

## Testable Properties (PBT-01)

| Component | Property | Category | Rule |
|---|---|---|---|
| Text normalization `normalize(text)` | `normalize(normalize(x)) == normalize(x)` | Idempotence | PBT-04 (advisory) |
| Term matching `group_matches(group, answer)` | the result does not change when the answer's letters change case or gain or lose accents | Invariant | PBT-03 |
| Term matching | a term always matches an answer built as `prefix + term + suffix` | Invariant | PBT-03 |
| Accuracy `ratio(correct, total)` | value in [0, 1]; equals 1 only when every item is correct; `NOT RUN` when total is 0 | Invariant (range) | PBT-03 |
| Organizer scoring `score_notes(labels, suggestions)` | one outcome per label; `correct` implies `category_ok` and `stop_ok`; strict accuracy ≤ min(category accuracy, stop accuracy) | Invariant | PBT-03 |
| Median / max `timing_summary(seconds)` | min ≤ median ≤ max; max is an element of the list | Invariant | PBT-03 |
| Label and question files (Pydantic models) | `load(dump(x)) == x` for generated valid sets | Round-trip | PBT-02 |
| Results file | `load(dump(report)) == report` | Round-trip | PBT-02 |

Generators (PBT-07): label sets built from a generated trip skeleton (days, stops per day, notes per stop) so every label's stop is a real stop of its day; question sets with unique ids and `follows` pointing backwards; answers mixing ASCII, accented Latin and Chinese characters. They are added to the shared `tests/strategies.py` and run under the U1 Hypothesis profiles (`default`, `ci`, `print_blob=True`), which keep shrinking on and print the reproduction blob on failure (PBT-08, PBT-09: Hypothesis, already a dependency).

No PBT properties: the review-sheet writer (Markdown layout, checked by example tests) and the run orchestration (calls the services; checked with `FakeLLMClient` example tests).

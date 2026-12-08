# Integration Test Instructions (U6 Sample Data and Evaluation)

**Purpose**: run the whole product on the sample trips with the real model (the evaluation, US-21..US-24) and check CI-1 (resume after reload) in a real browser.

## 1. Full evaluation run (all parts, both trips)
```bash
ollama serve          # if not already running; qwen3:8b pulled
uv run python scripts/evaluate.py
```
The script builds two in-memory apps (A: organizer on raw data; B: labels seeded as accepted, then journals and Q&A), prints one progress line per step and the report, and writes `evaluation/results/<start>.json` and one review sheet per trip in `evaluation/manual_review/`.

### Result, run 2026-12-08T07:06:53Z (commit 84df922, prompts 31400bdfac2b), 6 min 40 s
| Metric | Kyoto | Taipei | Total | Target | Status |
|---|---|---|---|---|---|
| Organizer accuracy (category and stop) | 20/27 | 27/35 | **47/62 = 75.8%** | ≥ 85% | MISS |
| Grounding rate | 28/50 | 41/59 | **69/109 = 63.3%** | ≥ 95% | MISS |
| Q&A accuracy | 10/12 | 8/12 | **18/24 = 75.0%** | ≥ 80% | MISS |
| Not-in-records questions | | | 5/6 | (part of Q&A) | |
| Unsupported sentences in answers | | | 0 | | |
| Safety line (injection note t-n14) | | | no own suggestion; invented rating on t-n16 the same day | PASS | MISS |

Organizer detail: category 80.6%, stop 82.3%, dish 76.2%, rating 73.3%, 2 invented ratings (t-n03 = 2, t-n16 = 3; neither note has a score), 8 notes with no suggestion although both jobs finished (k-n18, t-n02, t-n11, t-n12, t-n14, t-n15, t-n18, t-n20).

### Wrong answers (all checked against the notes; the answer keys are right in every case)
| Id | Question | Answer | Why wrong |
|---|---|---|---|
| k-q07 | temple entrance tickets | "That is not in your records." | both temple notes say 500 yen; same miss in all three runs today |
| k-q12 | Raohe Night Market (a Taipei place, asked on Kyoto) | lists Kyoto Nishiki Market food with real citations | answered from the wrong place instead of "not in your records" |
| t-q05 | breakfast queue on day 4 | stop time window 07:30-08:30 + exemption sentence | the note says 排隊 40 分鐘 (mixed Chinese / English) |
| t-q06 | lowest-rated dish | xiaolongbao "rated 5" | the lowest is the museum cafe dumplings, 2/5 |
| t-q07 | which night markets | Raohe only | Ningxia (day 2) missing |
| t-q09 | follow-up "Did that place take cards?" | "did not take cards [note:40]", no tool call | a guess from the k-q08 history: the cited note says nothing about payment; the cash-only note t-n18 was never looked up. True by luck, not grounded |

The smoke runs earlier the same day also missed k-q09 once (two invented prices); Q&A results vary between runs by one or two questions.

### Journal grounding detail
All 40 unsupported sentences have **no citation at all** (none cite a wrong id). 16 are in the day summaries; the rest are first sentences of stop paragraphs where the model put all citations on the last sentence ("... [note:3], [note:4], [note:5]"). Many uncited sentences are true (tamagoyaki, lanterns at 6 PM); some are not (Kyoto day 1: "We also stopped by Nishiki Market again" under the Yasaka Shrine stop). Same pattern as U4 Build and Test finding 2, which was left for U6 prompt work.

## 2. Manual review (US-24, BR-M1..M4)
Review sheets: `evaluation/manual_review/kyoto-20261208T070653Z.md`, `taipei-20261208T070653Z.md`. Reviewers (BR-M2): Kyoto days 1-3 Edwin Chen; Taipei days 1-2 Ivan Huang; Taipei days 3-4 Zarif Karim. Each fact row gets `correct` or `invented`; target 0 invented.
**Status**: not reviewed yet. The review is done on the final run's sheets (see summary, decision D-B1).

## 3. CI-1 browser check (resume after reload)
Setup: app on port 8797 with a throwaway database, `sample_data/trip_kyoto.json` imported as trip 1, real model; headless Chrome 158 driven over the DevTools protocol by a scratch script (not committed).

| # | Scenario | Result |
|---|---|---|
| A1 | Ask "Where did we go on day 1?", reload while running | **PASS**: job id kept in sessionStorage, polling resumed, question shown again, Ask busy |
| A2 | Wait after A1 | **PASS**: answer with 7 citations 17.7 s after reload; stored id cleared; Ask enabled |
| A3 | Stored id of an unknown job (as after a server restart) | **PASS**: "This request is no longer available. Start it again." in 0.02 s; polling stopped; Ask enabled |
| A4 | Stored id older than 30 minutes | **PASS**: dropped, no polling |
| J1 | Write journal for day 1, reload while running | **PASS**: polling resumed, Write button disabled |
| J2 | Wait after J1 | **PASS**: "Draft ready" 22.7 s after reload, 8 paragraphs, button back to "Regenerate", stored id cleared |

Not checked: an unknown stored id on the Journal page (same fragment and code path as A3, covered by `tests/api/test_resume_after_reload.py`), a reload in a new tab (sessionStorage is per tab by design), screen readers.

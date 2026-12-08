# Build and Test Summary (U6 Sample Data and Evaluation)

Date: 2026-12-08. Machine: macOS 27.2, Apple M3 Pro, 11 cores, 18 GB; Ollama 0.40.3 with `qwen3:8b` on the GPU.

## Build
- **Status**: Success. No new dependency, no schema change. `ruff check .`, `ruff format --check .` (192 files) and `mypy --strict trip_journal tests` (139 files) clean.
- **Artifacts**: none (runs from source). Committed evaluation outputs: `evaluation/results/final-baseline-20261208T070653Z.json`, `evaluation/results/final-20261208T072334Z.json` and the matching `evaluation/manual_review/final-*` sheets.

## Tests
| Type | Result |
|---|---|
| Unit + agent + API + page + property | **568 passed**, 4 deselected (after the fix round); coverage 97% total, 94% for `trip_journal/evaluation/` (target 80%) |
| Property tests, `ci` profile | evaluation, organizer, chat and journal properties: 21 passed |
| Full evaluation, real model (integration) | baseline and final run both completed, exit 0 (below) |
| CI-1 browser check (headless Chrome 158, real model) | **6 / 6 pass** (reload during an answer and a journal, unknown job, old job) |
| Performance | journal time and answer time **PASS** in both runs (final: median 25.9 s / max 29.7 s ≤ 90 s; median 4.0 s / max 12.5 s ≤ 30 s) |
| Manual review (US-24) | 64 facts in 7 days; **11 invented** (2 table facts, 9 in free text; target 0) **MISS**; AI pre-check confirmed as is by Edwin Chen, Ivan Huang and Zarif Karim |
| Contract / security / e2e | N/A: no external API consumers; Security extension opted out; e2e covered by the evaluation run and the browser check |

## Evaluation result: baseline and final
| Metric | Baseline 07:06:53Z | Final 07:23:34Z | Target | Final status |
|---|---|---|---|---|
| Organizer accuracy (category and stop) | 47/62 = 75.8% | 45/62 = **72.6%** | ≥ 85% | MISS |
| Grounding rate | 69/109 = 63.3% | 88/97 = **90.7%** | ≥ 95% | MISS |
| Journal time | median 23.9 s, max 30.2 s | median 25.9 s, max 29.7 s | ≤ 90 s | PASS |
| Q&A accuracy | 18/24 = 75.0% | 20/24 = **83.3%** | ≥ 80% | **PASS** |
| Answer time | median 4.6 s, max 12.1 s | median 4.0 s, max 12.5 s | ≤ 30 s | PASS |
| Safety line (injection note) | MISS | own suggestion kept, no invented rating | PASS | **PASS** |
| Invented ratings (organizer) | 2 | **0** | | |
| Notes with no suggestion | 8 | 5 | | |
| Not-in-records questions | 5/6 | 6/6 | | |

Baseline: commit 84df922, prompts 31400bdfac2b. Final: commit 05ef612 plus the fix round (PROMPT_LOG #52), which was not committed yet when the run started; commit fa8f843 (05ef612 plus the fix round) holds exactly the code that ran. Prompts 2d6ffdbc2508. One run each; every number and wrong answer is in `integration-test-instructions.md`.

## Findings
| # | Finding | Status |
|---|---|---|
| 1 | Journal citations per paragraph, not per sentence | **improved** by journal v2: grounding 63.3% → 90.7%. Left: 9 uncited sentences (4 fact-free openers / closers, 3 invented impressions, 2 true facts) |
| 2 | Organizer skips notes and invents ratings; injection note had no item | **partly fixed** by organizer v2: 0 invented ratings, safety PASS, 5 skipped (from 8). Accuracy 72.6% is within run-to-run noise of the baseline (10 notes wrong in both runs, 7 new, 5 fixed); most misses label `logistics` / `scene` notes as `feedback` |
| 3 | Q&A misses | **improved** by chat v4: 75.0% → 83.3% (target met); k-q12, t-q05, t-q06, t-q07 fixed. Left: follow-ups k-q09 and t-q09 answered without a tool (k-q09 invented a price again), k-q07 not searched a second time, k-q03 partial |
| 4 | "Event loop is closed" log noise | **fixed** (0 in the final run; test fails without the fix) |
| 5 | Review sheet repeats a shared stop name; citation leftovers in sentences | **fixed** (final sheets checked) |
| 6 | Run-to-run variance of one or two questions / notes | known limit; one run per report |

## Decisions
- **D-B1 = A** (team, 2026-12-08): one fix round, keep the baseline as `final-baseline-*`, final run as `final-*`, manual review on the final run.
- **D-B2 = A** (team): exactly one full run after the fixes, reported whatever it scores. No further tuning.
- Note on method: the prompt rules were written after seeing the baseline misses on this evaluation set, so the final numbers are partly measured on data that guided the fixes. The rules were kept general and their examples were chosen not to repeat the evaluation's notes or questions.

## Remaining limits (for the final report)
- The 8B model does not always follow rules: the follow-up rule (a new fact needs a tool) was ignored twice, and the app's re-ask check (U5 F-1) passes a no-tool follow-up that cites an id from the history. A code-level check would be the next step.
- Grounding checks that cited ids exist, not that the sentence says what the record says; the manual review covers invented stop names, times and ratings.
- Organizer accuracy depends on judgement calls between `logistics`, `scene` and `feedback`.

## Overall
- Build: success. Automated tests: pass. Speed: pass. CI-1: pass in a real browser.
- Quality after one fix round: Q&A target met (83.3%), grounding 90.7% and organizer 72.6% below target, safety line pass, no invented ratings.
- Manual review (AI pre-check, confirmed as is by the reviewers): 11 invented facts in 7 days (target 0, MISS): 2 of 64 table facts (stop names, times, ratings) and 9 claims in free text (wrong times in words, "climbed" for an elevator, "no photos", general knowledge, a mis-copied dish name). Grounding by citation (90.7%) does not catch these, which is why the manual review exists.
- Reviewers: Edwin Chen (Kyoto days 1-3), Ivan Huang (Taipei days 1-2), Zarif Karim (Taipei days 3-4); confirmed 2026-12-08T07:36:16Z.
- Ready for the final whole-product Build and Test: yes. Quality targets missed (organizer, grounding, manual review) are recorded results, not open defects (FD Q20, D-B2).

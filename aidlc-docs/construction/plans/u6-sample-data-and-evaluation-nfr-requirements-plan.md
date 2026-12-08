# U6 Sample Data and Evaluation - NFR Requirements Plan

**Stage**: Construction - NFR Requirements (unit U6 Sample Data and Evaluation)
**Inputs**: `aidlc-docs/construction/u6-sample-data-and-evaluation/functional-design/` (5 files: BR-S, BR-F, BR-O, BR-G, BR-Q, BR-T, BR-R, BR-M, CI-1, testable properties), the U1-U5 NFR requirements and tech-stack decisions, the U3 / U4 / U5 Build and Test timings, `requirements.md` NFR-1 to NFR-7, US-23 (timing on the slowest demo laptop)
**Outputs**: `aidlc-docs/construction/u6-sample-data-and-evaluation/nfr-requirements/nfr-requirements.md`, `aidlc-docs/construction/u6-sample-data-and-evaluation/nfr-requirements/tech-stack-decisions.md`
**Extensions**: Security Baseline and Resiliency Baseline opted out (skipped). PBT Partial: PBT-02, 03, 07, 08, 09 blocking. PBT-09 (Hypothesis) decided in U1 and reused.

## Plan steps

- [x] 1. Analyze the U6 Functional Design and the U1-U5 NFR decisions and measurements (Step 1)
- [x] 2. Measure the model on this laptop with the existing U5 check (`scripts.check_u5_model`) so the run-time estimate is based on this machine, not the CPU-only laptops
- [x] 3. Write this plan with questions (Steps 2-4)
- [x] 4. Collect the team's answers and check them for ambiguity (Step 5)
- [x] 5. Write `nfr-requirements.md`: run time, reliability of the run, reproducibility, privacy, maintainability, testability incl. PBT settings, CI-1 (Step 6)
- [x] 6. Write `tech-stack-decisions.md`: code location, machine info, no new dependency, git rules for results (Step 6)
- [x] 7. Record the NFR Design execute / skip decision (Question 12): skip; implementation notes N-1..N-8 in `nfr-requirements.md` §9
- [ ] 8. Present the completion message and wait for approval (Steps 7-8)

## Already decided (no question)

| Topic | Decision | Source |
|---|---|---|
| Stack | Python 3.12+, FastAPI app built in process with `TestClient`, Pydantic v2, `sqlite3` on `:memory:`, `openai` SDK against Ollama `/v1`, Hypothesis | U1 tech stack, `check_u5_model` |
| Model | `qwen3:8b` default, read from settings like the app | U1-NFR-M.1 |
| Job limits | the app's own limits per job kind: organizer 240 s per call, job `min(300 s x batches, 1800 s)`; journal 300 s per call, job `min(300 s x calls, 1800 s)`; chat 240 s per call, 600 s per job | U3, U4, U5 NFR |
| One job at a time | the run waits for each job before the next (JobRunner) | U1 |
| Privacy | `:memory:` database, place lookup off, no host or user name in any output | BR-R1, BR-R5 |
| Quality gates | ruff, ruff format, mypy strict, default test suite offline with `FakeLLMClient` | NFR-6.5, NFR-7 |
| CI-1 | `sessionStorage` only, 30-minute expiry, no server change | U6 FD frontend-components |

## Speed evidence on this laptop (Apple M3 Pro, 18 GB, Ollama 0.40.3, qwen3:8b on the GPU)

Measured 2026-12-08 with `uv run python -m scripts.check_u5_model` (6 questions on the minimal Lisbon trip, real model):

| Case | Seconds | Tool steps | Result |
|---|---|---|---|
| day (first call, includes loading the model) | 17.3 | list_day_stops | done, 0 unsupported |
| search | 3.4 | search_notes | done, 0 unsupported |
| follow-up | 1.1 | none (answered from history) | done, 0 unsupported |
| ratings | 2.7 | list_rated_notes | done, 0 unsupported |
| missing (not in records) | 2.4 | search_notes | done, exemption sentence |
| other trip (not in records) | 2.4 | search_notes | done, exemption sentence |

Whole script: 31 s. Earlier measurements on other laptops were much slower: U5 Build and Test measured 3.4-78.2 s per answer, and U4 Build and Test measured 142-710 s per journal day on a laptop running the model mostly on CPU. Here Ollama runs qwen3:8b on the M3 Pro GPU.

Estimate for one full run on this laptop (a guess from the numbers above, scaled by output length; measured in U6 Build and Test):

| Part | Items | Estimate |
|---|---|---|
| Warm-up (model load) | 1 | about 15 s |
| Organizer | about 7-8 batches of at most 10 notes | about 2-5 min |
| Journals | 7 days, 1-2 chunk calls plus a summary call each | about 3-8 min |
| Q&A | 24 questions | about 1-3 min |
| **Full run** | | **about 6-16 min** |

---

## Questions

Team answers (2026-12-08): all 12 A, "All A, team agrees with the recommendations". No vague or conflicting answer, so no clarification file.

Answer each question by writing the letter after `[Answer]:`. Option A is the recommendation each time. "Other" is always allowed; describe it after the tag.

## Question 1
How long may a full evaluation run take?

A) No hard cap on the whole run. Each job keeps the app's own limits (above), so the run always ends. Expected on this laptop: about 6-16 minutes (estimate above). The script prints one progress line per item so the team can see it moving

B) A global cap (for example 60 minutes); stop and report what finished

C) Other (please describe after [Answer]: tag below)

[Answer]: A - every job already has a limit; the run is about 6-16 min here

## Question 2
Which machine's timings count for the 90 s / 30 s targets (US-23: "on the slowest demo laptop")?

A) The demo laptop is this Mac (Apple M3 Pro), and the final full run is made on it. The report states that the CPU-only laptops are slower and points to the U3-U5 Build and Test timings measured there; no full run on the slowest laptop (it would take hours)

B) Also run `--part qa --trip kyoto` on the slowest teammate laptop and report both

C) Other (please describe after [Answer]: tag below)

[Answer]: A - this Mac is the demo laptop; a full run on a CPU-only laptop would take hours

## Question 3
The app does not set a temperature, so the model's answers vary from run to run. How do we report that?

A) Keep the app's settings (the evaluation measures the product as users get it). Report one final full run. When a metric lands within 5 points of its target, the Build and Test summary says the result may change between runs

B) Set temperature 0 and a fixed seed for the evaluation only (more repeatable, but not what users get)

C) Run three full runs and report the mean (about three times longer)

D) Other (please describe after [Answer]: tag below)

[Answer]: A - measure the product as users get it

## Question 4
Should the model be warmed up before timing?

A) Yes: one short warm-up call before the first timed job, so loading the model into memory is not counted in the first item's time. The warm-up time is printed separately

B) No warm-up; the first item includes the load time

C) Other (please describe after [Answer]: tag below)

[Answer]: A - loading the model is not the first item's cost

## Question 5
What does the console show during the run?

A) A progress line per item on stderr (`[organizer kyoto] batch 2/3 done 41.2 s`, `[qa 7/24] k-q07 done 12.3 s`), app logs at WARNING, and the final report on stdout. `--verbose` turns the app logs to INFO

B) Only the final report

C) Other (please describe after [Answer]: tag below)

[Answer]: A - a long run must show it is moving

## Question 6
How are results files kept in git (BR-R3: only the final full run is committed)?

A) `evaluation/results/` is git-ignored except files named `final-*.json`; after the final full run the team renames that file to `final-<run time>.json` and commits it. Review sheets in `evaluation/manual_review/` are committed only for the final run in the same way (`final-` prefix)

B) Commit every results file

C) Other (please describe after [Answer]: tag below)

[Answer]: A - keeps trial runs out of the repo

## Question 7
Where does the evaluation code live?

A) A small package `trip_journal/evaluation/` (file models and checks, scoring, report, review sheet, runner) plus a thin `scripts/evaluate.py` entry point. The package is covered by ruff, mypy strict, coverage and the tests like every other module

B) Everything in `scripts/evaluate.py` (one file, outside the coverage and mypy settings)

C) Other (please describe after [Answer]: tag below)

[Answer]: A - same tests, mypy and coverage as the rest of the code

## Question 8
How is the machine description collected (OS, CPU, cores, memory)?

A) Python standard library (`platform`, `os.cpu_count`) plus one read-only system query per OS for the CPU name and memory (macOS `sysctl`, Windows registry / `wmic`, Linux `/proc`), falling back to `unknown`. No new dependency

B) Add `psutil` as a dependency

C) Other (please describe after [Answer]: tag below)

[Answer]: A - good enough, nothing new to install

## Question 9
What coverage and test-time limits apply to U6?

A) Like every unit: at least 80% line coverage of the U6 modules (the scoring and file-check modules close to 100%); U6 tests add at most about 10 s to the default suite; property tests use the U1 profiles (`default` 100 examples, `ci` 500)

B) No coverage target for evaluation code

C) Other (please describe after [Answer]: tag below)

[Answer]: A - same bar as the other units

## Question 10
How fast must the file checks be, and when do they run?

A) The file checks (BR-F1..F9) run at the start of every evaluation run and in `pytest`; they take under 2 s for both trips. A failing check stops the run before any model call

B) Only in `pytest`

C) Other (please describe after [Answer]: tag below)

[Answer]: A - a bad label is caught before any model time is spent

## Question 11
What if Ollama stops or the model crashes in the middle of a run?

A) Each failed job is recorded with its error code and the run goes on (BR failure paths). If five jobs in a row fail with `model_unavailable`, the run stops early, still writes the results file marked `"complete": false`, and exits 1

B) Always continue to the end

C) Stop at the first failure

D) Other (please describe after [Answer]: tag below)

[Answer]: A - no 15-minute run of useless failures

## Question 12
Is NFR Design needed for U6?

A) Skip. U6 adds no new NFR pattern (no new timeout, cache, concurrency or security mechanism); it reuses the app's limits. Implementation notes go in `nfr-requirements.md` §9

B) Run NFR Design

C) Other (please describe after [Answer]: tag below)

[Answer]: A - no new speed, reliability or security mechanism

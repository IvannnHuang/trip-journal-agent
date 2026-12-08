# U6 Sample Data and Evaluation - NFR Requirements

**Unit**: U6 Sample Data and Evaluation · **Answers**: all 12 A (2026-12-08T06:31:19Z, plan `u6-sample-data-and-evaluation-nfr-requirements-plan.md`)
**Builds on**: U6 Functional Design (BR-*, CI-1), U1-U5 NFR requirements, `requirements.md` NFR-1 to NFR-7

## 1. Performance

| ID | Requirement | Source |
|---|---|---|
| U6-NFR-P.1 | A full run (`--part all --trip both`) on the demo laptop (Apple M3 Pro, 18 GB, qwen3:8b on the GPU) is expected to take about 6-16 minutes. There is no cap on the whole run; every job keeps the app's own limits, so the run always ends | Q1, plan speed evidence |
| U6-NFR-P.2 | The product targets reported by the run: journal ≤ 90 s per day, answer ≤ 30 s per question, median and maximum each compared (BR-T4) | US-09, US-14, US-23 S2 |
| U6-NFR-P.3 | The final full run is made on the demo laptop (this Mac). The report and the Build and Test summary state that the CPU-only laptops are slower and cite the U3-U5 Build and Test timings measured on them | Q2 |
| U6-NFR-P.4 | Before the first timed job, one short warm-up call loads the model; its time is printed separately and not counted in any item | Q4 |
| U6-NFR-P.5 | File checks (BR-F1..F9) for both trips finish in under 2 s and run before any model call | Q10 |
| U6-NFR-P.6 | U6 tests add at most about 10 s to the default `pytest` run | Q9 |
| U6-NFR-P.7 | CI-1 adds no server request: a resumed job uses the existing `/jobs/{job_id}/fragment` poll (1 s) | FD CI-1 |

## 2. Reliability of the run

| ID | Requirement | Source |
|---|---|---|
| U6-NFR-R.1 | A failed organizer, journal or chat job is recorded with its error code; the run continues with the next item | FD failure paths |
| U6-NFR-R.2 | After 5 jobs in a row fail with `model_unavailable`, the run stops early, writes the results file with `"complete": false`, prints what finished, and exits 1 | Q11 |
| U6-NFR-R.3 | Ctrl+C stops the run without a results file or review sheets (exit 130) | BR-R6 |
| U6-NFR-R.4 | A problem in a sample, label or question file stops the run before any model call (exit 1) | Q10, BR-F |

## 3. Reproducibility and honesty of results

| ID | Requirement | Source |
|---|---|---|
| U6-NFR-RP.1 | The run uses the app's own model settings (no temperature or seed override), so it measures the product as users get it | Q3 |
| U6-NFR-RP.2 | One final full run is reported. When a metric lands within 5 percentage points of its target (or within 10% of a time target), the Build and Test summary says the result may change between runs | Q3 |
| U6-NFR-RP.3 | Every reported number can be traced to items in the results file (per note, per sentence, per answer) | BR-R2, domain entities §4 |
| U6-NFR-RP.4 | The report records model name, Ollama base URL, prompt set version, app commit, date and machine (OS, CPU, cores, memory) | US-23 S3, BR-R4 |

## 4. Privacy and security

Security Baseline is opted out; these are the U6-specific rules.

| ID | Requirement | Source |
|---|---|---|
| U6-NFR-S.1 | The run uses an in-memory database and place lookup off; it never reads or writes `data/` and never sends data outside the laptop (Ollama on localhost only) | BR-R1, NFR-2 |
| U6-NFR-S.2 | No host name, user name, home path or IP address appears in the console, results file or review sheets | BR-R5 |
| U6-NFR-S.3 | Sample data holds no real personal data; restaurants and shops have invented names | BR-S2 |
| U6-NFR-S.4 | Evaluation files are only parsed as JSON into Pydantic models; nothing in them is executed | NFR-3 |
| U6-NFR-S.5 | CI-1 stores only a job id, the question text and a start time in `sessionStorage` (this tab only) | FD FE-1 |

## 5. Usability of the command

| ID | Requirement | Source |
|---|---|---|
| U6-NFR-U.1 | One command with two options (`--part`, `--trip`) and `--verbose`; `--help` lists them | BR-R, Q5 |
| U6-NFR-U.2 | One progress line per item on stderr, for example `[organizer kyoto] batch 2/3 done 41.2 s` and `[qa 7/24] k-q07 done 12.3 s`; app logs at WARNING unless `--verbose` (INFO) | Q5 |
| U6-NFR-U.3 | The final report goes to stdout, one line per metric with value, fraction, target and PASS / MISS / NOT RUN | BR-R2 |
| U6-NFR-U.4 | A file-check failure lists every issue as `file: item: reason` | BR-F |

## 6. Maintainability

| ID | Requirement | Source |
|---|---|---|
| U6-NFR-M.1 | Evaluation code lives in `trip_journal/evaluation/`, with a thin `scripts/evaluate.py` entry point; ruff, ruff format and mypy strict cover it | Q7 |
| U6-NFR-M.2 | No new dependency (standard library for machine info) | Q8 |
| U6-NFR-M.3 | Scoring rules live in one module, so a rule change touches one place and its tests | Q7 |
| U6-NFR-M.4 | `evaluation/results/` is git-ignored except `final-*.json`; review sheets are committed only for the final run (`final-` prefix) | Q6 |

## 7. Testability (incl. PBT, Partial mode)

| ID | Requirement | Source |
|---|---|---|
| U6-NFR-T.1 | At least 80% line coverage of `trip_journal/evaluation/`; the file-check and scoring modules close to 100% | Q9, DoD |
| U6-NFR-T.2 | The default suite needs no Ollama: the runner is tested with `FakeLLMClient` scripts; the real-model run is manual (Build and Test) | BR-T3 |
| U6-NFR-T.3 | Property tests for the properties in business-rules "Testable Properties": round-trip of the label, question and results files (PBT-02); invariants of normalization, matching, ratios, organizer scoring and timing summaries (PBT-03) | PBT-02, PBT-03 |
| U6-NFR-T.4 | Generators are domain-shaped (trip skeleton → labels whose stops belong to the note's day; questions with backward `follows`; answers mixing ASCII, accented Latin and Chinese) and live in `tests/strategies.py` | PBT-07 |
| U6-NFR-T.5 | Hypothesis with the U1 profiles: `default` 100 examples, `ci` 500, `deadline=None`, `print_blob=True`; shrinking left on | PBT-08, PBT-09 |

## 8. Availability

Not applicable: a local command run by hand; nothing runs continuously.

## 9. Implementation notes for Code Generation (NFR Design skipped, Q12 A)

| ID | Note |
|---|---|
| N-1 | Build each app with `create_app(":memory:")` inside `TestClient`, as `scripts/check_u5_model.py` does; wait for jobs with `state.jobs.wait` through the client portal |
| N-2 | Warm-up: one chat request with `max_tokens` small enough to return quickly, or the cheapest existing model call; record its seconds as `warmup_s` |
| N-3 | Seed labels on app B through `repos.suggestions.save_batch(..., "evaluation-labels", "team-labels")` then `set_status(..., "accepted")`, mapping file ids to database ids |
| N-4 | Organizer stop and note ids come back as database ids; map them to file ids through `source_id` before scoring |
| N-5 | Machine info: `platform.system()`, `platform.release()` / `platform.mac_ver()`, `os.cpu_count()`; CPU name and memory from `sysctl -n machdep.cpu.brand_string hw.memsize` (macOS), the registry or `wmic` (Windows), `/proc/cpuinfo` and `/proc/meminfo` (Linux); any failure gives `unknown` |
| N-6 | App commit: `git rev-parse --short HEAD`, `unknown` on failure |
| N-7 | Consecutive-failure counter resets on any job that is not `model_unavailable` |
| N-8 | `.gitignore`: add `/evaluation/results/*` and `!/evaluation/results/final-*.json` |

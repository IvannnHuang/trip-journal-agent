# U6 Sample Data and Evaluation - Tech Stack Decisions

**Answers**: all 12 A (2026-12-08). U6 reuses the U1 stack; it adds no dependency.

| Area | Decision | Rationale | Source |
|---|---|---|---|
| Language | Python 3.12+ | same as the app | U1 |
| Entry point | `scripts/evaluate.py`, run as `uv run python -m scripts.evaluate` | same pattern as `scripts.check_u5_model` | Q7 |
| Code location | `trip_journal/evaluation/`: `files.py` (Pydantic models for labels and questions, BR-F checks), `scoring.py` (normalization, matching, organizer / grounding / Q&A scoring, timing summaries), `report.py` (console report, results file), `review.py` (review sheets), `runner.py` (apps, jobs, progress), `machine.py` (machine info) | testable, covered by mypy strict, ruff and coverage | Q7, U6-NFR-M.1 |
| App access | in-process `create_app(":memory:")` with FastAPI `TestClient`; the JSON API routes and the services | no server to start; same code path as users | C24, N-1 |
| Model | `qwen3:8b` through the app's settings and `openai` SDK against Ollama `/v1`; no temperature or seed override | measures the product as users get it | Q3 |
| File formats | JSON parsed into Pydantic v2 models with `extra="forbid"` | strict checks, clear errors, round-trip testable | BR-F, PBT-02 |
| Machine info | standard library `platform`, `os`, `subprocess` (read-only system queries) | no new dependency | Q8 |
| Text normalization | standard library `unicodedata` (NFKD, combining marks removed) and `str.casefold` | handles accents and case; keeps Chinese characters | BR-Q4 |
| Tests | pytest, `FakeLLMClient`, Hypothesis with the U1 profiles, shared `tests/strategies.py` | same as U1-U5 | PBT-09, Q9 |
| Frontend (CI-1) | plain JavaScript in `chat.js` and `journal.js`, browser `sessionStorage`; htmx `htmx.process` for the inserted polling element | no build step (U4 D-11) | FD CI-1 |
| Git | `evaluation/results/` ignored except `final-*.json` | only the final run is committed | Q6 |

## Dependencies

No change to `pyproject.toml` dependencies or `uv.lock`.

## NFR Design

Skipped (Q12 A): U6 adds no new NFR pattern. It reuses the app's job limits and one-job-at-a-time runner; the early stop after 5 consecutive `model_unavailable` failures and the warm-up are simple run rules, written as implementation notes N-1..N-8 in `nfr-requirements.md` §9.

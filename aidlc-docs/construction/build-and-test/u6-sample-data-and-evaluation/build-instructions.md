# Build Instructions (U6 Sample Data and Evaluation)

**Stage**: Build and Test, unit U6. Measured 2026-12-08 on the team's MacBook (macOS 27.2, Apple M3 Pro, 11 cores, 18 GB; Python via `uv`; Ollama 0.40.3 with `qwen3:8b` on the GPU). The U1-U5 build files (`../u1-foundation/` and the unit folders in `../`) still apply; this file lists only what U6 changes.

## What changed since U5
- **No new dependency.** `uv sync --frozen` unchanged.
- **No schema change.** The evaluation builds its own app on `:memory:`; it never opens `data/` (BR-R1).
- **New package** `trip_journal/evaluation/` (files, scoring, machine, report, review, runner) and **new command** `scripts/evaluate.py`.
- **New data**: `sample_data/trip_kyoto.json`, `sample_data/trip_taipei.json`, `evaluation/note_labels.json`, `evaluation/questions.json`.
- **Changed static files**: `chat.js`, `journal.js` (CI-1, resume a running job after a reload).
- **Lint scope**: `pyproject.toml` now excludes `aidlc-docs/` from ruff, so `ruff check .` and `ruff format --check .` cover the whole repo.

## Build steps
```bash
cd trip-journal-agent
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict trip_journal tests
```

## Run the evaluation (Ollama must be running with `qwen3:8b` pulled)
```bash
uv run python scripts/evaluate.py                              # full run: all parts, both trips
uv run python scripts/evaluate.py --part qa --trip kyoto       # one part, one trip
uv run python scripts/evaluate.py --part organizer --verbose   # app log lines on stderr
```
- Results: `evaluation/results/<UTC start>.json` (ignored by git, except `final-*`).
- Review sheets (full run only): `evaluation/manual_review/<trip>-<UTC start>.md` (ignored by git, except `final-*`).
- Exit codes: 0 run completed (targets met or not), 1 file / import / model problem, 2 bad arguments, 130 interrupted (BR-R6).

## Known warnings
- None. `ruff check .`, `ruff format --check .` and `mypy --strict trip_journal tests` are clean on the whole repo.

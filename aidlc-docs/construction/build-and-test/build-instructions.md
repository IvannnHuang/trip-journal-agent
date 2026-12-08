# Build Instructions (whole product, U1-U6)

**Stage**: final Build and Test of the whole product, 2026-12-08. Per-unit build files: `u1-foundation/`, `u2-import-and-timeline/`, `u3-note-organizer/`, `u4-daily-journal/`, `u5-trip-qa/`, `u6-sample-data-and-evaluation/`.

## Prerequisites
- **Build tool**: `uv` (measured with uv 0.13.6); Python 3.12 or newer (measured with 3.13.5; `requires-python` and mypy target 3.12).
- **Dependencies**: from `pyproject.toml` / `uv.lock` (45 packages resolved); no system libraries.
- **Model**: Ollama with `qwen3:8b` pulled (`ollama pull qwen3:8b`), for the AI features and the evaluation. The app runs without it (AI buttons disabled, Settings shows the model status).
- **System**: tested on macOS 27.2 (Apple M3 Pro, 18 GB, model on the GPU) and, for U1-U5, Windows 11 (15.7 GiB RAM, model mostly on the CPU). About 6 GB of free memory for the model.
- **Environment variables** (all optional):

| Variable | Default | Use |
|---|---|---|
| `TRIP_JOURNAL_PORT` | 8000 | web port |
| `TRIP_JOURNAL_DB` | `data/trip_journal.db` | SQLite file |
| `TRIP_JOURNAL_MODEL` | `qwen3:8b` | model name |
| `TRIP_JOURNAL_OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Ollama endpoint |
| `TRIP_JOURNAL_PLACE_LOOKUP` | off | `true` turns on the place-name lookup (OpenStreetMap); off keeps everything local |
| `TRIP_JOURNAL_LOG_LEVEL` | `INFO` | log level |

## Build steps
```bash
git clone <repo> && cd trip-journal-agent
uv sync --frozen                 # install the locked dependencies
uv lock --check                  # lock file matches pyproject.toml
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict trip_journal tests
```

## Run
```bash
ollama serve                     # if not already running
uv run trip-journal              # http://127.0.0.1:8000
```
Import `sample_data/trip_kyoto.json` or `sample_data/trip_taipei.json` from the Trips page to try the app.

## Verify (measured 2026-12-08)
- `uv sync --frozen`: "Checked 43 packages"; `uv lock --check`: "Resolved 45 packages".
- ruff: "All checks passed!"; ruff format: 194 files already formatted; mypy --strict: no issues in 139 source files.
- **Artifacts**: none; the app runs from source. The database is created on first start.

## Troubleshooting
- **Port in use**: set `TRIP_JOURNAL_PORT` (port 8000 was held by Docker / WSL on the Windows laptop in U1).
- **Model not available**: Settings shows reachable / installed; run `ollama pull qwen3:8b`. AI jobs fail with `model_unavailable` until it is.
- **`uv sync --frozen` fails**: the lock file is out of date; run `uv lock` and review the change.

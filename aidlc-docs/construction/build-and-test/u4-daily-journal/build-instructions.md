# Build Instructions (U4 Daily Journal)

**Stage**: Build and Test, unit U4. Measured 2026-11-28 on the team's Windows laptop (Python 3.13.14 in `.venv`, Ollama 0.40.18, auto-upgraded to 0.40.19 during the run, `qwen3:8b`). The U1-U3 build files (`../u1-foundation/` and the unit folders in `../`) still apply; this file lists only what U4 changes.

## What changed since U3
- **No new dependency.** `uv sync --frozen` unchanged.
- **New tables** `journals` and `journal_paragraphs`, created by the app's schema setup on start; no migration step for a fresh database.
- **Journal job** (`JobRunner`, kind `journal`): per-call limit `JOURNAL_CALL_TIMEOUT_S = 300` s, whole-job cap 1800 s.
- **New static file** `journal.js` (draft swap, autosave, keepalive save, focus moves, citation panel).

## Build steps
```powershell
Set-Location D:\documents\web\classes\INFO5940\trip-journal-agent
uv sync --frozen
uv run ruff check trip_journal tests
uv run ruff format --check trip_journal tests
uv run mypy --strict trip_journal tests
```
This run used `.venv\Scripts\python.exe -m <tool>` (same tools, no uv). Measured: ruff "All checks passed!", "118 files already formatted", mypy "no issues found in 111 source files".

## Run the app (Ollama must be running with `qwen3:8b` pulled)
```powershell
$env:TRIP_JOURNAL_PORT = "8791"; $env:TRIP_JOURNAL_DB = "$env:TEMP\bt-u4.db"; uv run trip-journal
```
Port 8765 is used by another local app on this laptop; do not use it. Measured: serves on `http://127.0.0.1:8791`.

## Known warnings
- `scripts/model_spike.py` and `spike_results/*` fail `ruff check .` (U1 spike files, out of scope). Scoped to `trip_journal tests` it is clean.
- pytest prints one `ResourceWarning: unclosed database`; source and fix in `unit-test-instructions.md`.

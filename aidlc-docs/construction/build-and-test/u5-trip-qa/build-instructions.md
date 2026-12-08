# Build Instructions (U5 Trip Q&A)

**Stage**: Build and Test, unit U5. Measured 2026-12-01 on the team's Windows laptop (Python 3.13.14 in `.venv`, Ollama 0.40.19, `qwen3:8b`). The U1-U4 build files (`../u1-foundation/` and the unit folders in `../`) still apply; this file lists only what U5 changes.

## What changed since U4
- **No new dependency.** `uv sync --frozen` unchanged.
- **No new table.** Chat history lives in the browser page and is sent with each question (validated server-side).
- **Chat job** (`JobRunner`, kind `chat`): per-call limit `CHAT_CALL_TIMEOUT_S = 240` s, job limit `CHAT_JOB_TIMEOUT_S = 600` s, `CHAT_MAX_STEPS = 4`, `CHAT_MAX_TOKENS = 512`, thinking off (`CHAT_REASONING_EFFORT = "none"`), all in `trip_journal/config.py`.
- **New prompt** `trip_journal/agent/prompts/chat.md` (chat v2, tool-first rule from #44).
- **New static file** `chat.js` (submit, polling, answer swap, citation buttons, collapsed trace, browser-side history).
- **New script** `scripts/check_u5_model.py`: real-model check on a throwaway in-memory database.

## Build steps
```powershell
Set-Location D:\documents\web\classes\INFO5940\trip-journal-agent
uv sync --frozen
uv run ruff check trip_journal tests
uv run ruff format --check trip_journal tests
uv run mypy --strict trip_journal tests
```
This run used `.venv\Scripts\python.exe -m <tool>` (same tools, no uv). Measured: ruff "All checks passed!", "133 files already formatted", mypy "Success: no issues found in 125 source files".

## Run the app (Ollama must be running with `qwen3:8b` pulled)
```powershell
$env:TRIP_JOURNAL_PORT = "8791"; $env:TRIP_JOURNAL_DB = "$env:TEMP\bt-u5.db"; uv run trip-journal
```
Or start the `.claude/launch.json` configuration `trip-journal-u5` (same port, deletes the temp database first). Port 8765 is used by another local app on this laptop; do not use it.

## Known warnings
- `scripts/model_spike.py` and `spike_results/*` fail `ruff check .` (U1 spike files, out of scope, left untouched). Scoped to `trip_journal tests` it is clean.
- `scripts/check_u5_model.py` is not in the lint scope either (same as the other scripts).
- No pytest warning this time (the U4 ResourceWarning was fixed after U4 Build and Test).

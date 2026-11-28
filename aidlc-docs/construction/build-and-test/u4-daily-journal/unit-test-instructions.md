# Unit Test Execution (U4 Daily Journal)

## Run
```powershell
uv run pytest --cov
$env:HYPOTHESIS_PROFILE = "ci"; uv run pytest tests/property    # about 12-13 min; run in the background
```
Tests marked `slow` are deselected by default; see `performance-test-instructions.md`.

## Results (2026-11-28)
| Run | Result |
|---|---|
| `pytest --cov` (unit + API + page + property, default profile) | **427 passed**, 4 deselected, 1 warning, 208 s; total coverage **98%** |
| `HYPOTHESIS_PROFILE=ci` property tests | **42 passed**, 754 s |

All tests use `FakeLLMClient`; no test calls Ollama. `journal.js` has no automated test; it is checked by hand in `integration-test-instructions.md`.

## The one warning (identified)
`ResourceWarning: unclosed database in <sqlite3.Connection>`, reported against `tests/api/test_journal_api.py::test_running_job_allows_edit`, but not caused by it.
- **Source**: `tests/api/test_jobs_api.py:29` (`test_finished_jobs_via_api_and_fragment`) calls `create_app(":memory:", ...)` and drives it through `httpx.ASGITransport`, which does not run the app's lifespan. The connection opened in `trip_journal/main.py:56` is closed only in the lifespan, so it leaks and the garbage collector warns during whichever test runs next.
- **Proof**: `create_app` then `del` + `gc.collect()` gives the same warning, allocated at `main.py:56` / `data/db.py:19`; running the jobs and journal API files together reproduces it on a different test.
- **Impact**: test-only; the app's real start-up runs the lifespan. Not fixed in this stage (a one-line close in that test needs the owner's OK).

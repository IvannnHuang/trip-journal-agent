# Unit Test Execution (U5 Trip Q&A)

## Run
```powershell
uv run pytest --cov
$env:HYPOTHESIS_PROFILE = "ci"; uv run pytest tests/property    # about 12-13 min; run in the background
```
Tests marked `slow` are deselected by default; see `performance-test-instructions.md`.

## Results (2026-12-01)
| Run | Result |
|---|---|
| `pytest --cov` (unit + API + page + property, default profile) | **493 passed**, 4 deselected, 0 warnings, 192.5 s; total coverage **98%** |
| `HYPOTHESIS_PROFILE=ci` property tests | **47 passed** (run earlier on 2026-12-01 in the Code Generation session; not repeated here, no code changed since) |

## U5 module coverage
| Module | Coverage | Lines not covered |
|---|---|---|
| `trip_journal/agent/chat.py` | 99% | branch `156->exit` |
| `trip_journal/agent/chat_tools.py` | 95% | 79, 97, 114 |
| `trip_journal/api/chat.py` | 95% | 35 |
| `trip_journal/services/chat.py` | 98% | 126-127 |

All tests use `FakeLLMClient`; no test calls Ollama. The F-1 re-ask (`needs_lookup`, `RETRY_NOTE`) is covered in `tests/unit/test_chat_agent.py` and `tests/unit/test_chat_service.py`. `chat.js` has no automated test; it is checked by hand in `integration-test-instructions.md`.

## If a test fails
1. Re-run the one file with `-x -vv` to see the first failure.
2. `tests/unit/test_chat_agent.py`, `tests/api/test_chat_api.py` and `tests/strategies.py` use `RETRY_NOTE` or the exemption sentence "That is not in your records."; changing either in code means updating those tests too.
3. Fix the code, then re-run the full suite.

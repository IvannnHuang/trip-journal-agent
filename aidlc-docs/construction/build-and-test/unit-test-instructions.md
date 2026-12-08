# Unit Test Execution (whole product, U1-U6)

## Run
```bash
uv run pytest --cov=trip_journal                                  # unit + agent + API + page + property
HYPOTHESIS_PROFILE=ci uv run pytest tests/property                # 500 examples per property
uv run pytest -m slow                                             # speed checks (deselected by default)
```
No test calls Ollama: agent and evaluation tests use `FakeLLMClient` or a scripted fake; Ollama status uses a mock HTTP transport.

## Results (2026-12-08, macOS, Apple M3 Pro)
| Run | Result |
|---|---|
| `pytest --cov=trip_journal -W error::ResourceWarning` | **568 passed**, 4 deselected, 0 warnings, 59.5 s; coverage **97%** (4,940 statements, 944 branches) |
| `HYPOTHESIS_PROFILE=ci pytest tests/property` | **55 passed**, 171.4 s |
| `pytest -m slow` | **4 passed** (P.1-P.5 import and review speed) |

## Test layout
| Folder | What |
|---|---|
| `tests/unit/` | domain rules, services, prompts, evaluation scoring and files |
| `tests/agent/` | agent loop, organizer / journal / chat agents, evaluation runner, all with fakes |
| `tests/api/` | JSON API and pages through FastAPI `TestClient` |
| `tests/property/` | Hypothesis properties (PBT extension) and two stateful tests |
| `tests/perf/` | `slow` speed checks |

## Lowest coverage
| Module | Coverage | Why |
|---|---|---|
| `evaluation/machine.py` | 66% | Linux and Windows branches; the tests ran on macOS |
| `pages/render.py` | 73% | template helpers used only by rare error pages |
| `main.py` | 82% | process start-up (`run()`), covered by the browser checks |
| `data/db.py` | 88% | file-database paths; tests use `:memory:` |

## If a test fails
Re-run the file with `-x -vv`; per-unit notes are in each unit folder's `unit-test-instructions.md`.

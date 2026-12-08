# Unit Test Execution (U6 Sample Data and Evaluation)

## Run
```bash
uv run pytest --cov=trip_journal
HYPOTHESIS_PROFILE=ci uv run pytest tests/property/test_evaluation_props.py
```
Tests marked `slow` are deselected by default (see the U1-U5 performance files). No test calls Ollama: the runner tests use a scripted fake model.

## Results (2026-12-08)
| Run | Result |
|---|---|
| `pytest --cov=trip_journal` (unit + agent + API + page + property, default profile) | **563 passed**, 4 deselected, 61 s; total coverage **97%** |
| `trip_journal/evaluation/` coverage | **94%** (target 80%, U6-NFR-T.1) |
| U6 properties, `ci` profile | **8 passed** (Code Generation session, 2026-12-08) |
| After the fix round (#52) | **568 passed**, 4 deselected; `ci` profile for evaluation, organizer, chat and journal properties: 21 passed; the new runner test fails without its fix |
| `ruff check .`, `ruff format --check .`, `mypy --strict trip_journal tests` | clean |

## U6 module coverage
| Module | Coverage | Not covered |
|---|---|---|
| `files.py` | 99% | read errors of the loaders |
| `scoring.py` | 99% | normalization fallback after 4 rounds |
| `report.py` | 97% | a few branches of the console layout |
| `runner.py` | 96% | Ctrl-C path, warm-up exception text |
| `review.py` | 92% | sheet lines for failed days |
| `machine.py` | 66% | Linux and Windows branches (the tests run on macOS) |

## If a test fails
1. Re-run the one file with `-x -vv`.
2. `tests/unit/test_sample_data.py` reads the committed sample trips, labels and questions: a change to those files must keep the file checks passing.
3. `tests/agent/test_evaluation_runner.py` scripts the fake model by prompt shape (organizer by `response_format`, chat by the user messages); a prompt change that alters those shapes needs the fake updated.

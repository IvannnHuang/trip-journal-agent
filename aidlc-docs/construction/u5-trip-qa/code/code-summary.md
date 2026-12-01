# U5 Trip Q&A - Code Summary

**Stage**: Code Generation complete (approved 2026-12-01T19:18:23Z). Build and Test next.
**Plan**: `aidlc-docs/construction/plans/u5-trip-qa-code-generation-plan.md` (17/17 steps ticked)
**Who**: Claude wrote `chat.md` (step 5), reviewed C1 and C2, and made the F-1 fix (#44). Codex implemented C1 (backend) and C2 (Ask page) plus the review fixes (#43) in worktrees; applied to main after owner OK. C1, C2 and #43 committed in 24f49c7; #44 not committed yet.
**Tags**: `ADDED / CHANGED [PROMPT #42]` (C1, C2), `[PROMPT #43]` (review fixes), `[PROMPT #44]` (F-1, count text, spacing).

## Application code (`trip_journal/`)
| Area | Files | Role |
|---|---|---|
| `agent/` | `chat.py`, `chat_tools.py`, `prompts/chat.md` (new); `llm.py`, `loop.py` (changed) | `ChatRequest` / `ChatTurn`, day index, `trim_history`, `history_citations`, `ChatAgent` with one re-ask (#44); `list_rated_notes`, `cap_tool_result`, `CappedRegistry`, chat-only offline `lookup_place`; `max_tokens` + `finish_reason`, `AgentOutputCutError`; tool log names only registered tools |
| `services/` | `chat.py` (new); `errors.py`, `trips.py` (changed) | `ChatService.start_question` / `answer_now`, grounding with exemption, progress texts, `chat.end` count-only log; `bad_question` / `bad_history` / cut errors |
| `data/`, `domain/`, `places/` | `suggestions.py`, `views.py`, `lookup.py` (changed) | `list_rated`; `AnswerView`; read-only name lookup for chat |
| `api/` | `chat.py` (new); `deps.py` (changed) | `POST /api/trips/{id}/chat` → 202 job; 404 / 422 / 429 / 503 |
| `pages/` | `chat.py`, `static/chat.js`, `templates/chat/{page,answer,error}.html`, `_partials/chat_failed.html` (new); `render.py`, `static/app.css`, `_partials/{job_progress,journal_trace,journal_count}.html`, `days/day.html`, `trips/overview.html` (changed) | Ask page, answer / failed / error fragments, progress with elapsed seconds, Ask links, bounded browser history, polling retries |
| root | `main.py`, `config.py` (changed) | `ChatService` wiring, `JobView("chat/answer.html")`, chat constants |

`scripts/check_u5_model.py` (new, #43): repeatable real-model check on throwaway sample data (6 cases).

## Decisions
D-1..D-12 implemented as in the plan. Deviations and additions:
| ID | Change |
|---|---|
| Cancel | Deferred by owner (audit "C2 Cancel Deviation"): U1 has no job cancel; job still capped at 600 s, Ask disabled while running |
| F-1 (#44) | Real model answered a day question with no tool and invented places. Fix: prompt rule "for a new question, always call a tool first" + `needs_lookup` re-ask once (`RETRY_NOTE`) when a no-tool reply has no citations or cites ids not in history, using only the steps left. Exact exemption sentence is never re-asked |
| Count text (#44) | "1 unsupported sentence" (singular) on Ask and journal pages; FD said "N unsupported sentences" |
| Spacing (#44) | `#ask-form` top margin 1.5rem |
| B&T fix (#46) | `chat.md` v3 (place names via stops, ratings only from `list_rated_notes`, no unsupported facts, no exemption after a full answer); `needs_lookup` now also re-asks a no-tool exemption sentence once (replaces the F-1 rule "exemption is never re-asked") |
| B&T fix (#47) | `search_notes` also returns notes of stops whose name contains a query word (3+ characters, case and accents ignored), after the text matches, capped at `limit` (finding 2) |

## Tests
| Check | Result (main working tree, 2026-12-01) |
|---|---|
| `pytest --cov=trip_journal` | 493 passed, 4 deselected; total 98%; `agent/chat.py` 99%, `chat_tools.py` 95%, `api/chat.py` 95%, `services/chat.py` 98% |
| `HYPOTHESIS_PROFILE=ci pytest tests/property` | 47 passed (P-1..P-5 chat + earlier units), 658 s |
| `ruff check`, `ruff format --check`, `mypy --strict trip_journal tests` | clean |
| Browser, real model qwen3:8b, port 8791 | day-1 question: `list_day_stops`, 4 real stops cited, 0 unsupported, 84 s; follow-up: re-asked once then `get_stop_notes`, 0 unsupported, 36 s; Clear, citation buttons, unsupported mark, collapsed trace, progress text with seconds: pass |

New test files: `tests/unit/test_chat_{agent,history,prompt,request,service,tools}.py`, `tests/property/test_chat_props.py`, `tests/api/test_chat_{api,pages}.py`. Changed: `tests/agent/test_loop.py`, `tests/api/test_{jobs_api,trip_pages,journal_pages}.py`, `tests/conftest.py`, `tests/strategies.py`, `tests/fixtures/organizer.py`, `tests/unit/test_organizer_call.py`.

## Carried to Build and Test
- Real-model smoke check: `python -m scripts.check_u5_model` (6 cases); speed P.1 / P.2 against ≤ 180 s / ≤ 300 s.
- Follow-up "What did I think of the museum?" gave the rating plus the exemption sentence; check whether the note text was really empty or the model under-answered.
- Re-ask costs one extra model call (about 25-50 s) when it fires.
- `chat.js` has no automated test; browser checks cover it.
- Not yet checked: reload during a running chat job (likely loses the progress view, like U4 J10).

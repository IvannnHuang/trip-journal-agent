# U5 Trip Q&A - Code Generation Plan

**Unit**: U5 Trip Q&A (owner Ivan Huang, reviewer Zarif Karim)
**Stories**: US-14 ask a question with cited answer, US-15 follow-up in the same conversation, US-16 "That is not in your records." (`aidlc-docs/inception/application-design/unit-of-work-story-map.md`, U5 rows); US-20 failure display (U1 story, U5 page)
**Inputs**: `construction/u5-trip-qa/functional-design/` (4 files: CR-1..CR-20, P-1..P-4, IC-1..IC-6), `construction/u5-trip-qa/nfr-requirements/` (2 files: U5-NFR-*, N-1..N-8, IC-7, P-5), U4 code summary, existing code under `trip_journal/` and `tests/`
**Status**: Part 1 written 2026-11-28T14:56:19Z; approved by owner 2026-11-28T14:59:13Z ("Approve plan"). This plan is the single source of truth for Part 2.
**Layout**: monolith package `trip_journal/` + `tests/` (U1 D-1). No new runtime or dev dependency (U5-NFR-M.3). **No schema change** (nothing about a conversation is stored, CR-20).

Legend: **[U1]** / **[U2]** / **[U3]** / **[U4]** = the step edits a file that unit created (modify in place). Every other path is new. **Who**: `Codex` = implemented by Codex in its own worktree via the `codex` skill (default implementer, owner rule); `Claude` = done in the main chat. Claude reviews every Codex diff, re-runs the key tests and applies to main only after owner OK. Commands use `.venv\Scripts\python.exe -m ...`; manual runs use `TRIP_JOURNAL_PORT=8791`.

## Unit context

| Item | Value |
|---|---|
| Depends on | U1 `AgentLoop`, `ToolRegistry` + five tools, `ToolContext`, `LLMClient` / `FakeLLMClient`, `JobRunner.start(kind, work, timeout_s)`, `PromptLibrary`, `grounding.check_text(..., allow_not_in_records=True)`, `strip_think`, error mapping, job fragment and `JobView` registry; U2 day list (`TripService`), trip page, day page; U3 `note_suggestions` + `data/suggestions.py`; U4 `SentenceView`, `sentence_html`, `_partials/journal_trace.html`, citation panel route and `_partials/citation_panel.html`, `ToolCallRecord.group` |
| Owns | `ChatAgent`, `ChatService`, chat registry + `list_rated_notes`, chat API, Ask page and fragments, `chat.js` |
| Interfaces | IC-1..IC-7 plus D-1..D-12 below |
| Used later by | U6 (evaluation calls `ChatService.answer_now`, demo questions) |
| Not in scope | storing conversations; streaming (CR-19); `num_ctx` (C.4) |

## Deviations and decisions

| ID | Item | Decision | Why |
|---|---|---|---|
| D-1 | **[U1]** `LLMClient` / `LLMReply` (IC-7, N-2) | `chat(..., max_tokens: int \| None = None)` on the Protocol, `OllamaClient` (passes `max_tokens` only when set) and `FakeLLMClient` (records it; scripted replies may set `finish_reason`). `LLMReply.finish_reason: str \| None = None`, filled from the SDK choice | Backward compatible; existing callers unchanged |
| D-2 | **[U1]** `AgentLoop` (IC-7, N-2) | New `max_tokens: int \| None = None`, forwarded by `_call`. When `max_tokens` is set and a reply has `finish_reason == "length"`, raise new `AgentOutputCutError` (subclass of the U1 step-limit error family, mapped to "The agent could not finish"); trace kept. Default `None` = no check, so U1/U3/U4 runs are byte-identical | P.6, T.6; one place for the check |
| D-3 | Tool-result cap (C.1, C.2, N-4) | Pure `cap_tool_result(items, max_chars) -> (json_text, kept_items)` in new `trip_journal/agent/chat_tools.py`. Chat runs use `CappedRegistry` (wraps a `ToolRegistry`; `execute` re-serialises list results through the cap and sets `returned_ids` from `kept_items` only). Journal / organizer registries untouched | Cap only in chat; known ids only from sent items |
| D-4 | `list_rated_notes` (IC-3, CR-15..CR-17) | `ListRatedNotesArgs`, `RatedNoteView` and the tool fn in `agent/chat_tools.py`; `chat_registry()` = `default_registry()` + `list_rated_notes`, wrapped by D-3. **[U3]** `data/suggestions.py` gains `SuggestionRepository.list_rated(trip_id, min_rating, limit)`: one SELECT joining `notes`, `status IN ('accepted','edited')`, final values (`f_*` if edited else `s_*`), non-null rating, `ORDER BY rating DESC, time_local, note_id` | CR-15, CR-16 |
| D-5 | Step 0 day index (Q4) | `build_day_index(trip_name, days) -> TripDayIndex` and `render_day_index(index) -> str` (pure) in new `trip_journal/agent/chat.py`; data from the U2 day list. One trace row `ToolCallRecord(step=0, group="prefetch", tool="trip_days", returned_ids=[])`. Holds no citable ids | FD §1 step 3 |
| D-6 | History (CR-4..CR-7, IC-1) | `trim_history(history, keep=6, answer_chars=600) -> list[ChatTurn]` pure in `agent/chat.py`. `ChatRequest` validator does CR-3..CR-6 (drop oldest beyond 20 before the alternation check, so a long valid history is not an error) | P-1 |
| D-7 | Known ids (CR-10, C.2) | `known = ids from CappedRegistry returned_ids of this run ∪ (citations parsed from history assistant turns ∩ TripRepository.known_citation_ids(trip_id))` | CR-10; trip scope SP.2 |
| D-8 | Prompt (FD §6, N-8, SP.3) | New `trip_journal/agent/prompts/chat.md` (version header). System message = `chat.md` + `_shared_tool_data.md` (PromptLibrary default) + rendered day index, built once per run and identical across its calls. Written by Claude (wording drives grounding quality) | N-8 |
| D-9 | Run settings (N-1, N-3) | `AgentLoop(chat_registry, max_steps=4, reasoning_effort="none", call_timeout_s=request_timeout_s=240.0, max_tokens=512)`; job started with `timeout_s=600.0`. Prompt size check before each call (N-5): one WARNING `chat.prompt_large chars=<n>` per run at most | P.1, P.2, P.5, P.6, C.3 |
| D-10 | Empty / cut answer (CR-14, R.2) | `strip_think` + trim; empty, `step_limit` or D-2 cut → job `failed` with message "The agent could not finish" and the trace in the job error payload (U4 failed-job pattern) | CR-14 |
| D-11 | Log line (L.1, L.2, N-7) | `chat.end trip_id history_messages question_chars steps tools sentences unsupported_count duration_ms outcome` in a `finally`; never question, answer, history or tool text | CR-20 sharpened |
| D-12 | Pages (FD frontend) | `JobView("chat/answer.html")` for kind `chat` (IC-6). Progress text per FD §3 + elapsed seconds computed in the fragment from the job start time (N-6). `pages/static/chat.js` (no build step) appends exchanges with `data-history-ok="true"` to the hidden history input, Clear, Ctrl+Enter, focus back to the textarea. Trace and citation panel reuse U4 partials | FD §3, U.1 |

## Steps

### A. U1 edits (backend, Codex C1)
- [x] 1. **[U1]** `trip_journal/config.py` - `CHAT_MAX_STEPS = 4`, `CHAT_REASONING_EFFORT = "none"`, `CHAT_CALL_TIMEOUT_S = 240.0`, `CHAT_JOB_TIMEOUT_S = 600.0`, `CHAT_MAX_TOKENS = 512`, `CHAT_TOOL_RESULT_MAX_CHARS = 3000`, `CHAT_PROMPT_WARN_CHARS = 12000`, `CHAT_HISTORY_MESSAGES = 6`, `CHAT_HISTORY_ANSWER_CHARS = 600`, `CHAT_MAX_INCOMING_MESSAGES = 20`, `CHAT_MAX_MESSAGE_CHARS = 2000`, `CHAT_MAX_QUESTION_CHARS = 500` (N-1, FD §5, M.1). *(Codex, C1)*
- [x] 2. **[U1]** `trip_journal/agent/llm.py` - D-1. **[U1]** `trip_journal/agent/loop.py` - D-2 (`max_tokens`, `AgentOutputCutError`). **[U1]** `trip_journal/services/errors.py` - map `AgentOutputCutError` like the step-limit error; `bad_question` / `bad_history` 422 messages (CR-3, CR-4). *(Codex, C1)* — P.6

### B. Domain, tools and agent (Codex C1, prompt by Claude)
- [x] 3. **[U3]** `trip_journal/data/suggestions.py` - `list_rated` (D-4). *(Codex, C1)* — US-14 S3, CR-15, CR-16
- [x] 4. `trip_journal/agent/chat_tools.py` - `ListRatedNotesArgs` (1-5, 1-20, `extra="forbid"`), `RatedNoteView` (note text cut with U1 `truncate_text`), `list_rated_notes`, `cap_tool_result` and `CappedRegistry` (D-3), `chat_registry()` (D-4). Journal registry unchanged (CR-17). *(Codex, C1)* — C.1, C.2
- [x] 5. `trip_journal/agent/prompts/chat.md` - FD §6 rules: one trip only, day list maps "day N" to a date, usually one tool step, tool choice hints incl. `list_rated_notes`, English 1-4 sentences each cited, names quoted as written, earlier answers reusable, exact sentence `That is not in your records.` for missing facts (also the missing part of a partial answer), no general knowledge or other trips; two worked examples (cited answer, partial answer with the exemption). *(Claude, before C1)* — US-14, US-16, CR-11, CR-12, CR-18
- [x] 6. `trip_journal/agent/chat.py` - `ChatTurn`, `ChatRequest` (D-6, P-3), `DayEntry`, `TripDayIndex`, `build_day_index`, `render_day_index` (D-5), `trim_history` (D-6), `history_citations` (D-7), `ChatAnswer` (`text`, `trace`, `stopped_reason`, `known_ids`), `ChatAgent.answer(context, day_index, history, question, on_step)`: messages = system (D-8) + trimmed history + question; one `AgentLoop` run with D-9 settings; prompt-size warning; `strip_think`; empty → D-10 error. *(Codex, C1)* — US-14, US-15, CR-7, CR-9, CR-14

### C. Service, API and wiring (Codex C1)
- [x] 7. `trip_journal/services/chat.py` - `ChatService.start_question(trip_id, request) -> JobRef` (IC-4: 404 trip → 503 model → 429 busy → `JobRunner.start("chat", work, timeout_s=CHAT_JOB_TIMEOUT_S)`), `answer_now(trip_id, request, on_step) -> AnswerView` (FD §1 steps 3-8, for U6 and tests), grounding with D-7 known ids and `allow_not_in_records=True` → U4 `SentenceView` list, `unsupported_count`, `history_ok=True` (IC-2); progress texts FD §3 through `on_step`; D-11 log line. **[U2]** `trip_journal/domain/views.py` - `AnswerView` (`question`, `text`, `sentences`, `unsupported_count`, `trace`, `history_ok`). *(Codex, C1)* — US-14..US-16, CR-1, CR-2, CR-10..CR-13, CR-20
- [x] 8. `trip_journal/api/chat.py` - `POST /api/trips/{id}/chat` body `ChatRequest` → 202 `JobRef`; 404, 422 `bad_question` / `bad_history`, 429 `busy`, 503 `model_unavailable` (FD errors table, U4 D-1 keeps 429). **[U1]** `api/deps.py` - `AppState.chat`; **[U1]** `main.py` - build `ChatService`, register `JobView("chat/answer.html")` for kind `chat` (IC-6), include routers. *(Codex, C1)*

### D. Pages, templates, static (Codex C2)
- [x] 9. `trip_journal/pages/chat.py` - `GET /trips/{id}/ask` (page, 404 not-found page), `POST /trips/{id}/ask` (form `question`, `history` JSON → progress fragment or error fragment 422 / 429 / 503; question kept on error). *(Codex, C2)* — US-14, US-15
- [x] 10. Templates (English text exactly as frontend-components.md; Jinja autoescape; the only `|safe` is `sentence.text_html`, SP.4): `chat/page.html` (header with trip name + back link, `#conversation` `aria-live="polite"`, `#ask-job`, AskForm with 500-char textarea, Ask, Clear, hidden `history` input, `aria-describedby` error line), `chat/answer.html` (UserMessage + AnswerMessage: sentences with citation buttons "Source: stop 21", unsupported wrapper with visible "(unsupported)" text + style (CR-13, U.2), UnsupportedNote only N > 0, collapsed TraceDetails reusing **[U4]** `_partials/journal_trace.html`; attributes `data-history-ok`, `data-question`, `data-answer`), `_partials/chat_failed.html` (FailedMessage + trace, `data-history-ok="false"`). **[U1]** `_partials/job_progress.html` - chat progress text + elapsed seconds (D-12, N-6), Cancel kept. **[U2]** trip overview and `days/day.html` - "Ask about this trip" link. **[U1]** `pages/static/app.css` - message list, unsupported wrapper only. New `pages/static/chat.js` (D-12). *(Codex, C2)* — US-14..US-16, US-20 **Deviation:** Cancel deferred (owner, see audit "C2 Cancel Deviation"; U1 has no job cancel); count text singular "1 unsupported sentence" (#44, also journal page).
- [x] 11. `data-testid` values exactly as FD §7: `ask-form`, `ask-question`, `ask-submit`, `ask-clear`, `conversation`, `answer`, `answer-unsupported`, `answer-trace`, `answer-failed`; plus `ask-link` on trip and day pages. Tests assert each. *(Codex, C2)*

### E. Tests (FakeLLMClient only, never real Ollama, U5-NFR-T.1)
- [x] 12. **[U1]** `tests/strategies.py` (PBT-07, T.3): history lists valid and invalid (roles, lengths 0-2,100 chars, 0-25 messages); answer texts built from sentences with known / unknown citations and the exact or near-exact exemption sentence (extra space, no period, lower case); suggestion rows (status × rating × edited values); tool-result item lists for the cap. **[U1]** `tests/conftest.py` - chat fixtures: trip with 3 days, reviewed ratings (accepted, edited, pending, rejected), a second trip for scope tests. *(Codex, C1)*
- [x] 13. Unit tests *(Codex, C1)*: `tests/unit/test_chat_request.py` (CR-3..CR-6 accept / reject cases, 21 messages drops oldest), `test_chat_history.py` (`trim_history` examples, 600-char cut with `…`), `test_chat_tools.py` (`list_rated_notes` status / final-value / sort / bad args → tool argument error; `cap_tool_result` drop-from-end + `truncated`; `CappedRegistry` `returned_ids` only kept items; journal registry has no `list_rated_notes`), `test_chat_prompt.py` (chat.md holds exemption sentence, citation rule, day-list rule; system message stable across calls N-8), `test_chat_agent.py` (FD scripted tests: cited day answer US-14 S1; search answer S2; ratings answer S3; follow-up uses history ids US-15 S1; exemption not flagged US-16; mixed answer CR-12; trip scope: other trip's id unsupported, other-trip question gets exemption; step limit; empty answer; `finish_reason="length"` → cut error T.6; calls record `reasoning_effort="none"`, `timeout_s=240`, `max_tokens=512`; step-0 trace row; prompt-size WARNING once), `test_chat_service.py` (pre-check order 404 / 503 / 429, job timeout 600 s, `AnswerView` fields, progress texts, `chat.end` line holds counts only and no question / answer text L.2, nothing written to the database R.5). **[U1]** `tests/agent/test_loop.py` - D-2 defaults unchanged, `max_tokens` passed, cut check only when set; `tests/agent/test_llm.py` or existing LLM tests - D-1 Ollama passes `max_tokens` only when set.
- [x] 14. API / page tests *(Codex, C2)*: `tests/api/test_chat_api.py` (status codes above, 202 then job result with `AnswerView`, bad history 422), `tests/api/test_chat_pages.py` (empty page, 404 page, progress fragment with step text + elapsed seconds + Cancel, answer fragment with citation buttons, unsupported wrapper + "(unsupported)" text, note shown only N > 0, trace collapsed, failed fragment with trace and `data-history-ok="false"`, 422 / 429 / 503 fragments keep the question, `<script>` in question, history and note text shown escaped, all test ids), **[U2]** `tests/api/test_trip_pages.py` (Ask link). **Deviation:** no Cancel assertion (Cancel deferred).
- [x] 15. Property tests *(Codex, C1)*: `tests/property/test_chat_props.py` - P-1 `trim_history`, P-2 grounding exemption vs non-exempt sentences, P-3 `ChatRequest` JSON round trip (PBT-02), P-4 `list_rated` sorted and only accepted / edited rows, P-5 `cap_tool_result` (≤ 3,000 chars, valid JSON, items a prefix, `truncated` exactly when items dropped). U1 profiles `dev` / `ci` reused (PBT-08, T.2).

### F. Verify and record
- [x] 16. *(Claude)* Review each Codex diff (C1 then C2) against this plan and the FD / NFR rules; `.venv\Scripts\python.exe -m pytest --cov=trip_journal` (U5 modules ≥ 80%, M.2), `HYPOTHESIS_PROFILE=ci` property run in background, `ruff check trip_journal tests`, `ruff format --check trip_journal tests`, `mypy --strict trip_journal tests`; all 427 earlier tests still pass. Browser check on `TRIP_JOURNAL_PORT=8791` with FakeLLM demo data (ask, follow-up, Clear, reload clears, citation panel, failed answer). `scripts/model_spike.py` and `spike_results*` left untouched. **Result 2026-12-01:** 493 passed, 4 deselected, cov 98% (U5 modules 95-99%); ruff, format, mypy --strict clean. Browser with the real model (qwen3:8b) instead of FakeLLM: found F-1 (no-tool invented answer), fixed in #44 (tool-first prompt rule + one re-ask); recheck: day-1 question calls `list_day_stops`, 4 real stops cited, 0 unsupported (84 s); follow-up re-asked once then `get_stop_notes`, 0 unsupported (36 s); Clear, citation buttons, unsupported mark, trace pass. Failed answer covered by page tests.
- [x] 17. *(Claude)* `aidlc-docs/construction/u5-trip-qa/code/code-summary.md` (modified vs created files, D-1..D-12, test counts, coverage, items for Build and Test); tick this plan and the U5 stories; `aidlc-state.md`; `audit.md`; PROMPT_LOG entries; `ADDED [PROMPT #n]` / `CHANGED [PROMPT #n]` tags in code.

## Codex dispatch

| Batch | Steps | Branch / worktree | Returns |
|---|---|---|---|
| C1 backend | 1-4, 6-8, 12, 13, 15 (needs step 5 prompt first) | own worktree, branch `codex/u5-backend` | diff, `pytest` + `ruff` + `mypy` output |
| C2 frontend | 9-11, 14 | own worktree from the C1 result, branch `codex/u5-frontend` | diff, test output, screenshots of empty / running / answered / follow-up / unsupported / failed / citation panel states |

Claude does steps 5, 16, 17. Order: 5 → C1 → review → C2 → review → 16 → 17. Each Codex brief names this plan, the step numbers, the FD / NFR files and the commands above, so it is self-contained. If Codex is out of quota, ask the owner (continue on Claude Sonnet or wait), per owner rule.

## Story traceability

| Story | Steps |
|---|---|
| US-14 cited answer (day, search, ratings) | 3, 4, 5, 6, 7, 8, 9, 10, 13, 14 |
| US-15 follow-up | 6 (D-6, D-7), 7, 10 (`chat.js` history), 13, 14 |
| US-16 not in your records | 5, 7 (exemption), 13, 15 (P-2) |
| US-20 clear failure (U5 page) | 2 (D-2), 6 (D-10), 7, 10 (`chat_failed.html`), 13, 14 |

## FD / NFR rule coverage

| Rules | Steps |
|---|---|
| CR-1, CR-2, S.1, SP.2 | 7, 13 |
| CR-3..CR-8, SP.5 | 6, 10 (CR-8 in `chat.js`), 13, 14 |
| CR-9, P.1, P.2, P.5, P.6 | 1, 2, 6, 13 |
| CR-10..CR-13, C.2 | 4, 6, 7, 13, 15 |
| CR-14, R.2 | 6, 13 |
| CR-15..CR-17 | 3, 4, 13, 15 |
| CR-18, CR-19 | 5, 10 |
| CR-20, L.1, L.2, R.5 | 7, 13 |
| C.1, C.3, C.4 | 4, 6, 13, 15 |
| U.1, U.2, SP.4 | 10, 14 |
| IC-1..IC-7 | 6 (IC-1), 7 (IC-2, IC-4), 3-4 (IC-3), 6 (IC-5), 8 (IC-6), 2 (IC-7) |

## PBT mapping

| Rule | Property | Test |
|---|---|---|
| PBT-02 round trip (blocking) | P-3 `ChatRequest` JSON round trip | test_chat_props |
| PBT-03 invariants (blocking) | P-1, P-2, P-4, P-5 | test_chat_props |
| PBT-07 generators (blocking) | step 12 strategies | - |
| PBT-08 shrinking / repro (blocking) | U1 profiles, `print_blob=True`, `deadline=None` | - |
| PBT-09 framework (blocking) | Hypothesis (U1) | - |

## Build and Test items (not Code Generation)
Manual smoke check T.5 on the minimal sample trip (6 questions: day, search, ratings, follow-up, not-in-records, other trip; record time, steps, unsupported sentences, invented facts, exemption use); speed P.3 / P.4 measured on this laptop (30 s miss expected, recorded as known limit); P.7 non-model timings once on the reference large trip; browser checks from FD frontend §4-§5. Manual runs use `TRIP_JOURNAL_PORT=8791`.

## Owner answers (Part 1)
- 2026-11-28T14:59:13Z: "Approve plan" - plan approved as written (D-1..D-12, Codex C1/C2 split).

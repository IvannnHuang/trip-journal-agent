# U5 Trip Q&A - Tech Stack Decisions

**Stage**: Construction - NFR Requirements (plan step 5)
**Source**: U1 / U3 / U4 `tech-stack-decisions.md`, `trip_journal/agent/llm.py`, `trip_journal/agent/loop.py`, `trip_journal/config.py`, plan answers Q1-Q5, Q10-Q12 (all A, owner, 2026-11-28T14:38:48Z)
**Scope**: U5 adds **no new runtime or dev dependency** (Q11 A). This file records the model-call choices and what U5 reuses. Implementation notes N-1..N-8 are in `nfr-requirements.md` §9.

---

## 1. Model call

| Decision | Value | Evidence / reason |
|---|---|---|
| Model | `qwen3:8b` (U1 default) | U1 NFR Q1 A |
| Endpoint | Ollama `/v1` through the `openai` SDK (`OllamaClient`, U1) | U1 |
| Call style | App step 0 day index (no model call), then `AgentLoop(max_steps=4)` with the chat registry (U1 tools + `list_rated_notes`) | CR-9, CR-17 |
| Thinking | Off: `reasoning_effort="none"` (`CHAT_REASONING_EFFORT`) through the existing `AgentLoop` argument | Q3 A; U4: thinking on about 3x slower, no grounding gain |
| Per-call limit | 240 s (`CHAT_CALL_TIMEOUT_S`), `asyncio.timeout` + per-request SDK timeout | Q1 A |
| Job limit | 600 s (`CHAT_JOB_TIMEOUT_S`) | Q1 A |
| Output length | `max_tokens=512` (`CHAT_MAX_TOKENS`), chat only; `finish_reason="length"` fails the job | Q4 A |
| Context | No `num_ctx` (Ollama default 4,096 here); tool results capped at 3,000 chars; WARNING over 12,000 prompt chars | Q5 A |
| Output format | Plain text, sentences with `[kind:id]` citations; no `response_format` | FD |
| Retries | None (`max_retries=0`) | U1 |

Rejected: 300 s / 1200 s (Q1 B, 20-min waits); U1 120 s / 300 s (Q1 C, would cut typical calls); 30 s as a hard target (Q2 B, impossible on this laptop); no speed target (Q2 C); thinking on (Q3 B); no `max_tokens` (Q4 B) and 256 (Q4 C, may cut 4 cited sentences); raising the Ollama context (Q5 B, unverified on `/v1`, slower); no budget (Q5 C, silent truncation).

## 2. Runtime (reused)

| Area | Choice | U5 use |
|---|---|---|
| Language | Python 3.12+ | all code |
| Web | FastAPI, uvicorn, Jinja2, htmx 2.0.4 | Ask page, job fragment with elapsed seconds |
| Validation | Pydantic v2 | `ChatRequest`, `ChatTurn`, `AnswerView` |
| Database | `sqlite3` direct, read only for chat (new `SuggestionRepository.list_rated`) | ratings tool |
| Jobs | U1 `JobRunner`, job kind `chat`, limit set per job | |
| Config | new `CHAT_*` constants in `config.py` (N-1) | |
| Port | `TRIP_JOURNAL_PORT=8791` for manual runs | Build and Test |

## 3. Testing (reused)

| Decision | Value |
|---|---|
| Runner | pytest via `.venv\Scripts\python.exe -m pytest` |
| PBT | Hypothesis, U1 profiles `dev` / `ci` (`deadline=None`); P-1..P-5 |
| LLM in tests | `FakeLLMClient` (records `reasoning_effort`, gains `max_tokens`, scripted `finish_reason`) |
| Lint / types | ruff, mypy strict |

## 4. Interface change

IC-7: `LLMClient.chat(..., max_tokens=None)`, `AgentLoop(max_tokens=None)`, `LLMReply.finish_reason` (N-2). Backward compatible: existing callers pass nothing and behave as before.

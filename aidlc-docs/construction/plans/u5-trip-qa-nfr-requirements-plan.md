# U5 Trip Q&A - NFR Requirements Plan

**Stage**: Construction - NFR Requirements (unit U5 Trip Q&A)
**Inputs**: `aidlc-docs/construction/u5-trip-qa/functional-design/` (4 files, CR-1..CR-20, P-1..P-4, IC-1..IC-6), `u4-daily-journal/nfr-requirements/` (template), `build-and-test/u4-daily-journal/` (measured speed), `requirements.md` NFR-1 to NFR-7, US-14 (answer ≤ 30 s)
**Outputs**: `aidlc-docs/construction/u5-trip-qa/nfr-requirements/nfr-requirements.md`, `aidlc-docs/construction/u5-trip-qa/nfr-requirements/tech-stack-decisions.md`
**Extensions**: Security Baseline and Resiliency Baseline opted out (skipped). PBT Partial: PBT-02, 03, 07, 08, 09 blocking. PBT-09 (Hypothesis) decided in U1 and reused.

## Plan steps

- [x] 1. Analyze the U5 Functional Design and the U1 / U3 / U4 NFR decisions and measurements (Step 1)
- [x] 2. Write this plan with questions (Steps 2-4); no new model probe (weekly usage 93%; estimates below come from U4 Build and Test)
- [x] 3. Collect the owner's answers and check them for ambiguity (Step 5)
- [x] 4. Write `nfr-requirements.md`: performance, context budget, reliability, security, usability, logging, testability incl. PBT settings (Step 6)
- [x] 5. Write `tech-stack-decisions.md`: thinking mode, limits, max_tokens, reused stack, dependencies (Step 6)
- [x] 6. Record the NFR Design execute / skip decision (Question 12): skip; implementation notes N-1..N-8 in `nfr-requirements.md` §9
- [x] 7. Present the completion message and wait for approval (Steps 7-8): approved 2026-11-28 "批准，继续"

## Already decided (no question)

| Topic | Decision | Source |
|---|---|---|
| Stack | Python 3.12+, FastAPI, Jinja2 + htmx, Pydantic v2, `sqlite3` direct, `openai` SDK against Ollama `/v1` | U1 tech-stack, U1 NFR Design |
| Model | `qwen3:8b`; `max_retries=0`; no automatic retry; `<think>` removed | U1-NFR-M.1, AL-8, AL-9 |
| Agent run | Chat job in the shared `JobRunner` (one LLM job at a time, 429 `busy`); step 0 day index (no model call); `AgentLoop(max_steps=4)`; chat registry with `list_rated_notes` | CR-1, CR-9, CR-17 |
| History | Page-held; last 6 messages sent, assistant text cut to 600 chars | CR-6, CR-7 |
| Storage | Nothing about a conversation is stored | CR-20 |
| Security | Security Baseline opted out. Localhost only; tool output delimited as data (`_shared_tool_data.md`); Jinja autoescape; tools scoped by `ToolContext.trip_id` | NFR-2, NFR-3, CR-2 |
| Coverage / tests | ≥ 80% line coverage of U5 modules; ruff + mypy strict; all tests offline with `FakeLLMClient` | DoD, NFR-6.5, NFR-7 |

## Speed evidence (from U4 Build and Test, 2026-11-28, this laptop)

`qwen3:8b` runs about 61% on CPU, about 2.9 tokens/s generation, Ollama context 4,096 tokens. Measured journal calls: 63.5 s (summary call, short input) to 283 s (6-stop chunk); one-call minimal day 142-171 s.

Estimate for one chat question (a guess, not measured; to be measured in U5 Build and Test):
| Part | Estimate |
|---|---|
| Call 1 (pick a tool, about 30-60 output tokens, prompt about 2,000-2,500 tokens) | about 40-90 s |
| Call 2 (answer, 1-4 sentences with citations, about 80-200 output tokens, plus the tool result) | about 50-120 s |
| **Typical question (2 calls)** | **about 90-210 s** |
| Worst case (4 calls) | about 200-400 s |

So the US-14 target of ≤ 30 s **cannot be met on this laptop** (one 100-token answer alone is about 35 s at 2.9 tokens/s). Ollama may reuse the cached prompt prefix between calls of one run, which would shorten call 2 (unverified).

---

## Questions

Owner answer (2026-11-28T14:38:48Z): "全部选 A". All 12 answers are A; no ambiguity (P-5 applies because Q5 = A).

Answer each question by writing the letter after `[Answer]:`. Option A is the recommendation each time. "Other" is always allowed; describe it after the tag.

### Question 1 - Per-call and job limits for chat
Today the defaults are 120 s per call (`MODEL_CALL_TIMEOUT_S`) and 300 s per job (`JOB_TIMEOUT_S`). The estimates above put a typical call at 40-120 s, so 120 s would cut some answers.

A) **Chat-specific**: per call 240 s (`CHAT_CALL_TIMEOUT_S`, same as U3), job 600 s (`CHAT_JOB_TIMEOUT_S`). A typical 2-call question fits with room; a slow 4-call run may hit the job limit and fail as `job_timeout` with its trace. Other jobs unchanged.
B) Per call 300 s, job `4 x 300 s = 1200 s` (never cut a 4-step run; a user may wait 20 min).
C) Keep 120 s / 300 s.
E) Other

[Answer]: A

### Question 2 - Speed target vs US-14 (≤ 30 s)
A) **Two levels**: keep US-14's 30 s as the stretch goal (needs a GPU machine); measured target on this laptop ≤ 180 s for a one-tool question (2 calls) and ≤ 300 s for any question. A miss is recorded in Build and Test with the measured times as a known limit, as U1 / U4 did.
B) Hold 30 s as a hard target (needs a smaller model or a GPU; not possible on this laptop).
C) No speed target; only the limits of Question 1.
E) Other

[Answer]: A

### Question 3 - Thinking mode
FD CR-9 says thinking off. U4 measured thinking on as about 3x slower with no grounding gain.

A) **Confirm off**: `CHAT_REASONING_EFFORT = "none"` passed through the existing `AgentLoop(reasoning_effort=...)`.
B) On (would push a typical question to about 5-10 min here).
E) Other

[Answer]: A

### Question 4 - Output length (`max_tokens`)
U3 / U4 chose no `max_tokens`. Chat answers are short (1-4 sentences), and on CPU every extra token costs about 0.35 s.

A) **`max_tokens=512` for chat calls only** (`CHAT_MAX_TOKENS`). A tool call or a 4-sentence answer needs about 50-250 tokens. A reply cut by the limit (`finish_reason="length"`) fails the job as "The agent could not finish" with the trace. Needs a small interface change: `LLMClient.chat(..., max_tokens=None)` and `AgentLoop(max_tokens=None)` (new IC-7).
B) No `max_tokens` (as U4); the per-call limit bounds runaway output.
C) `max_tokens=256` (tighter; may cut a 4-sentence answer with many citations).
E) Other

[Answer]: A

### Question 5 - Prompt size budget (4,096-token context)
Ollama cuts an over-long prompt without an error. Rough budget: system prompt + tool schemas about 1,000 tokens, day index about 300 (14 days), history up to about 850 (3 questions ≤ 500 chars + 3 answers ≤ 600 chars), question ≤ 125. That leaves about 1,500 tokens for tool results and the answer.

A) **Cap each tool result sent to the model in chat at 3,000 characters** (`CHAT_TOOL_RESULT_MAX_CHARS`): list results drop items from the end and add `"truncated": true`, so the JSON stays valid; known ids come only from the items actually sent. Log a WARNING with the estimated prompt size (characters only) when the whole prompt passes 12,000 characters (about 3,000 tokens). Other units' tool results unchanged.
B) Raise the Ollama context (`OLLAMA_CONTEXT_LENGTH`, README); unverified on `/v1`, costs speed and RAM on this laptop.
C) No budget; rely on the tools' own limits.
E) Other

[Answer]: A

### Question 6 - Waiting experience
FD shows the current step and disables Ask while a job runs. A typical answer may take 2-3 min here.

A) **Add elapsed seconds to the progress text** ("Thinking (step 2 of 4)… 74 s") and keep the U1 Cancel button on the progress fragment; nothing else new.
B) Progress text only, as in FD.
E) Other

[Answer]: A

### Question 7 - Speed of non-model work
A) **Targets** (not hard tests), checked once in Build and Test on the reference large trip: Ask page render ≤ 300 ms; a 422 / 429 / 503 reply ≤ 100 ms; step 0 day index + grounding together ≤ 200 ms.
B) Hard performance tests in the suite.
C) No target.
E) Other

[Answer]: A

### Question 8 - Logging
CR-20 says nothing about a conversation goes to logs beyond the U1 job lines.

A) **U1 job start / end lines plus one INFO `chat.end` line with counts only**: `trip_id`, `history_messages`, `question_chars`, `steps`, `tools` (names), `sentences`, `unsupported_count`, `duration_ms`, `outcome`. Never question, answer, history or tool-result text. This sharpens CR-20 ("counts, not content").
B) U1 job lines only (CR-20 as written).
C) Also log the full trace at DEBUG.
E) Other

[Answer]: A

### Question 9 - Answer-quality smoke check
A) **Manual, non-blocking**, in U5 Build and Test with the real model on the minimal sample trip: 6 questions (a day question, a search question, a ratings question, a follow-up, a not-in-records question, a question about another trip). Record per question: time, steps, unsupported sentences, invented facts, whether the exemption sentence was used correctly.
B) Blocking threshold (for example ≤ 1 unsupported sentence per answer) before U5 is complete.
C) No smoke check.
E) Other

[Answer]: A

### Question 10 - Property-based tests
A) **Reuse the U1 Hypothesis profiles** (`dev`, `ci`) with generators for: valid and invalid history lists (roles, lengths, 0-25 messages), answer text built from sentences with known / unknown citations and the exact or near-exact exemption sentence, and suggestion rows (status x rating x owner). Covers P-1 to P-4, plus P-5 for the Question 5 cap if Q5 = A (result ≤ limit, still valid JSON, items are a prefix of the input).
B) Example tests only for U5.
E) Other

[Answer]: A

### Question 11 - New dependencies
A) **None**; U5 uses the existing stack.
E) Other

[Answer]: A

### Question 12 - NFR Design stage for U5
A) **Skip NFR Design**; the few patterns (chat limits, max_tokens, tool-result cap, logging) are written as implementation notes in `nfr-requirements.md` §9, as in U2-U4.
B) Run NFR Design.
E) Other

[Answer]: A

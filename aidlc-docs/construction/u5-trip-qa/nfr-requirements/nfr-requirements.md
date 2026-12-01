# U5 Trip Q&A - NFR Requirements

**Stage**: Construction - NFR Requirements (plan steps 4 and 6)
**Unit**: U5 Trip Q&A (US-14, US-15, US-16) · owner Ivan Huang, reviewer Zarif Karim
**Source**: plan `aidlc-docs/construction/plans/u5-trip-qa-nfr-requirements-plan.md`, all 12 answers A (owner, 2026-11-28T14:38:48Z); U5 Functional Design (CR-1..CR-20, P-1..P-4, IC-1..IC-6); U4 Build and Test speed results
**IDs**: `U5-NFR-<area>.<n>`. Rules from the FD are cited as `CR-n`.

---

## 1. Performance

| ID | Requirement | Source |
|---|---|---|
| U5-NFR-P.1 | Chat per-call limit **240 s** (`CHAT_CALL_TIMEOUT_S`), passed to `asyncio.timeout` and as the per-request SDK timeout | Q1 A |
| U5-NFR-P.2 | Chat job limit **600 s** (`CHAT_JOB_TIMEOUT_S`); a run over it fails as `job_timeout` with its trace; other job kinds unchanged | Q1 A |
| U5-NFR-P.3 | Answer time, this laptop (measured target): **≤ 180 s** for a one-tool question (2 model calls), **≤ 300 s** for any question | Q2 A |
| U5-NFR-P.4 | Stretch goal: US-14 **≤ 30 s** (expected only on a GPU machine). A miss of P.3 or P.4 is recorded in Build and Test with measured times as a known limit, not a failure | Q2 A |
| U5-NFR-P.5 | Thinking off for every chat call (`CHAT_REASONING_EFFORT = "none"`) | Q3 A, CR-9 |
| U5-NFR-P.6 | `max_tokens = 512` for chat calls only (`CHAT_MAX_TOKENS`); a reply cut by the limit (`finish_reason="length"`) fails the job as "The agent could not finish" with the trace | Q4 A |
| U5-NFR-P.7 | Non-model targets (checked once in Build and Test on the reference large trip, not suite tests): Ask page render ≤ 300 ms; 422 / 429 / 503 replies ≤ 100 ms; step 0 day index + grounding ≤ 200 ms | Q7 A |

**Known limit (expected).** On this laptop (`qwen3:8b` about 61% CPU, about 2.9 tokens/s, U4 Build and Test) a typical question is estimated at 90-210 s, so P.4 will be missed. The estimate is a guess from U4 calls; U5 Build and Test measures it.

## 2. Context budget (4,096-token Ollama context)

| ID | Requirement | Source |
|---|---|---|
| U5-NFR-C.1 | Each tool result sent to the model in a chat run is at most **3,000 characters** of JSON (`CHAT_TOOL_RESULT_MAX_CHARS`). List results drop items from the end and add `"truncated": true`; the result stays valid JSON | Q5 A |
| U5-NFR-C.2 | Known ids for grounding (CR-10) come only from the items actually sent to the model, never from dropped items | Q5 A |
| U5-NFR-C.3 | When the whole prompt passes **12,000 characters** (about 3,000 tokens), log one WARNING `chat.prompt_large chars=<n>`; the run continues | Q5 A |
| U5-NFR-C.4 | History limits stay as FD: last 6 messages, assistant text cut to 600 chars (CR-7); question ≤ 500 chars (CR-3). No `num_ctx` sent | CR-3, CR-7 |

Budget estimate: system + tool schemas about 1,000 tokens, day index about 300, history up to about 850, question up to 125, leaving about 1,500 for tool results and the answer.

## 3. Scalability

| ID | Requirement |
|---|---|
| U5-NFR-S.1 | One LLM job at a time across the app (CR-1); a second question gets 429 `busy` |
| U5-NFR-S.2 | Works on the U2 reference large trip (14 days, 300 stops, 2,000 notes): the day index is 14 lines; tool results are bounded by C.1 |
| U5-NFR-S.3 | Single local user; no load target beyond S.1 |

## 4. Reliability

| ID | Requirement | Source |
|---|---|---|
| U5-NFR-R.1 | No automatic retry (`max_retries=0`); model errors, timeouts and cancel use the U1 job errors and keep the trace | U1, FD §7 |
| U5-NFR-R.2 | Step limit (4) or empty answer → job `failed`, "The agent could not finish", trace shown (CR-9, CR-14) | FD |
| U5-NFR-R.3 | A tool error inside a run goes back to the model (U1); the run may still succeed | FD §7 |
| U5-NFR-R.4 | A failed exchange is shown but never added to the history the page sends (CR-8) | FD |
| U5-NFR-R.5 | Nothing is written to the database by a chat run; a crash loses only the page-held conversation | CR-20 |

## 5. Security and privacy

Security Baseline opted out; these come from NFR-2 / NFR-3 and U1.

| ID | Requirement |
|---|---|
| U5-NFR-SP.1 | Localhost only; no new network endpoint besides Ollama |
| U5-NFR-SP.2 | Tools scoped by `ToolContext.trip_id` (CR-2); another trip's id is unsupported in grounding |
| U5-NFR-SP.3 | Tool output delimited as data (`_shared_tool_data.md`); question and history are user text, never treated as system instructions |
| U5-NFR-SP.4 | Jinja autoescape for answers, history and the question; citations rendered from escaped text |
| U5-NFR-SP.5 | The page's `history` JSON is validated server-side (CR-4..CR-6); it is untrusted input |

## 6. Usability and logging

| ID | Requirement | Source |
|---|---|---|
| U5-NFR-U.1 | Progress text shows elapsed seconds, e.g. "Thinking (step 2 of 4)… 74 s"; the U1 Cancel button stays on the progress fragment; Ask disabled while running | Q6 A, FD |
| U5-NFR-U.2 | Unsupported sentences marked with text + style, not color alone (CR-13); progress `role="status"` | FD |
| U5-NFR-L.1 | U1 job start / end lines, plus one INFO line per run: `chat.end trip_id history_messages question_chars steps tools sentences unsupported_count duration_ms outcome` (`tools` = tool names only) | Q8 A |
| U5-NFR-L.2 | Logs never hold question, answer, history or tool-result text: **counts, not content**. This sharpens CR-20 | Q8 A |

## 7. Maintainability

| ID | Requirement |
|---|---|
| U5-NFR-M.1 | All chat limits are named constants in `trip_journal/config.py` (`CHAT_*`) |
| U5-NFR-M.2 | ≥ 80% line coverage of U5 modules; ruff + mypy strict clean |
| U5-NFR-M.3 | No new runtime or dev dependency (Q11 A) |

## 8. Testability

| ID | Requirement | Source |
|---|---|---|
| U5-NFR-T.1 | All suite tests offline with `FakeLLMClient`; scripted tests from the FD (cited, search, ratings, follow-up, exemption, trip scope, step limit, empty, mixed) | FD, NFR-7.2 |
| U5-NFR-T.2 | Reuse U1 Hypothesis profiles `dev` and `ci` (`deadline=None`) | Q10 A, PBT-09 |
| U5-NFR-T.3 | Generators: history lists valid and invalid (roles, lengths, 0-25 messages); answer text from sentences with known / unknown citations and the exact or near-exact exemption sentence; suggestion rows (status × rating × owner); tool-result lists for C.1 | Q10 A, PBT-07 |
| U5-NFR-T.4 | Properties P-1..P-4 (FD) plus **P-5**: the C.1 cap output is ≤ 3,000 chars, valid JSON, its items are a prefix of the input, and `truncated` is true exactly when items were dropped | Q10 A, PBT-03 |
| U5-NFR-T.5 | Manual, non-blocking smoke check in Build and Test on the minimal sample trip: 6 questions (day, search, ratings, follow-up, not-in-records, other trip); record time, steps, unsupported sentences, invented facts, correct exemption use | Q9 A |
| U5-NFR-T.6 | A test for P.6: a fake reply with `finish_reason="length"` fails the job with the trace | Q4 A |

## 9. Implementation notes for Code Generation (NFR Design skipped, Q12 A)

| ID | Note |
|---|---|
| N-1 | `config.py`: `CHAT_CALL_TIMEOUT_S = 240.0`, `CHAT_JOB_TIMEOUT_S = 600.0`, `CHAT_REASONING_EFFORT = "none"`, `CHAT_MAX_TOKENS = 512`, `CHAT_TOOL_RESULT_MAX_CHARS = 3000`, `CHAT_PROMPT_WARN_CHARS = 12000`, `CHAT_MAX_STEPS = 4` |
| N-2 | IC-7: `LLMClient.chat(..., max_tokens: int \| None = None)` passes `max_tokens` only when set; `AgentLoop(max_tokens=None)` forwards it; `LLMReply` exposes `finish_reason`; `FakeLLMClient` records it. Other callers unchanged |
| N-3 | Chat run passes `call_timeout_s` and `request_timeout_s` = `CHAT_CALL_TIMEOUT_S` (U4 pattern); job started with `CHAT_JOB_TIMEOUT_S` |
| N-4 | Cap helper `cap_tool_result(items, max_chars) -> (json_text, kept_items)`: pure function, used by the chat tool adapter only; known ids built from `kept_items` (C.2) |
| N-5 | Prompt size = sum of message content characters, checked once before each model call; WARNING at most once per run |
| N-6 | Elapsed seconds computed in the progress fragment from the job start time (no extra polling) |
| N-7 | `chat.end` line emitted in a `finally` so failed / cancelled runs log `outcome` too |
| N-8 | Keep the system prompt + day index stable across the calls of one run (same prefix), so Ollama may reuse its prompt cache (unverified benefit) |

## 10. Changes to Functional Design and U1

| Change | Effect |
|---|---|
| CR-20 sharpened | the `chat.end` count-only line is allowed; no text content in logs |
| IC-7 (new) | `max_tokens` + `finish_reason` in `LLMClient` / `AgentLoop` (N-2) |
| Progress texts (FD §3) | each text gains elapsed seconds (U.1) |
| Grounding (CR-10) | known ids come only from items sent after the C.1 cap |
| U1 defaults | unchanged (120 s / 300 s); chat uses its own constants |

## 11. Extension compliance

| Extension / rule | Status |
|---|---|
| Security Baseline | Skipped (opted out) |
| Resiliency Baseline | Skipped (opted out) |
| PBT-02 round trip | Compliant: P-3 `ChatRequest` |
| PBT-03 invariants | Compliant: P-1, P-2, P-4, P-5 |
| PBT-07 generators | Compliant: T.3 |
| PBT-08 shrinking / reproducibility | Compliant: Hypothesis defaults, U1 profiles, failing seeds printed |
| PBT-09 framework | Compliant: Hypothesis (U1) |
| Other PBT rules | Advisory, N/A at this stage |

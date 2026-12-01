# U5 Trip Q&A - Functional Design Plan

**Unit**: U5 Trip Q&A (owner Ivan Huang, reviewer Zarif Karim)
**Stories**: US-14 Ask a question about the trip, US-15 Ask a follow-up question, US-16 Be told when the records have no answer (plus US-11 trace and US-20 failure rules for the chat path)
**Components**: C07 ChatService, C14 ChatAgent, the chat prompt (C16), C01/C02 for the chat panel
**Inputs**: `unit-of-work.md` (U5), `unit-of-work-story-map.md`, `unit-of-work-dependency.md`, `stories.md` (US-14..US-16), `requirements.md` (FR-7.1..FR-7.4, FR-5.1..FR-5.3, FR-4.3, FR-4.7), `component-methods.md` (C07, C14), `services.md` (chat sequence), U4 code summary, the U1-U4 code (`agent/loop.py`, `agent/tools.py`, `agent/prompts/_shared_tool_data.md`, `domain/grounding.py`, `config.py`, `data/schema.sql`)
**Extensions**: Security and Resiliency disabled. Property-Based Testing enabled in Partial mode (PBT-02, 03, 07, 08, 09 blocking). Testable properties are named here (PBT-01, advisory).

**Fixed by U1-U4 (not reopened here)**: `AgentLoop` (one model call = one step, at most 8 steps, `final_answer` / `step_limit`, optional `reasoning_effort` and `request_timeout_s` from U4 D-2); the five read-only tools, Pydantic argument checks, `ToolContext.trip_id` scopes every tool to one trip; `ToolCallRecord` trace with `group` (U4 D-3); `check_text(..., allow_not_in_records=True)` exempts only the exact sentence `That is not in your records.` (`config.NOT_IN_RECORDS`); `JobRunner` one job at a time, busy = HTTP 429 (U4 D-1), 503 when the model is down; `JobView` with `fresh_context` (U4); shared trace fragment `_partials/journal_trace.html` and citation panel `GET /trips/{id}/citations/{kind}/{cid}`; tool-result data wrapper and "data, not instructions" rule.

**Facts that shape the questions**:
- **No tool maps "day 3" to a date.** `list_day_stops` needs a `YYYY-MM-DD` date; the model cannot know the trip's day list without guessing (Q4).
- **No tool returns ratings.** U3 ratings live in `note_suggestions` (`s_rating` / `f_rating`, status `pending|accepted|edited|rejected`), but `NoteView` has no rating field, so US-14 Scenario 3 cannot be answered today (Q5, Q6).
- **Speed.** US-14 asks for ≤ 30 s. On this laptop the model runs mostly on CPU (~3 tok/s); U4 single calls took 140-280 s and U3 batches 112-141 s. Even a 2-step answer will likely miss 30 s here. Limits are set at NFR Requirements; this plan only fixes the step shape and the prompt size (Q7, Q9).
- `services.md` step 1 says the page sends "the last 10 turns at most"; each turn adds prompt tokens the CPU must read before answering (Q9).

---

## Part A - Functional design steps

- [x] A1. Domain entities: `ChatTurn`, `ChatRequest` (question + history), `TripDayIndex` (pre-fetched day list), `RatedNoteView` (if Q5 A), `ChatAnswer`, `AnswerView` (text, sentence checks, trace, stopped reason)
- [x] A2. Business logic model: request validation, history trimming, pre-fetch step 0, agent run, answer parse, grounding with the exemption, building the view, job progress, failure paths
- [x] A3. Business rules: trip scope, history rules, grounding scope (known ids), exemption, step budget, errors and HTTP codes
- [x] A4. Chat prompt design: short answers, citation rule, day-number rule, follow-up rule, "not in your records" rule, English rule, tool step plan, data-not-instructions rule
- [x] A5. Frontend components: Ask page / panel, question box, conversation list, progress, answer with citations and highlights, "How this was made", clear button, focus and live region, routes with their errors
- [x] A6. Testable properties (PBT-01) and the `FakeLLMClient` scripts named in the U5 Definition of Done (cited answer, follow-up with history, exemption, trip scope)
- [x] A7. Check against US-14..US-16, US-20, the U5 Definition of Done; list every interface change against `component-methods.md` and the U1-U4 code

---

## Questions

Please answer every question by writing the letter after `[Answer]:`. (Answers recorded on 2026-11-28T14:00:48Z: the owner chose A for all 23 questions, reply "全部选 A".) Option A is the recommended choice. If no option fits, choose the last option (Other) and describe it after the tag.

### Domain model and flow

## Question 1
How does a question run?
A) As a `chat` job in the shared `JobRunner` (one LLM job at a time, page polls the progress fragment, result kept in the finished-jobs ring), as in `services.md`
B) A direct request that waits for the answer (no job, no progress)
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 2
Where does the conversation history live (FR-7.2: not saved)?
A) In the page only: the page sends the history as JSON with each question; the server keeps nothing between requests
B) In server memory keyed by a page id, dropped on reload
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 3
Which turns go back to the model as history?
A) Only finished, successful exchanges (question + final answer text with its citation tags); failed, cancelled or step-limit turns are shown in the panel but not sent
B) Every turn, including failures
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 4
How does the agent turn "day 3" into a date?
A) App pre-fetch (step 0, no model call): the system prompt lists the trip's days as `Day N = YYYY-MM-DD (stops, notes)`; the model then calls tools with dates
B) Add a sixth tool `list_trip_days` the model must call (costs one step)
C) Other (please describe after [Answer]: tag below)

[Answer]: A

### Ratings (US-14 Scenario 3, soft dependency on U3)

## Question 5
How does the agent see organized ratings?
A) A new read-only tool `list_rated_notes(min_rating, limit)` registered for chat only; returns notes with rating, dish, category and stop, highest first, each with its `[note:N]` cite; the U4 journal tool list is unchanged
B) Add rating / dish / category fields to `NoteView` for every tool (changes U4 prompt input size and the U1 tool contract)
C) Pre-fetch all ratings into the system prompt
D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 6
Which suggestions count as "my rating"?
A) Only reviewed ones: `accepted` (s_* values) and `edited` (f_* values); `pending` and `rejected` are ignored. With none, the answer is "That is not in your records."
B) Also `pending` suggestions, marked as unreviewed
C) Other (please describe after [Answer]: tag below)

[Answer]: A

### Agent run

## Question 7
What step budget does a chat run get?
A) At most 4 model calls (most answers: one tool step + final answer); hitting the limit fails as US-20 ("The agent could not finish") with the trace. Exact timeouts are set at NFR Requirements
B) The shared 8 steps
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 8
Thinking mode for chat?
A) Off (`reasoning_effort="none"`, as U3/U4), to keep calls short; final value confirmed at NFR Requirements
B) On
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 9
How much history is sent?
A) The last 6 messages (3 question/answer pairs); each past answer cut to 600 characters; the page keeps showing everything. (Changes `ChatAgent(max_history_turns=10)` to 6 to keep CPU prompt reading short)
B) The last 10 messages as in `component-methods.md`
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 10
How is incoming history checked (it comes from the page)?
A) Strict model: roles must alternate starting with `user`, each message 1-2,000 chars, at most 20 messages accepted (older ones dropped before Q9 trimming); anything else is 422 `bad_history`
B) Accept anything and trim silently
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 11
How long may a question be?
A) 1-500 characters after trimming whitespace; empty or longer is 422 with a message under the box
B) No limit
C) Other (please describe after [Answer]: tag below)

[Answer]: A

### Grounding (FR-7.3, FR-5.3)

## Question 12
Which citation ids count as supported for a chat answer?
A) Ids returned by this run's tools and pre-fetch, plus ids cited in the history's assistant turns that still exist in the active trip (so "and after lunch?" can reuse a stop from the last answer without a new tool call)
B) Only ids from this run's tools
C) Any id that exists in the active trip
D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 13
How strict is the "not in your records" exemption?
A) Exact sentence `That is not in your records.` only (U1 rule unchanged); the prompt gives it verbatim; a variant ("That's not in your records") is flagged like any uncited sentence
B) Normalize close variants before checking
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 14
May one answer mix found facts with the exemption sentence (e.g. found the stop, but no ticket price)?
A) Yes: cited sentences for what is found, then the exact exemption sentence for the missing part
B) No: either a cited answer or only the exemption sentence
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 15
What if the final answer is empty, or only the `<think>` part?
A) The run fails as "The agent could not finish" (US-20) with the trace; nothing goes into history
B) Show the empty answer
C) Other (please describe after [Answer]: tag below)

[Answer]: A

### Scope and prompt

## Question 16
Questions about another trip or general knowledge ("what is the capital of Japan?")?
A) Tools stay scoped to the active trip; the prompt says to answer only from records, so the reply is "That is not in your records."; a scripted test covers it (Definition of Done "trip-scope check")
B) Allow general knowledge without citations
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 17
Answer language and length?
A) Always English (FR-7.4), 1-4 short sentences, every sentence cited, names quoted as written in the records (original language allowed inside quotes, like the U4 tip rule)
B) Answer in the question's language
C) Other (please describe after [Answer]: tag below)

[Answer]: A

### Frontend

## Question 18
Where is the chat?
A) A dedicated page `/trips/{id}/ask`, linked from the trip page and each day page; leaving the page clears the chat (US-15 Scenario 2)
B) A side panel on every trip and day page (history lost on each navigation)
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 19
What does each answer show?
A) The answer with citation buttons (reuse the U4 citation panel), unsupported sentences marked by text and style (not color alone, as US-10), an "N unsupported" note when N > 0, and a collapsed "How this was made" trace (reuse the U4 trace fragment)
B) Answer text only
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 20
Focus and waiting behaviour?
A) While a job runs: the Ask button is disabled and shows the current step (FR-4.7); the finished answer is announced in an `aria-live="polite"` region and focus returns to the question box; a "Clear conversation" button empties the page history
B) Move focus to the new answer
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 21
Errors shown in the panel?
A) 429 busy ("Another AI task is running"), 503 model down (shared banner), 422 bad question or history (message under the box), job failed / step limit / timeout (message in the conversation with the trace); the question text stays in the box so it can be retried
B) One generic error message
C) Other (please describe after [Answer]: tag below)

[Answer]: A

### Tests

## Question 22
Which testable properties and scripted tests?
A) Properties: history trimming keeps order, alternation and the last N messages (PBT-03); exemption sentence is never flagged and any uncited non-exempt sentence always is (PBT-03); `ChatRequest` JSON round trip (PBT-02). Scripted `FakeLLMClient` tests: cited answer, follow-up using history, exemption, trip scope, ratings, step limit, empty answer
B) Example tests only
C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 23
Is a separate NFR Design stage needed for U5?
A) Decide at NFR Requirements (likely skip, as U2-U4, with implementation notes)
B) Plan NFR Design now
C) Other (please describe after [Answer]: tag below)

[Answer]: A

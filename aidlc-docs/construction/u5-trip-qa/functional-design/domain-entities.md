# U5 Trip Q&A - Domain Entities

**Unit**: U5 Trip Q&A · **Stories**: US-14, US-15, US-16 · **Plan**: `aidlc-docs/construction/plans/u5-trip-qa-functional-design-plan.md` (all 23 answers A, 2026-11-28)

U5 adds **no table**. Nothing about a conversation is stored (FR-7.2, Q2 A). Ratings are read from the U3 table `note_suggestions`.

## 1. Request side

### `ChatTurn` (C14, unchanged shape)
| Field | Type | Rule |
|---|---|---|
| `role` | `"user" \| "assistant"` | |
| `content` | `str` | 1-2,000 chars (CR-4) |

### `ChatRequest` (new, API body)
| Field | Type | Rule |
|---|---|---|
| `question` | `str` | trimmed, 1-500 chars (Q11) |
| `history` | `list[ChatTurn]` | 0-20 messages, roles alternate starting with `user`, ends with `assistant` (Q10); default `[]` |

Strict Pydantic model (`extra="forbid"`). JSON round trip is a property (P-3).

### `TripDayIndex` (new, step-0 pre-fetch, Q4)
| Field | Type |
|---|---|
| `trip_name` | `str` |
| `days` | `list[DayEntry]`, `DayEntry(number: int, date: LocalDate, stop_count: int, note_count: int)` |

Built from the U2 day list (same numbering as the timeline: day 1 = first local date). Rendered into the system prompt as lines `Day 3 = 2025-06-14 (5 stops, 12 notes)`. Holds no citable ids.

## 2. New tool (chat only, Q5 A, Q6 A)

### `ListRatedNotesArgs`
| Field | Type | Rule |
|---|---|---|
| `min_rating` | `int` | 1-5, default 1 |
| `limit` | `int` | 1-20, default 10 |

### `RatedNoteView`
| Field | Type | Source |
|---|---|---|
| `note_id`, `cite` | `int`, `str` (`note:N`) | `notes` |
| `stop_id` | `int \| None` | final stop (`f_stop_id` if edited, else `s_stop_id`) |
| `time_local` | `str` | `notes` |
| `rating` | `int` 1-5 | `f_rating` if `edited`, else `s_rating` |
| `dish`, `category` | `str \| None`, `str` | same final-value rule |
| `text` | `str` | note text, cut to `MAX_NOTE_CHARS` with `truncated` flag |

Only rows with `status IN ('accepted', 'edited')` and a non-null final rating; sorted rating desc, then `time_local`, then `note_id`. Registered in a **chat registry** = `default_registry()` + `list_rated_notes`; the journal registry is unchanged.

## 3. Result side

### `ChatAnswer` (C14, unchanged)
`text: str`, `trace: list[ToolCallRecord]`, `stopped_reason: "final_answer" | "step_limit"`.

### `AnswerView` (C07, extended)
| Field | Type | Note |
|---|---|---|
| `question` | `str` | echoed so the page can append the exchange |
| `text` | `str` | final answer, `<think>` removed |
| `sentences` | `list[SentenceView]` | U4 `SentenceView` (escaped `text_html`, `supported`, citations) |
| `unsupported_count` | `int` | |
| `trace` | `list[ToolCallRecord]` | `group="prefetch"` for step 0 (U4 D-3) |
| `history_ok` | `bool` | true only for a successful answer (Q3): the page adds it to the history it sends next |

## 4. Known ids for grounding (Q12 A)

`known = ids(this run's tool results) ∪ (ids(cited in history assistant turns) ∩ ids(active trip))`. Day index adds nothing. Built per request, never stored.

## 5. Constants (new in `config.py`)
| Name | Value | Source |
|---|---|---|
| `CHAT_MAX_STEPS` | 4 | Q7 |
| `CHAT_REASONING_EFFORT` | `"none"` | Q8 (confirm at NFR) |
| `CHAT_HISTORY_MESSAGES` | 6 | Q9 |
| `CHAT_HISTORY_ANSWER_CHARS` | 600 | Q9 |
| `CHAT_MAX_INCOMING_MESSAGES` | 20 | Q10 |
| `CHAT_MAX_MESSAGE_CHARS` | 2,000 | Q10 |
| `CHAT_MAX_QUESTION_CHARS` | 500 | Q11 |
| per-call and job timeouts | set at NFR Requirements | |

## 6. Interface changes against `component-methods.md` and U1-U4 code
| ID | Change |
|---|---|
| IC-1 | `ChatAgent(max_history_turns=10)` → 6 messages + 600-char cut (Q9) |
| IC-2 | `AnswerView` gains `question`, `unsupported_count`, `history_ok`; `sentences` uses U4 `SentenceView` |
| IC-3 | New tool `list_rated_notes` + `RatedNoteView`; new `chat_registry()`; new repository read `SuggestionRepository.list_rated(trip_id, min_rating, limit)` in the U3 section |
| IC-4 | `ChatService.start_question(trip_id, request: ChatRequest)` (takes the validated request) |
| IC-5 | `AgentLoop` gets `max_steps=CHAT_MAX_STEPS` from the chat wiring (constructor already takes it) |
| IC-6 | Job kind `chat`; `JobView("chat/answer.html")` |

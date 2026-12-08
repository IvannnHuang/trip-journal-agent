# U5 Trip Q&A - Frontend Components

**Unit**: U5 Trip Q&A · **Answers**: all 23 A (2026-11-28) · htmx + server templates, no build step (as U4 D-11)

## 1. Page and routes (Q18)
| Route | Returns |
|---|---|
| `GET /trips/{id}/ask` | Ask page (empty conversation); 404 if no trip |
| `POST /trips/{id}/ask` (form: `question`, `history` JSON) | job progress fragment, or error fragment (422 / 429 / 503) |
| `GET /jobs/{job_id}/fragment` (U1) | progress while running; `chat/answer.html` when done |
| `POST /api/trips/{id}/chat` body `ChatRequest` | 202 `JobRef`; 404, 422, 429, 503 |
| `GET /api/jobs/{job_id}` (U1) | job with `AnswerView` result |
| `GET /trips/{id}/citations/{kind}/{cid}` (U4) | citation panel |

Links "Ask about this trip" on the trip page and each day page.

## 2. Component tree
```
AskPage
├── Header (trip name, back link)
├── ConversationList  (aria-live="polite")
│   ├── UserMessage
│   └── AnswerMessage
│       ├── AnswerBody (sentences, citation buttons, unsupported marks)
│       ├── UnsupportedNote ("N unsupported sentences", only N > 0)
│       └── TraceDetails (collapsed, U4 journal_trace fragment)
│   └── FailedMessage (error text + TraceDetails)
├── JobProgress (U1 fragment, current step)
├── AskForm (textarea 500 chars, Ask button, Clear conversation)
└── CitationPanel (U4, Escape closes, focus returns)
```

## 3. State
| State | Where | Rule |
|---|---|---|
| history | hidden `<input name="history">` JSON, updated by `chat.js` after each finished answer with `history_ok` | page only; reload clears (US-15 S2) |
| running | form `aria-busy`, Ask disabled | while a chat job polls |
| question text | textarea | kept on any error; cleared after the answer arrives |

`pages/static/chat.js` (small): appends the exchange to the history input when the answer fragment carries `data-history-ok="true"` plus `data-question` / `data-answer`; Clear empties the list and the input.

## 4. Interaction flow
1. User types and presses Ask (Enter in the textarea = new line; Ctrl+Enter submits).
2. Client check: 1-500 chars after trim, else inline message (server checks again).
3. UserMessage is appended; progress fragment replaces the form status; Ask disabled.
4. Done: AnswerMessage appended in the live region; focus returns to the textarea (Q20); history updated.
5. Failed: FailedMessage with trace; history not updated; question restored in the box.

## 5. Accessibility
- Unsupported sentences: wrapper with visible text "(unsupported)" and a style, not color alone.
- Citation buttons are `<button>` with label "Source: stop 21".
- Live region announces the finished answer once; progress is `role="status"`.
- All text escaped; only `sentence.text_html` (pre-escaped, U4 R2) is `|safe`.

## 6. Errors (Q21)
| Code | Shown |
|---|---|
| 422 | under the box, `aria-describedby` on the textarea |
| 429 | "Another AI task is running. Try again when it finishes." |
| 503 | shared model banner |
| job failed | FailedMessage in the conversation |

## 7. Test ids
`ask-form`, `ask-question`, `ask-submit`, `ask-clear`, `conversation`, `answer`, `answer-unsupported`, `answer-trace`, `answer-failed`.

## 8. Update from U6 (carry-in CI-1, 2026-12-08)
Build and Test finding 5 (a reload during a running answer loses it) is fixed in U6, not here: `chat.js` keeps the running job id in `sessionStorage` (`tj.job.ask.<trip id>`) and resumes polling `/jobs/{job_id}/fragment` after a reload. History still lives in the page only and a reload still clears it (US-15 S2). Design: `aidlc-docs/construction/u6-sample-data-and-evaluation/functional-design/frontend-components.md`.

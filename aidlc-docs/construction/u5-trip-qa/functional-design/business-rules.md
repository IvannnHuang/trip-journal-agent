# U5 Trip Q&A - Business Rules

**Unit**: U5 Trip Q&A · **Answers**: all 23 A (2026-11-28)

## Scope and flow
| ID | Rule | Source |
|---|---|---|
| CR-1 | Every question runs as a `chat` job in the shared `JobRunner`; one LLM job at a time across the app | Q1 |
| CR-2 | Tools are scoped to the active trip by `ToolContext.trip_id`; questions about other trips or general knowledge get `That is not in your records.` | Q16, FR-7.1 |

## Request validation
| ID | Rule | Error |
|---|---|---|
| CR-3 | Question trimmed, 1-500 chars | 422 `bad_question` "Ask a question of 1-500 characters." |
| CR-4 | Each history message 1-2,000 chars | 422 `bad_history` |
| CR-5 | History roles alternate, start with `user`, end with `assistant` | 422 `bad_history` |
| CR-6 | More than 20 history messages: oldest dropped (not an error) | - |
| CR-7 | Sent to the model: last 6 history messages, assistant content cut to 600 chars with `…`; order kept | Q9 |
| CR-8 | Only exchanges with `history_ok` are added to history by the page; failures are shown but not sent | Q3 |

## Agent run
| ID | Rule | Source |
|---|---|---|
| CR-9 | At most 4 model calls; thinking off; step 0 pre-fetch is not a model call | Q4, Q7, Q8 |

## Grounding
| ID | Rule | Source |
|---|---|---|
| CR-10 | Known ids = this run's tool results ∪ (ids cited in history assistant messages ∩ ids in the active trip) | Q12 |
| CR-11 | Exempt only the exact sentence `That is not in your records.` (after strip); variants are checked like any sentence | Q13, FR-5.3 |
| CR-12 | An answer may mix cited sentences and the exemption sentence | Q14 |
| CR-13 | Unsupported sentences are kept and marked (text + style, not color alone) | FR-5.2, Q19 |
| CR-14 | Empty answer after `<think>` removal → job fails as "The agent could not finish" with the trace | Q15 |

## Ratings
| ID | Rule | Source |
|---|---|---|
| CR-15 | `list_rated_notes` reads only `accepted` (s_* values) and `edited` (f_* values) suggestions with a rating; `pending` and `rejected` ignored | Q6 |
| CR-16 | Sorted rating desc, then local time, then note id; `min_rating` 1-5, `limit` 1-20; bad args → U1 tool argument error | Q5 |
| CR-17 | The tool is in the chat registry only; journal tools unchanged | Q5 |

## Output
| ID | Rule | Source |
|---|---|---|
| CR-18 | English, 1-4 sentences, each cited; record names quoted as written | Q17, FR-7.4 |
| CR-19 | Not streamed; progress shows the current step | FR-7.4 |
| CR-20 | Nothing about a conversation is written to the database or logs beyond the U1 job log lines (no question text in logs) | Q2, FR-7.2 |

## Errors and HTTP codes
| Case | API | Page |
|---|---|---|
| trip not found | 404 | not-found page |
| bad question / history | 422 | message under the box, question kept |
| job busy | 429 `busy` | "Another AI task is running." |
| model down | 503 `model_unavailable` | shared banner |
| job failed / step limit / timeout / cancelled | job status `failed` | message in the conversation with "How this was made" |

## Testable properties (PBT-01 → PBT-02 / PBT-03, Q22)
| ID | Property |
|---|---|
| P-1 | `trim_history` output: is a suffix of the input, has ≤ 6 messages, keeps alternation, starts with `user`, each assistant message ≤ 600 chars + `…` (PBT-03 invariant) |
| P-2 | For any known-id set: the exact exemption sentence is never unsupported; any non-exempt sentence without a known citation is always unsupported (PBT-03) |
| P-3 | `ChatRequest` JSON round trip (PBT-02) |
| P-4 | `list_rated_notes` result is sorted and contains only accepted / edited rows (PBT-03, stateful-free generator over suggestion rows) |

## Scripted tests (`FakeLLMClient`, U5 Definition of Done)
cited answer (US-14 S1); search answer (S2); ratings answer (S3); follow-up uses history ids (US-15 S1); exemption not flagged (US-16); trip scope (other trip's id is unsupported, question about another trip gets the exemption); step limit; empty answer; mixed answer (CR-12).

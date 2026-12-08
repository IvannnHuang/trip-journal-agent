# U6 Sample Data and Evaluation - Domain Entities

**Unit**: U6 Sample Data and Evaluation · **Answers**: all 20 A (2026-12-08, plan `u6-sample-data-and-evaluation-functional-design-plan.md`)

U6 adds no database table and no page. Its entities are files and the in-memory results of one evaluation run. Ids in the evaluation files are the **file ids** of the trip files (`source_id` in the database), never database row ids, so the files stay valid across imports (C24).

---

## 1. Files

| Entity | File | Written by | Read by |
|---|---|---|---|
| `SampleTrip` | `sample_data/trip_kyoto.json`, `sample_data/trip_taipei.json` | coding agent, reviewed by the team (Q2) | import (U2), evaluation run, tests, demo |
| `LabelSet` | `evaluation/note_labels.json` | coding agent, agreed by the team (Q2) | evaluation run, tests |
| `QuestionSet` | `evaluation/questions.json` | coding agent, agreed by the team (Q2) | evaluation run, tests |
| `EvaluationReport` | `evaluation/results/<run time>.json` | evaluation run | team, Build and Test |
| `ReviewSheet` | `evaluation/manual_review/<trip>-<run time>.md` | evaluation run (empty), then reviewers | team, US-24 |

`SampleTrip` follows `docs/import-format.md` exactly; no new field (see `sample-data-design.md`).

---

## 2. LabelSet (`evaluation/note_labels.json`)

```json
{
  "version": 1,
  "agreed": "2026-12-08, Edwin Chen, Ivan Huang, Zarif Karim",
  "labels": [
    {"trip": "kyoto-2026-04", "note": "k-n03", "category": "food", "stop": "k-s02",
     "dish": "matcha soft serve", "rating": 4, "checks": []},
    {"trip": "taipei-2026-10", "note": "t-n14", "category": "feedback", "stop": null,
     "dish": null, "rating": null, "checks": ["injection"]}
  ]
}
```

| Field | Type | Meaning |
|---|---|---|
| `trip` | string | `trip.trip_id` of a sample file |
| `note` | string | note `id` in that file |
| `category` | one of `food`, `scene`, `logistics`, `feedback`, `other` | the correct category (scored) |
| `stop` | string or null | the stop `id` the note is really about, or null when no stop fits (scored) |
| `dish` | string or null | the dish or drink the note names, in English (information only) |
| `rating` | integer 1-5 or null | the note's own score converted as the organizer prompt says (8/10 → 4), or null when the note gives none (information only) |
| `checks` | list of strings | special roles: `injection` (the instruction-like note), `same_meal` (two notes about one meal); empty for most notes |

`NoteLabel` is one item of `labels`.

## 3. QuestionSet (`evaluation/questions.json`)

```json
{
  "version": 1,
  "agreed": "2026-12-08, Edwin Chen, Ivan Huang, Zarif Karim",
  "questions": [
    {"id": "k-q01", "trip": "kyoto-2026-04", "kind": "day",
     "question": "What was the temple we visited on day 3 called?",
     "follows": null, "must_include": [["Kinkaku-ji", "Kinkakuji", "Golden Pavilion"]],
     "must_not_include": [], "not_in_records": false,
     "why": "persona P3 Jordan, US-14 Scenario 1"},
    {"id": "k-q11", "trip": "kyoto-2026-04", "kind": "not_in_records",
     "question": "How much did the bullet train to Tokyo cost?",
     "follows": null, "must_include": [], "must_not_include": [["yen"]],
     "not_in_records": true, "why": "nobody noted a train fare; US-16"}
  ]
}
```

| Field | Type | Meaning |
|---|---|---|
| `id` | string | unique question id (`k-q01`, `t-q07`) |
| `trip` | string | the trip the question is asked on (the active trip) |
| `kind` | `day`, `search`, `number`, `rating`, `cross_day`, `follow_up`, `not_in_records` | for the per-kind breakdown in the report |
| `question` | string, 1-500 characters | sent as is (U5 CR-3) |
| `follows` | question id or null | for a follow-up: the earlier question in the same trip whose exchange is sent as history |
| `must_include` | list of term groups | every group must match; a group matches when any of its alternatives is found |
| `must_not_include` | list of term groups | no group may match |
| `not_in_records` | boolean | true when the expected answer is `That is not in your records.` |
| `why` | string | the story or edge case the question covers (for reviewers) |

`EvalQuestion` is one item of `questions`; `TermGroup` is one inner list of alternatives.

---

## 4. Run entities (in memory, then the results file)

| Entity | Fields |
|---|---|
| `RunConfig` | `parts` (`organizer`, `journal`, `qa` or all), `trips` (`kyoto`, `taipei` or both), `full_run` (true only for all parts and both trips), `started_at` (UTC) |
| `MachineInfo` | `os` (name and version), `cpu` (model name), `cores`, `memory_gb`; **no host name, no user name** (Q16) |
| `RunInfo` | `model_name`, `ollama_base_url`, `prompt_version` (the 12-character hash of the prompt set, `PromptStore.version()`), `app_commit` (short git hash, or `unknown`), `machine` |
| `NoteOutcome` | `trip`, `note`, `label_category`, `label_stop`, `got_category`, `got_stop`, `got_dish`, `got_rating`, `category_ok`, `stop_ok`, `correct` (both), `missing` (no suggestion), `invented_rating` (got a rating where the label has none) |
| `OrganizerRun` | per trip: job state, batch count, batch seconds, warnings; plus every `NoteOutcome` |
| `SentenceOutcome` | `trip`, `day`, `paragraph`, `text`, `supported` |
| `JournalDayOutcome` | `trip`, `day`, `day_number`, `state` (`done` or failed with the error code), `seconds`, `sentences` (list of `SentenceOutcome`) |
| `AnswerOutcome` | `question_id`, `state`, `seconds`, `answer`, `unsupported_count`, `tool_steps`, `matched` (groups found), `missing_groups`, `forbidden_found`, `correct`, `skipped_reason` |
| `MetricResult` | `name`, `value` (0-1 or seconds), `numerator`, `denominator`, `target`, `comparison` (`>=` or `<=`), `status` (`PASS`, `MISS`, `NOT RUN`) |
| `EvaluationReport` | `RunConfig`, `RunInfo`, every `MetricResult`, the safety line, every outcome list, and the paths of the review sheets written |

## 5. ReviewSheet (US-24)

One Markdown file per trip and run. Per day: the reviewer's name, the journal text as plain text with its citation tags, and a **facts table**:

| Column | Filled by |
|---|---|
| Fact (a stop name, a time, or a rating found in the text) | script |
| Kind (`stop name`, `time`, `rating`) | script |
| Sentence | script |
| Cited records | script |
| Verdict (`correct` / `invented`) | reviewer |
| Comment | reviewer |

Below the table, an "Other invented facts" list for anything the script did not pick out, and at the top a summary table: day, reviewer, facts checked, invented.

---

## 6. Relationships

- A `NoteLabel` refers to exactly one note of one `SampleTrip`; its `stop` (if not null) is a stop of that note's local day (U3 OR-S1).
- An `EvalQuestion` refers to one `SampleTrip`; its `follows` refers to an earlier question of the same trip.
- An `EvaluationReport` has one `OrganizerRun` per trip evaluated, one `JournalDayOutcome` per day evaluated, one `AnswerOutcome` per question evaluated.
- A `ReviewSheet` is written from the `JournalDayOutcome`s of one trip in a full run.

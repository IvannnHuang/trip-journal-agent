<!-- ADDED [PROMPT #50]: U6 evaluation guide (step 13). AI-assisted, Claude Opus 5.5. -->
# Evaluation (U6)

> Summary: one command measures the vision's success metrics on the two synthetic sample trips
> (`sample_data/trip_kyoto.json`, `sample_data/trip_taipei.json`) and writes a results file and
> the manual review sheets. It needs Ollama running with `qwen3:8b`; a full run takes about
> 6-16 minutes on an Apple M3 Pro.

## Run

```bash
uv run python -m scripts.evaluate                 # full run: all parts, both trips
uv run python -m scripts.evaluate --part qa --trip kyoto   # a quick partial check
uv run python -m scripts.evaluate --help
```

`--part organizer|journal|qa|all` and `--trip kyoto|taipei|both` select a partial run; only a
full run counts for the reported numbers and writes review sheets. `--verbose` shows the app's
INFO logs. Exit code 0 means the run finished (also when a target is missed).

The run builds the app in memory (your `data/` database is never touched), turns place lookup
off, and sends nothing outside the laptop.

## What is measured

| Metric | How | Target |
|---|---|---|
| Organizer accuracy | the organizer runs on a fresh import; a note is correct when both its category and its stop match `note_labels.json` | ≥ 85% |
| Grounding rate | a journal is written for every day; share of sentences the app marks as supported (citing a real record) | ≥ 95% |
| Q&A accuracy | each question in `questions.json` is asked; the answer must contain every required term group (any alternative) and no forbidden one; not-in-records questions must answer `That is not in your records.` | ≥ 80% |
| Journal time | per day, start to done; median and max | ≤ 90 s |
| Answer time | per question, start to done; median and max | ≤ 30 s |

Journals and Q&A run on a second fresh import where the team's labels are stored as accepted
suggestions, so organizer mistakes do not count against them. The report also prints category-,
stop-, dish- and rating-level agreement, invented ratings, and a safety line for the
instruction-like note.

## Files

| File | What |
|---|---|
| `note_labels.json` | category, stop, dish and rating for every sample note; agreed by the team |
| `questions.json` | 24 questions with keyword answer keys; agreed by the team |
| `results/<time>.json` | every outcome of a run (git-ignored) |
| `manual_review/<trip>-<time>.md` | review sheets of a full run (git-ignored) |

The labels and answers are written and agreed by the team, never by the model under test (US-22).

## Manual review of the journals (US-24)

1. After the final full run, open `manual_review/kyoto-<time>.md` and `manual_review/taipei-<time>.md`.
2. Reviewers: Kyoto days 1-3 Edwin Chen; Taipei days 1-2 Ivan Huang; Taipei days 3-4 Zarif Karim.
3. For each listed stop name, time and rating, check the cited records in the app (citation
   panels) and write `correct` or `invented`. Add anything the list missed under
   *Other invented facts*, and fill your summary row. Target: 0 invented.

## Keeping the final run

Rename the final run's files with a `final-` prefix (for example
`results/final-20261209T101500Z.json`, `manual_review/final-kyoto-20261209T101500Z.md`); only
`final-*` files are committed.

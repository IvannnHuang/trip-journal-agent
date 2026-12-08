# U6 Sample Data and Evaluation - Frontend Components

**Scope**: U6 adds no page. This file covers only carry-in **CI-1** (Q18 A): resume a running job after a reload on the Ask page (U5, finding 5 of U5 Build and Test) and on the Journal page (U4 Build and Test J10). htmx + server templates, no build step (U4 D-11).

## 1. Problem

Both pages start an LLM job and then poll `GET /jobs/{job_id}/fragment` (U1) every second from the `JobProgress` fragment. The job id lives only in that fragment. A reload during the job rebuilds the page without it, so the result is never shown, although the job finishes on the server and stays in the finished-jobs ring (`MAX_FINISHED_JOBS = 20`).

## 2. Design

| Item | Ask page (`chat.js`) | Journal page (`journal.js`) |
|---|---|---|
| Storage | `sessionStorage` (this tab only; gone when the tab closes) | same |
| Key | `tj.job.ask.<trip id>` | `tj.job.journal.<trip id>.<day>` |
| Value (JSON) | `{"job_id", "question", "started_at"}` | `{"job_id", "started_at"}` |
| Saved when | the job progress fragment first appears in `#ask-job` | the job progress fragment first appears in `#journal-job` |
| Cleared when | the answer, a failure, or an error fragment is shown; on Clear conversation | the draft, a notice or an error is shown |
| On page load | if a value exists: put the question back in the conversation as the pending question, set the form busy, insert a polling element for `/jobs/<job_id>/fragment` into `#ask-job` and let htmx process it | if a value exists: set the Write button busy ("Generating… your edits are kept."), insert the same polling element into `#journal-job` |
| Job gone (404 / 410) | show "This answer is no longer available. Ask again.", clear the key, form ready | show the U4 error box, clear the key, Write button ready |
| Older than 30 minutes | ignore and clear the key (longer than the longest job limit, 1800 s) | same |

The polling element is the same markup as `_partials/job_progress.html` uses (`hx-get`, `hx-trigger="every 1s"`, `hx-swap="outerHTML"`), so every existing swap handler in `chat.js` and `journal.js` handles the resumed job exactly as a new one.

## 3. Rules

| ID | Rule |
|---|---|
| FE-1 | Only the job id, the question text and the start time are stored; never an answer, a journal or a note |
| FE-2 | One key per page and trip (and day for the journal); a new job on the same page overwrites it |
| FE-3 | History stays page-only (U5 CR-8, FR-7.2): after a reload the conversation starts empty; a resumed answer with `history_ok` becomes its first exchange |
| FE-4 | No server change: `/jobs/{job_id}/fragment` already returns finished jobs from the ring |
| FE-5 | Existing ids, `data-testid`s and texts stay, so the U4 and U5 page tests keep passing |

## 4. Interaction flow

1. User asks a question (or clicks Write journal); the progress fragment appears; the script stores the key.
2. User reloads. The page loads empty; the script finds the key, shows the question (Ask page) and the busy state, and starts polling.
3. The job finishes; the normal swap shows the answer or the draft; the script clears the key.

## 5. Accessibility

The resumed state uses the same live regions as a new job (`#conversation` with `aria-live="polite"` on the Ask page, `#journal-live` on the Journal page), so a screen reader hears the result the same way.

## 6. Tests

Page tests check that the Ask and Journal pages still render the ids the scripts use (`ask-job`, `journal-job`, `ask-form`, `write-journal`). The reload behavior is checked by hand in the browser during U6 Build and Test (start a job, reload, see the result), as U4 J10 and U5 finding 5 were found.

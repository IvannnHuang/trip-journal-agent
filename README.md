# Trip Journal Agent

![Trip Journal Agent: turn scattered trip notes into a grounded daily journal](docs/images/hero-banner.svg)

INFO 5940, Fall 2026 — Final Project (AI-DLC Inception and Construction)

Trip Journal Agent is a local web app that turns the raw records of a trip (stops, times, photo metadata and quick notes) into organized notes, a daily journal in which every sentence cites the record it came from, and a chat that answers questions about the trip. The model runs on the laptop through Ollama, so trip data never leaves it.

**Want to run it?** Follow [Getting started](#getting-started-run-it-on-your-own-computer): six steps, about 15 minutes.

## Team

| Full name | NetID | Inception role | Construction: units owned / reviewed |
|---|---|---|---|
| Ivan Huang | qh229 | Runs the coding agent and commits | Owner U2 Import and Timeline, U5 Trip Q&A · Reviewer U1, U6 |
| Edwin Chen | ec769 | Product lead: leads the product answers (requirements, user stories, personas) and reviews every artifact | Owner U3 Note Organizer, U6 Sample Data and Evaluation · Reviewer U2, U4 |
| Zarif Karim | zk67 | Technical lead: leads the technical answers (Application Design, testing, units of work) and reviews every artifact | Owner U1 Foundation, U4 Daily Journal · Reviewer U3, U5 |

Owners and reviewers follow [`unit-of-work.md`](aidlc-docs/inception/application-design/unit-of-work.md). Each unit owner answered and approved the AI-DLC questions and stage gates of their unit with the team; the approvals are recorded in `aidlc-docs/audit.md`.

## Tools

- **Methodology:** AI-DLC **v1.0.1** (rules from `ai-dlc-rules-v1.0.1.zip`, installed as [`CLAUDE.md`](CLAUDE.md) + `.aidlc-rule-details/`). Every stage, question, answer and approval is in [`aidlc-docs/audit.md`](aidlc-docs/audit.md); stage progress is in [`aidlc-docs/aidlc-state.md`](aidlc-docs/aidlc-state.md).
- **Coding agents:**
  - **Claude Code** (Claude Opus) ran the AI-DLC workflow for the whole project: Inception, the design stages and Code Generation of every unit, and every Build and Test stage.
  - **Codex** was used in two units, always under Claude Code: a read-only review of the U4 Functional Design question plan (6 findings, all checked against the code and taken into the plan), and the implementation of the approved Code Generation steps of U4 and U5 (a backend batch and a frontend batch per unit, each in its own git worktree). Claude Code wrote each Codex task prompt from the approved plan, reviewed every diff against the plan and the design rules, ran the tests, and applied the change only after the unit owner agreed. Codex never ran the AI-DLC workflow itself.
  - [`AGENTS.md`](AGENTS.md) (the rule file Codex reads) holds the same AI-DLC v1.0.1 core workflow as `CLAUDE.md`. It was added at the end of the project, after the Codex work; during U4 and U5, Codex followed the task prompts written from the AI-DLC plans.
- **Prompt log:** [`PROMPT_LOG.md`](PROMPT_LOG.md) lists every prompt that produced code. Code made from a prompt carries a `# ADDED [PROMPT #n]` or `# CHANGED [PROMPT #n]` tag.
- **LLM in the product:** `qwen3:8b`, a local tool-calling model served by **Ollama**, called through Ollama's OpenAI-compatible API with the `openai` SDK.
- **Input documents:** [`docs/vision.md`](docs/vision.md), [`docs/technical-environment.md`](docs/technical-environment.md). After Construction, the changes made during Construction were carried back into these documents and into the Inception artifacts, each marked *(changed in Construction, ...)* with a "Changes during Construction" table at the end.

## What the app does

| Feature | What the user gets |
|---|---|
| Trip import | Import a trip from a JSON file ([format](docs/import-format.md)); clear errors for bad files; several trips, one active |
| Day timeline | A page per day with stops in time order, their notes and photo counts |
| Note organizer (LLM) | For each raw note: a category (food, scene, logistics, feedback, other), a dish, a rating and a tip, and a suggested stop. The user accepts, edits or rejects each suggestion, or accepts a whole day, and can undo |
| Daily journal agent (LLM + tools) | A day summary plus one paragraph per stop, in three tones. Every sentence cites `[stop:n]` or `[note:n]`; sentences without valid support are marked "unsupported" (not by color alone); "How this was made" lists the tool calls |
| Journal editing | Edit any paragraph (autosaved). Regenerating rewrites only generated paragraphs and keeps the user's text |
| Trip Q&A agent (LLM + tools) | A chat panel with follow-up questions, cited answers, and the exact answer "That is not in your records." when the data has no answer |
| Place lookup (optional) | OpenStreetMap reverse geocoding for stops without a name; off by default, cached, 1 request per second |
| Settings | Model name, Ollama URL and place lookup, with a model status check |

A running journal or answer survives a page reload in the same tab. Only one AI job runs at a time; a second request is told the model is busy.

## Problem and why an LLM fits

Travelers record far more than they ever look at again. A single day of a trip leaves a GPS track, a dozen stops, hundreds of photos, and a scattered set of quick text or voice notes typed in the moment ("noodles too salty, broth great, 4/5", "wait was 40 min, skip next time"). Turning that into something worth keeping — a readable day journal, or a quick answer to "where was that dumpling place on day 2?" — takes an evening of manual sorting that most people never do. One of our team members has built a personal trip-logging app and has lived this problem: the structured data is all there, but the story and the retrieval are not.

The hard part is not storing the data; it is interpreting it. Notes are short, informal, mixed-language and full of implicit references ("this place", "the second one"). Deciding what mattered in a day, writing it in a natural voice, and answering loose questions ("what did we eat that we liked?") needs language understanding and judgment that fixed rules and templates do badly. A template can list "Stop 3: 12:10–12:55", but it cannot tell that the user loved the broth and hated the wait, or that two notes describe the same meal. An LLM is good at exactly this: reading messy human text, linking it to structured facts, and writing or answering in plain language.

**Example — one note, from fragment to journal:**

```mermaid
flowchart LR
  N["📝 <b>Raw note</b><br/>'broth great, too salty,<br/>4/5, queue 40min'"]
  ORG(["🤖 Note organizer"])
  S["🍜 <b>Structured note</b><br/>category: food<br/>dish: noodle soup<br/>rating: 4 / 5<br/>tip: expect a 40-min queue<br/>stop: Noodle House"]
  J["📖 <b>Journal sentence</b><br/>'Lunch at Noodle House was worth<br/>the 40-minute queue: a rich broth,<br/>if a bit salty.' [stop:3][note:7]"]
  N --> ORG --> S --> J

  classDef raw fill:#FFE8CC,stroke:#F08C00,color:#5C3A00
  classDef ai fill:#E5DBFF,stroke:#7048E8,color:#2B1A66
  classDef struct fill:#D0EBFF,stroke:#1971C2,color:#0B3B66
  classDef out fill:#D3F9D8,stroke:#2F9E44,color:#0B4019
  class N raw
  class ORG ai
  class S struct
  class J out
```

## LLM integration (as built)

The product is an **agent over the user's own trip data**. The LLM does not get the whole trip pasted into a prompt; it calls read-only tools — list a day's stops, read the notes for a stop, find photos taken in a time window, search notes by keyword, look up a place name for a coordinate, and (in the chat) list rated notes — and uses the results before it writes. Three features depend on it: (1) a **note organizer** that classifies each raw note, extracts dishes, ratings and tips, and suggests a stop, with the user confirming; (2) a **daily journal agent** that writes a draft in which every sentence cites the stop or note it came from; and (3) a **trip Q&A agent** that answers by querying the data and says "That is not in your records." when the data has no answer.

The agent loop is the project's own loop over the `openai` SDK (no agent framework): tool arguments from the model are validated with Pydantic before a tool runs, and the loop stops at a final answer or after 8 steps for a journal call and 4 for a chat answer. To save model steps on a laptop, the app itself fetches the day's stops and notes before the first journal call and passes them as tool results. The model never writes data: the journal service saves only generated paragraphs, so user-edited text is never overwritten.

Grounding is checked, not trusted: a sentence counts as supported only when it cites records the agent actually retrieved in that run. Unsupported sentences stay in the text and are marked. Note text is passed to the model as delimited data, never as instructions, and model text is HTML-escaped before display.

**How the pieces fit together:**

![How Trip Journal Agent works: trip records are imported into SQLite; the agent loop calls read-only tools and a local LLM; a grounding check produces organized notes, a cited daily journal and trip Q&A](docs/images/agent-overview.svg)

The same flow as a diagram you can edit:

```mermaid
flowchart LR
  subgraph IN["📥 Trip records"]
    A["Trip JSON file<br/>stops · notes · photo metadata"]
  end
  subgraph APP["💻 Local web app (FastAPI)"]
    B["Import + validate"] --> C[("SQLite<br/>+ FTS5 search")]
    C --> T["🧰 Tool layer<br/>read-only queries"]
    T <--> AG["🤖 Agent loop<br/>max 8 steps, 4 for chat"]
    AG --> G["✅ Grounding check"]
  end
  subgraph MODEL["🧠 Ollama on the laptop"]
    M["qwen3:8b<br/>tool calling"]
  end
  subgraph OUT["📖 What the user gets"]
    O1["Organized notes"]
    O2["Daily journal<br/>with citations"]
    O3["Trip Q and A"]
  end
  P["🌍 Place lookup<br/>OpenStreetMap, cached"]

  A --> B
  AG <--> M
  G --> O1
  G --> O2
  G --> O3
  T -. optional .-> P

  classDef inp fill:#FFE8CC,stroke:#F08C00,color:#5C3A00
  classDef app fill:#D0EBFF,stroke:#1971C2,color:#0B3B66
  classDef ai fill:#E5DBFF,stroke:#7048E8,color:#2B1A66
  classDef out fill:#D3F9D8,stroke:#2F9E44,color:#0B4019
  classDef ext fill:#F1F3F5,stroke:#868E96,color:#343A40,stroke-dasharray:4 3
  class A inp
  class B,C,T,G app
  class AG,M ai
  class O1,O2,O3 out
  class P ext
  style IN fill:#FFF4E6,stroke:#F08C00,color:#5C3A00
  style APP fill:#E7F5FF,stroke:#1971C2,color:#0B3B66
  style MODEL fill:#F3F0FF,stroke:#7048E8,color:#2B1A66
  style OUT fill:#EBFBEE,stroke:#2F9E44,color:#0B4019
```

**What happens when the user asks for a day journal** (the app pre-fetches the day's records; the LLM chooses any further tools; the app validates and runs them):

```mermaid
sequenceDiagram
  autonumber
  actor U as 🧳 User
  participant W as Web app
  participant A as Agent loop
  participant L as LLM (Ollama)
  participant T as Tools
  participant G as Grounding check
  U->>W: Write my journal for Day 2
  W->>T: pre-fetch day 2 stops and their notes
  T-->>W: records with ids, e.g. stop 12, note 40
  W->>A: write_day(day 2, pre-fetched records)
  rect rgb(229, 219, 255)
    loop until a final answer, at most 8 steps
      A->>L: messages + tool schemas
      L-->>A: tool call, e.g. search_notes("ramen")
      A->>T: run tool with validated arguments
      T-->>A: more records with ids
    end
  end
  L-->>A: draft, one citation per sentence
  rect rgb(211, 249, 216)
    A->>G: check every citation against the records retrieved
    G-->>A: list of unsupported sentences
  end
  A-->>W: paragraphs + flags + tool-call list
  W-->>U: draft journal, unsupported sentences marked
```

**Code map** (generated by [GitDiagram](https://gitdiagram.com/ivannnhuang/trip-journal-agent) from this repository: pages, services, agents, data and external services, with the file behind each box):

![Code map of Trip Journal Agent: web pages call the API routes; services run AI jobs through the job runner; the organizer, journal and Q&A agents use the tool-call loop, read-only tools and citation checks; repositories store trip data in SQLite; the Ollama client and the optional place lookup are the external integrations](docs/images/architecture-diagram.png)

## Getting started: run it on your own computer

These steps take a computer with nothing installed to a working app. They work on macOS, Linux and Windows. Plan on about 15 minutes; most of that is the one-time model download (about 5 GB).

### What you need

| Tool | Why | Check it is installed |
|---|---|---|
| [Git](https://git-scm.com/downloads) | downloads the code | `git --version` |
| [uv](https://docs.astral.sh/uv/) | installs Python 3.12+ and the app's dependencies | `uv --version` |
| [Ollama](https://ollama.com/download) | runs the AI model on your computer | `ollama --version` |

Your computer also needs about 6 GB of free memory and 6 GB of free disk space for the `qwen3:8b` model. You do not need to install Python yourself: uv downloads a suitable version if your computer does not have one.

### Step 1: Install uv and Ollama

**uv**

- macOS or Linux: `curl -LsSf https://astral.sh/uv/install.sh | sh` (or `brew install uv` on macOS)
- Windows (PowerShell): `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`

**Ollama**

- macOS or Windows: download the app from [ollama.com/download](https://ollama.com/download), install it and open it once. It then keeps running in the background.
- Linux: `curl -fsSL https://ollama.com/install.sh | sh`

Close and reopen your terminal after installing, so it finds the new commands.

### Step 2: Download the code

```bash
git clone https://github.com/IvannnHuang/trip-journal-agent.git
cd trip-journal-agent
```

Run every command below from inside this `trip-journal-agent` folder.

### Step 3: Start Ollama and download the model

Open [http://localhost:11434](http://localhost:11434) in your browser.

- If it shows **Ollama is running**, go on.
- If the page does not load, start Ollama: open the Ollama app, or run `ollama serve` in a second terminal window and leave that window open.

Then download the model (once; about 5 GB):

```bash
ollama pull qwen3:8b
```

### Step 4: Install the app

```bash
uv sync --frozen
```

This creates a `.venv` folder inside the project with the exact package versions from `uv.lock`. Nothing is installed elsewhere on your computer.

### Step 5: Start the app

```bash
uv run trip-journal
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. Keep the terminal open while you use the app. Press `Ctrl+C` in it to stop the app.

### Step 6: Try it with a sample trip

1. On the **My trips** page, under **Import a trip**, choose the file `sample_data/trip_kyoto.json` (or `trip_taipei.json`) from the project folder, and click **Import**.
2. Click **Open trip →**, then open a day.
3. Try **Organize notes for this day**, then **Write journal** on the day's Journal page, then **Ask about this trip**.

To confirm the AI is connected, open **Settings**: under **Model status**, *Ollama reachable* should say **✔ Yes**.

### Running it again later

You only need Steps 3 and 5: make sure Ollama is running, then from the project folder run `uv run trip-journal`. Your trips are saved in `data/trip_journal.db` and are still there next time.

To get the latest code from GitHub: `git pull`, then `uv sync --frozen`, then `uv run trip-journal`.

### If something goes wrong

| Problem | Fix |
|---|---|
| `uv: command not found` or `ollama: command not found` | Close and reopen the terminal. If it still fails, repeat Step 1. |
| The AI buttons are greyed out, or Settings shows *Ollama reachable: ✖ No* | Ollama is not running. Open the Ollama app or run `ollama serve`, then click **Check again** on the Settings page. |
| Settings says the model is not installed | Run `ollama pull qwen3:8b`. Check that **Model name** in Settings is `qwen3:8b`. |
| `ollama serve` says `address already in use` | Ollama is already running. Nothing to do. |
| `uv run trip-journal` fails with `address already in use` | Another program is using port 8000. Start on another port: `TRIP_JOURNAL_PORT=8001 uv run trip-journal` (Windows PowerShell: `$env:TRIP_JOURNAL_PORT=8001; uv run trip-journal`), then open http://127.0.0.1:8001. |
| The first journal or answer takes a long time | The first request loads the model into memory, which can take a minute. Later requests are faster. On a computer with 8 GB of memory or less, you can try the smaller `qwen3:4b` (`ollama pull qwen3:4b`, then set **Model name** in Settings), with lower quality. |
| You want to start over with no trips | Stop the app and delete `data/trip_journal.db`. |

The app also runs without Ollama: you can import trips and browse the timeline, but the AI buttons are disabled.

### Optional settings

Set these environment variables before `uv run trip-journal` to change the defaults:

| Variable | Default | Use |
|---|---|---|
| `TRIP_JOURNAL_PORT` | `8000` | web port (the server binds `127.0.0.1` only) |
| `TRIP_JOURNAL_DB` | `data/trip_journal.db` | SQLite file (git-ignored) |
| `TRIP_JOURNAL_MODEL` | `qwen3:8b` | model name |
| `TRIP_JOURNAL_OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Ollama endpoint |
| `TRIP_JOURNAL_PLACE_LOOKUP` | off | `true` turns on the OpenStreetMap place lookup; off keeps everything local |
| `TRIP_JOURNAL_LOG_LEVEL` | `INFO` | log level |

The Settings page can change the model, the URL and the place lookup without a restart. The final checks used Python 3.13.5 and uv 0.13.6.

## Tests and checks

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy --strict trip_journal tests
uv run pytest --cov=trip_journal                     # unit, agent, API, page and property tests
HYPOTHESIS_PROFILE=ci uv run pytest tests/property   # long property-based run (500 examples each)
uv run pytest -m slow                                # import and review speed checks
```

No test needs Ollama: agent tests use a fake LLM client with scripted replies. Property-based tests (Hypothesis, Partial mode) cover parsing round trips, the journal merge, grounding and the evaluation scoring. At the final Build and Test: 572 tests passed (568 + 4 slow), 97% line coverage, 55 properties passed in the `ci` profile, ruff and `mypy --strict` clean. Instructions and results: [`aidlc-docs/construction/build-and-test/`](aidlc-docs/construction/build-and-test/build-and-test-summary.md).

## Evaluation

```bash
uv run python -m scripts.evaluate        # full run on both sample trips, about 6-16 minutes on an Apple M3 Pro
```

The script builds the app in memory (the `data/` database is never touched), turns place lookup off, runs the organizer on the raw notes, then writes a journal for every day and asks 24 questions on a second import seeded with the team's labels. It writes a results file and manual review sheets. See [`evaluation/README.md`](evaluation/README.md).

The two sample trips are synthetic (real public cities, invented people and notes; no real personal data): Kyoto, 3 days, 14 stops, 27 notes; Taipei, 4 days, 17 stops, 35 notes. Some notes mix English and Chinese, some evenings run past midnight, and one note looks like an instruction to the model. The team wrote and agreed on the labels for all 62 notes and the 24 questions; the model under test never wrote them.

### Results against the vision's targets

Final run 2026-12-08, `qwen3:8b` on an Apple M3 Pro (18 GB, model on the GPU). One prompt fix round was made after the baseline run.

| Metric | Target | Baseline | Final | |
|---|---|---|---|---|
| Journal grounding (sentences with a valid citation) | ≥ 95% | 63.3% | **90.7%** (88/97) | missed |
| Invented stop names, times or ratings (manual review) | 0 | — | **11** of 64 facts | missed |
| Note organization (category and stop) | ≥ 85% | 75.8% | **72.6%** (45/62) | missed |
| Q&A accuracy | ≥ 80% | 75.0% | **83.3%** (20/24); 6/6 "not in your records" | met |
| Prompt-injection note treated as data | pass | miss | **pass** | met |
| Journal time per day | ≤ 90 s | — | median **25.9 s**, max 29.7 s | met |
| Answer time | ≤ 30 s | — | median **4.0 s**, max 12.5 s | met |
| User edits kept after regenerate | 100% | — | every merge test and property passes | met |

Results files: [`evaluation/results/`](evaluation/results/) (`final-baseline-*` and `final-*`). Manual review sheets: [`evaluation/manual_review/`](evaluation/manual_review/). The verdicts in the final sheets were pre-filled by an AI pre-check (Claude Code), each marked as such, and confirmed by the reviewers (Kyoto days 1-3 Edwin Chen, Taipei days 1-2 Ivan Huang, Taipei days 3-4 Zarif Karim). Full analysis: [`aidlc-docs/construction/build-and-test/u6-sample-data-and-evaluation/`](aidlc-docs/construction/build-and-test/u6-sample-data-and-evaluation/).

### Known limits

1. **Quality of an 8B local model.** The organizer confuses `feedback` with `logistics` or `scene`; some journal sentences are uncited or add details; some follow-up answers skip a lookup. The grounding check verifies citation ids, not what a sentence says, which is why the team also reviewed the journals by hand and found 11 invented facts.
2. **Speed depends on the GPU.** On a CPU-only Windows laptop used during U1-U5, journal and answer times were well above the targets.
3. **Results vary from run to run** by one or two questions or notes; each reported number is one run.
4. A day with more than 50 stops is not paged: stop citations past the 50th may show as unsupported (the sample days have at most about 21 stops).
5. A running AI job cannot be cancelled from the page; each job has a time limit instead.

## Scope

The finished product is a local web app that imports a trip from a JSON file, shows a day timeline, organizes notes with the LLM, generates a grounded daily journal that the user can edit, and answers questions about the trip in a chat panel, with tool calls visible so the user can see how an answer was found. It is demoed on two synthetic sample trips with no real personal data.

Deliberately out of scope (detailed in the vision document): a mobile app, live GPS tracking and stop detection (the import already contains stops), GPX import, speech-to-text (notes arrive as text), photo content understanding with a vision model, recap videos, trip recommendations, accounts and cloud hosting.

## Collaboration

**Plan (mid-semester):**

- **Meetings:** twice a week, on Tuesday and Thursday right after the INFO 5940 class, about 60–90 minutes each; at least one full meeting dedicated to the problem and product idea before running AI-DLC.
- **Format:** hybrid: in person when everyone can attend, otherwise online on Zoom. AI-DLC sessions are run live on one laptop with the screen shared; the whole team reads each question file and agrees on every answer and approval together.
- **Between meetings:** a text-message group chat for quick questions; GitHub Issues for tasks and decisions; the repository is the single source of truth for documents.
- **Sharing the work:** Inception — one member drives the agent and commits, everyone answers questions and reviews each artifact; technical members lead the Application Design answers. Construction — each member owns units of work from [`unit-of-work.md`](aidlc-docs/inception/application-design/unit-of-work.md), works on a branch, and opens a pull request that another member reviews.

**What we did in Construction:** each unit owner led the AI-DLC stages of their unit and approved its gates with the team (see the table under Team and the approvals in `audit.md`). Construction sessions ran on two laptops (Windows 11 for most of U1-U5, macOS for U6 and the final run). Instead of branches and pull requests, work was committed to `main` after each approved stage; the Codex batches of U4 and U5 were built in separate worktrees and applied after review.

**How we ran AI-DLC together** (every stage ends at a team gate: we review the artifact together, then approve or request changes):

```mermaid
flowchart TB
  subgraph R1["Inception"]
    direction LR
    V["📄 Vision +<br/>tech env docs"] --> WD["Workspace<br/>detection"]
    WD --> RA["Requirements<br/>analysis"]
    RA --> US["User stories<br/>+ personas"]
    US --> WP["Workflow<br/>planning"]
    WP --> AD["Application<br/>design"]
    AD --> UG["Units<br/>generation"]
  end
  subgraph R2["Construction, per unit U1 to U6"]
    direction LR
    FD["Functional<br/>design"] --> NFR["NFR<br/>requirements"]
    NFR --> CG["Code generation<br/>plan, then code"]
    CG --> BT["Build and test<br/>of the unit"]
    BT --> G{"👥 Team<br/>gate"}
    G -. next unit .-> FD
  end
  subgraph R3["Finish"]
    direction LR
    FB["Final build and test<br/>whole product"] --> DOC["Docs carried back<br/>+ final README"]
  end
  R1 --> R2 --> R3

  classDef input fill:#FFE8CC,stroke:#F08C00,color:#5C3A00
  classDef stage fill:#D0EBFF,stroke:#1971C2,color:#0B3B66
  classDef gate fill:#FFF3BF,stroke:#F59F00,color:#5C4400
  classDef done fill:#D3F9D8,stroke:#2F9E44,color:#0B4019
  class V input
  class WD,RA,US,WP,AD,UG,FD,NFR,CG,BT stage
  class G gate
  class FB,DOC done
  style R1 fill:#F8F9FA,stroke:#DEE2E6
  style R2 fill:#F8F9FA,stroke:#DEE2E6
  style R3 fill:#F8F9FA,stroke:#DEE2E6
```

Each Inception stage also ended at a team gate. Within a unit, stages that added nothing were skipped (for example NFR Design), as recorded in `aidlc-state.md`.

**Timeline (as it happened):**

```mermaid
timeline
  title Project timeline
  section Mid-semester milestone
    Nov 20–23 : Problem meeting : Vision + tech env docs
    Nov 23 : AI-DLC Inception, complete
    Nov 24 : 🛑 Milestone due
  section Final project
    Nov 26 : U1 Foundation : U2 Import and Timeline
    Nov 26–27 : U3 Note Organizer
    Nov 28 : U4 Daily Journal
    Dec 1 : U5 Trip Q&A
    Dec 8 : U6 Sample Data and Evaluation : Final build and test : Docs carried back
    Dec 16 : 🏁 Final project due
```

## Repository layout

| Path | Contents |
|---|---|
| `trip_journal/` | Application package: `api/` (FastAPI routes), `pages/` (Jinja2 templates, htmx, `journal.js`, `chat.js`, CSS), `services/`, `agent/` (agent loop, tools, organizer, journal and chat agents, `prompts/`), `domain/` (import schema, grounding, journal merge), `data/` (SQLite repositories), `places/` (place lookup), `evaluation/` (evaluation runner and scoring), `config.py`, `main.py` |
| `tests/` | `unit/`, `agent/`, `api/`, `property/` (Hypothesis), `perf/` (slow speed checks), `fixtures/`, `strategies.py` |
| `scripts/` | `evaluate.py` (evaluation), `make_reference_trip.py` (large generated trip for speed checks), `check_u5_model.py` (real-model chat check) |
| `sample_data/` | `trip_kyoto.json`, `trip_taipei.json` (synthetic demo trips), `minimal_trip.json` (test trip) |
| `evaluation/` | `note_labels.json`, `questions.json`, `results/` and `manual_review/` (only the final runs are committed), `README.md` |
| `reports/` | `u6-sample-data-review.md` (team review of the sample data) |
| `docs/` | `vision.md`, `technical-environment.md` (AI-DLC inputs), `import-format.md` (trip file format), `HANDOFF-U6.md` (hand-off between sessions before U6), `images/` (banner, diagrams, code map) |
| `aidlc-docs/` | AI-DLC artifacts: `inception/`, `construction/` (per-unit designs, plans, code summaries, `build-and-test/`), `aidlc-state.md`, `audit.md` |
| `CLAUDE.md`, `AGENTS.md` | AI-DLC v1.0.1 core workflow for Claude Code and for Codex |
| `.aidlc-rule-details/` | AI-DLC v1.0.1 rule details |
| `PROMPT_LOG.md` | Prompts that produced code, numbered to match the code tags |
| `pyproject.toml`, `uv.lock` | Project, dependencies and tool settings (ruff, mypy, pytest) |

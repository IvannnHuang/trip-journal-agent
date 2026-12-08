# Documentation Carry-back Plan (after Construction)

**Purpose**: bring the project documents in line with what Construction built, for the final submission. Construction is complete (final Build and Test approved 2026-12-08). Operations is a placeholder in AI-DLC v1.0.1.

## Steps
- [x] 1. Collect every change made during Construction that differs from the Inception documents: Functional Design interface changes and assumptions per unit, Code Generation deviations (D-*), Build and Test fixes (#17, #25, #43, #44, #46, #47, #51, #52), accepted known limits, and the evaluation results
- [x] 2. `aidlc-docs/inception/requirements/requirements.md`: carry the changes back (per Q2)
- [x] 3. `aidlc-docs/inception/user-stories/stories.md` (and `personas.md` if affected): carry the changes back (per Q2)
- [x] 4. `aidlc-docs/inception/application-design/`: carry the changes back (per Q2)
- [x] 5. `docs/vision.md` and `docs/technical-environment.md`: carry the changes back (per Q2)
- [x] 6. Codex rule file (per Q1)
- [x] 7. `README.md` final version (per Q3)
- [x] 8. Cleanup from `docs/HANDOFF-U6.md` §2.3: remove the `trip-journal-u5-bt` entry (port 8793) from `.claude/launch.json`; check the README "Repository layout" against the real tree; W-1 favicon (per Q4)
- [x] 9. Check links and Markdown; update `aidlc-state.md`, `audit.md`, `PROMPT_LOG.md`

## Questions

## Question 1
Codex was used in U4 and U5 (a read-only review of the U4 question plan; implementation of the approved U4 and U5 backend and frontend code steps in worktrees). Claude Code ran the AI-DLC workflow, wrote each Codex task prompt from the approved plan and reviewed every diff before it was applied. No `AGENTS.md` is committed. What do we do?

A) Add `AGENTS.md` now with the same AI-DLC v1.0.1 core workflow as `CLAUDE.md` (the AI-DLC setup for Codex), and say in the README exactly how Codex was used and that `AGENTS.md` was added at the end, after the Codex work

B) Do not add `AGENTS.md`; explain in the README that Codex only ran task prompts written by Claude Code from approved plans and never ran the workflow itself

C) Other (please describe after [Answer]: tag below)

[Answer]: A - add AGENTS.md (same AI-DLC v1.0.1 core workflow) and state in the README how Codex was used and that AGENTS.md was added after the Codex work

## Question 2
How deep should the carry-back into the Inception documents and `docs/` go?

A) Fix every statement that is now wrong in place, marked "(changed in Construction, <unit>: <reason>)", and add a "Changes during Construction" table at the end of each document; keep the original text where it is still true

B) Only add a "Changes during Construction" table at the end of each document; leave the original text unchanged

C) Rewrite the documents to describe only the final product

D) Other (please describe after [Answer]: tag below)

[Answer]: A - fix wrong statements in place with a "(changed in Construction, <unit>: <reason>)" mark, plus a "Changes during Construction" table per document

## Question 3
What should the final `README.md` look like?

A) Final version: team and NetIDs, agents used (Claude Code, Codex) and AI-DLC v1.0.1, what the product does, how to install and run, how to run the tests and the evaluation, evaluation results with targets, known limits, repository layout; the mid-semester proposal sections (problem, LLM integration, collaboration plan) kept but updated to what was built

B) Keep the mid-semester README and add a "Final" section at the top

C) Other (please describe after [Answer]: tag below)

[Answer]: A - full final README; proposal sections kept and updated to what was built

## Question 4
Finding W-1 (no favicon: browsers log one 404 console error):

A) Add a tiny inline favicon link in the base template (one line, plus a page test), tagged in the prompt log

B) Leave it as a recorded cosmetic finding

C) Other (please describe after [Answer]: tag below)

[Answer]: A - inline favicon in the base template plus a page test

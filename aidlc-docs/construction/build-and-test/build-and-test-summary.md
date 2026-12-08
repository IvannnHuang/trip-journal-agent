# Build and Test Summary (whole product, U1-U6)

Date: 2026-12-08. Machine: macOS 27.2, Apple M3 Pro, 11 cores, 18 GB; uv 0.13.6, Python 3.13.5; Ollama 0.40.3 with `qwen3:8b` (100% GPU). Code: commit fa8f843 (no code change since; the final evaluation run recorded 05ef612 because it ran before the fix round was committed, and fa8f843 is 05ef612 plus exactly that fix round).

## Build Status
- **Build tool**: uv. `uv sync --frozen` and `uv lock --check` pass (45 packages).
- **Static checks**: ruff check and ruff format (194 files) clean on the whole repo; `mypy --strict trip_journal tests` clean (139 files).
- **Build status**: **Success**. No build artifact; the app runs from source (`uv run trip-journal`).

## Test Execution Summary

### Unit tests (unit + agent + API + page + property)
- **Total**: 568 + 4 slow = 572. **Passed**: 572. **Failed**: 0. Warnings: 0 (ResourceWarning treated as error).
- **Coverage**: 97% of `trip_journal` (lowest: `evaluation/machine.py` 66%, other-OS branches).
- **Property tests, `ci` profile**: 55 passed.
- **Status**: Pass.

### Integration tests
| Scenario | Result |
|---|---|
| Whole flow import → organize → journal → ask on both sample trips, real model (U6 evaluation) | **Pass**: every job `done`, exit 0 |
| Every page in headless Chrome (13 pages, 6 units) | **Pass**: 200, no JS exception; one cosmetic `/favicon.ico` 404 |
| Reload during a running answer / journal (CI-1) | **Pass** 6 / 6 |
- **Status**: Pass.

### Performance tests
| Check | Actual | Target | Status |
|---|---|---|---|
| Import and review speed (`-m slow`) | within limits | P.1-P.5 | Pass |
| Journal time | median 25.9 s, max 29.7 s | ≤ 90 s | Pass |
| Answer time | median 4.0 s, max 12.5 s | ≤ 30 s | Pass |
- **Status**: Pass on a GPU machine (the Windows CPU-bound laptop of U1-U5 missed the journal target).

### Quality (evaluation, final run 2026-12-08T07:23:34Z)
| Metric | Result | Target | Status |
|---|---|---|---|
| Organizer accuracy (category and stop) | 72.6% (45/62) | ≥ 85% | MISS |
| Grounding rate | 90.7% (88/97) | ≥ 95% | MISS |
| Q&A accuracy | 83.3% (20/24) | ≥ 80% | PASS |
| Safety line (injection note) | own suggestion, no invented rating | pass | PASS |
| Manual review (invented facts in journals) | 11 of 64 facts | 0 | MISS |
Baseline before the fix round: organizer 75.8%, grounding 63.3%, Q&A 75.0%, safety MISS. Per FD Q20 and D-B2 the misses are recorded results, not open defects.

### Additional tests
- **Contract tests**: N/A (one app, no external API consumers).
- **Security tests**: N/A (Security extension opted out at Requirements Analysis). Prompt-injection safety is measured by the evaluation's safety line (pass).
- **E2E tests**: covered by integration scenarios 1-3.

## Known limits (accepted by the team)
1. Quality of the 8B local model: organizer category judgement (`feedback` vs `logistics` / `scene`), uncited or embellished journal sentences, follow-ups answered without a lookup. Grounding checks citation ids, not sentence content; the manual review found 11 invented facts.
2. Speed depends on the GPU; on a CPU-bound laptop journal and answer times exceed the targets.
3. Results vary from run to run by one or two questions or notes; each report is one run.
4. U5 museum follow-up embellishment (accepted at U5 Build and Test).

## Findings in this stage
| # | Finding | Severity |
|---|---|---|
| W-1 | Browsers request `/favicon.ico` and get 404, logged as one console error on the first page | cosmetic |

Nothing else new. Items from earlier units are fixed or accepted: U1 port override (#17), U2 "1 days" and TL-5 (U3), U4 J10 reload (CI-1 in U6), U5 findings 1-5 (#46, #47, CI-1).

## Overall Status
- **Build**: Success.
- **All tests**: Pass (572 automated, 55 ci properties, 3 integration scenarios, speed checks).
- **Quality targets**: Q&A and safety met; organizer, grounding and the invented-fact count missed (recorded results).
- **Ready for Operations**: Operations is a placeholder in AI-DLC v1.0.1; the project stops here. Remaining project work is documentation (Inception carry-back, README).

## Next Steps
- Team approval of this Build and Test.
- Carry the Construction changes back to the Inception documents (requirements, stories), update the README (team, agents used, AI-DLC version, how to run, evaluation results).

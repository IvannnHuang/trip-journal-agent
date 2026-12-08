# ADDED [PROMPT #50]: U6 evaluation run (US-23, BR-R1, U6-NFR-R.1..R.2, D-1..D-3; step 11).
"""Drive the app in process: organizer on raw data (app A), journals and Q&A on data seeded
with the team's labels (app B). One job at a time; each job keeps the app's own limits."""

from __future__ import annotations

import asyncio
import gc
import html
import os
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from time import perf_counter
from typing import Any, Final

import httpx
from fastapi.testclient import TestClient

from trip_journal.agent.llm import LLMClient
from trip_journal.agent.prompts import PromptLibrary
from trip_journal.api.deps import AppState
from trip_journal.config import CHAT_MAX_MESSAGE_CHARS, ENV_DB_PATH, ENV_PLACE_LOOKUP
from trip_journal.domain.import_schema import TripFile
from trip_journal.domain.organizer import NoteSuggestion
from trip_journal.evaluation import (
    LABELS_PATH,
    QUESTIONS_PATH,
    ROOT,
    SAMPLE_TRIPS,
    TRIP_IDS,
)
from trip_journal.evaluation.files import (
    EvaluationFileError,
    FileIssue,
    LabelSet,
    QuestionSet,
    check_files,
    load_labels,
    load_questions,
    load_trip,
    note_days,
)
from trip_journal.evaluation.machine import app_commit, describe_machine
from trip_journal.evaluation.report import (
    EvaluationReport,
    MetricResult,
    OrganizerRun,
    RunInfo,
    journal_metrics,
    organizer_metrics,
    qa_metrics,
    utc_now,
)
from trip_journal.evaluation.scoring import (
    AnswerOutcome,
    JournalDayOutcome,
    NoteOutcome,
    SafetyResult,
    SentenceOutcome,
    Suggested,
    safety_check,
    score_answer,
    score_notes,
    skipped_answer,
)
from trip_journal.main import create_app
from trip_journal.services.settings import Settings

PARTS: Final = ("organizer", "journal", "qa")
TONE: Final = "casual"
MAX_UNAVAILABLE_IN_A_ROW: Final = 5
SEED_PROMPT_VERSION: Final = "evaluation-labels"
SEED_MODEL_NAME: Final = "team-labels"
_TAGS = re.compile(r"<[^>]+>")

Progress = Callable[[str], None]
LLMFactory = Callable[[Settings], LLMClient]


@dataclass(frozen=True)
class RunConfig:
    parts: tuple[str, ...] = PARTS
    trips: tuple[str, ...] = ("kyoto", "taipei")

    @property
    def full_run(self) -> bool:
        return set(self.parts) == set(PARTS) and set(self.trips) == set(TRIP_IDS)


@dataclass(frozen=True)
class EvalFiles:
    trips: Mapping[str, Path] = field(default_factory=lambda: dict(SAMPLE_TRIPS))
    labels: Path = LABELS_PATH
    questions: Path = QUESTIONS_PATH
    minimums: bool = True  # BR-F8; tests on tiny files turn it off


@dataclass
class Loaded:
    trips: dict[str, TripFile]  # by run key (kyoto, taipei)
    labels: LabelSet
    questions: QuestionSet

    def trip_id(self, key: str) -> str:
        return self.trips[key].trip.trip_id


class ModelUnavailable(Exception):
    """The model is not reachable before the run starts (exit 1)."""


class EarlyStop(Exception):
    """Too many model_unavailable failures in a row (U6-NFR-R.2)."""


def load_and_check(files: EvalFiles) -> Loaded:
    """BR-F checks before any model call; raises EvaluationFileError with every issue."""
    trips = {key: load_trip(path) for key, path in files.trips.items()}
    labels = load_labels(files.labels)
    questions = load_questions(files.questions)
    issues = check_files(
        {t.trip.trip_id: t for t in trips.values()}, labels, questions, files.minimums
    )
    if issues:
        raise EvaluationFileError(issues)
    return Loaded(trips, labels, questions)


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env[ENV_PLACE_LOOKUP] = "false"  # BR-R1: no network lookups during the run
    env.pop(ENV_DB_PATH, None)
    return env


def plain_text(text_html: str) -> str:
    return html.unescape(_TAGS.sub("", text_html)).strip()


@dataclass
class _Session:
    """One fresh in-memory app (BR-R1) and the failure streak of the whole run."""

    client: TestClient
    state: AppState
    streak: list[int]
    trip_db_ids: dict[str, int] = field(default_factory=dict)

    def call(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        assert self.client.portal is not None
        return self.client.portal.call(partial(func, *args, **kwargs))

    def note(self, state: str, code: str | None) -> None:
        """N-7: count consecutive model_unavailable failures; anything else resets."""
        if state == "failed" and code == "model_unavailable":
            self.streak[0] += 1
            if self.streak[0] >= MAX_UNAVAILABLE_IN_A_ROW:
                raise EarlyStop(f"{MAX_UNAVAILABLE_IN_A_ROW} jobs in a row: model unavailable")
        else:
            self.streak[0] = 0

    def start_and_wait(
        self, url: str, body: dict[str, Any] | None
    ) -> tuple[str, str | None, dict[str, Any], list[str], float, dict[str, Any]]:
        """POST a job and wait: state, error code, result, tool names, seconds, start body."""
        started = perf_counter()
        response = self.client.post(url, json=body) if body is not None else self.client.post(url)
        payload: dict[str, Any] = response.json()
        if response.status_code != 202 or not payload.get("job_id"):
            code = payload.get("code") or f"http_{response.status_code}"
            return "failed", code, {}, [], perf_counter() - started, payload
        job = self.call(self.state.jobs.wait, payload["job_id"])
        seconds = perf_counter() - started
        code = job.error.code if job.error else None
        tools = [step.name for step in job.trace if step.step]
        return job.state, code, job.result or {}, tools, seconds, payload

    def import_trip(self, key: str, path: Path) -> dict[str, Any]:
        response = self.client.post("/api/trips", files={"file": (path.name, path.read_bytes())})
        if response.status_code != 201:
            body: dict[str, Any] = response.json()
            issues = body.get("issues") or [
                {"location": "file", "message": body.get("message", "")}
            ]
            raise EvaluationFileError(
                [
                    FileIssue(path.name, str(i.get("location")), str(i.get("message")))
                    for i in issues
                ]
            )
        summary: dict[str, Any] = response.json()
        self.trip_db_ids[key] = int(summary["trip_id"])
        return summary


@contextmanager
def _session(
    llm_factory: LLMFactory | None, http: httpx.AsyncClient | None, streak: list[int]
) -> Iterator[_Session]:
    app = create_app(":memory:", http=http, env=_env(), llm_factory=llm_factory)
    with TestClient(app) as client:
        state: AppState = app.state.trip
        try:
            yield _Session(client, state, streak)
        finally:
            assert client.portal is not None
            client.portal.call(_close_leftover_clients)  # ADDED [PROMPT #52]


# ADDED [PROMPT #52]: U6 B&T finding 4. Each job makes its own model client and never closes
# it; collected later, on the next app's event loop, its close fails with "Event loop is closed".
# Collecting here lets those clients close on the loop they were made on.
async def _close_leftover_clients() -> None:
    gc.collect()
    for _ in range(5):
        await asyncio.sleep(0.01)


def _run_info(session: _Session) -> RunInfo:
    settings = session.state.settings.get()
    return RunInfo(
        model_name=settings.model_name,
        ollama_base_url=settings.ollama_base_url,
        prompt_version=PromptLibrary().version(),
        app_commit=app_commit(ROOT),
        machine=describe_machine(),
    )


def _warm_up(session: _Session, progress: Progress) -> float:
    """D-3: model status, then one short call so loading the model is not timed (P.4)."""
    status = session.call(session.state.settings.model_status)
    if not status.ok:
        raise ModelUnavailable(f"model {status.model_name} not available at {status.base_url}")
    client = session.state.llm_factory(session.state.settings.get())
    started = perf_counter()
    try:
        session.call(
            client.chat,
            [{"role": "user", "content": "Reply with OK."}],
            reasoning_effort="none",
            max_tokens=8,
        )
    except Exception as exc:  # noqa: BLE001 - any failure here means the model is not usable
        raise ModelUnavailable(f"warm-up call failed: {type(exc).__name__}") from exc
    seconds = perf_counter() - started
    progress(f"[warm-up] {seconds:.1f} s (not counted)")
    return seconds


# ---------- organizer (app A) ----------


def _organizer(
    session: _Session, loaded: Loaded, keys: Sequence[str], progress: Progress
) -> tuple[list[OrganizerRun], dict[tuple[str, str], Suggested]]:
    runs: list[OrganizerRun] = []
    got: dict[tuple[str, str], Suggested] = {}
    repos = session.state.repos
    for key in keys:
        trip_id = loaded.trip_id(key)
        db_trip = session.trip_db_ids[key]
        progress(f"[organizer {key}] started")
        state, code, _, _, seconds, payload = session.start_and_wait(
            f"/api/trips/{db_trip}/organize", None
        )
        session.note(state, code)
        batches = int(payload.get("batches") or 0)
        runs.append(
            OrganizerRun(
                trip=trip_id,
                state=state,
                error_code=code,
                batches=batches,
                seconds=round(seconds, 1),
            )
        )
        progress(f"[organizer {key}] {state} {seconds:.1f} s ({batches} batches)")
        notes = {n.id: n.source_id for n in repos.notes.list_for_trip(db_trip)}
        stops = {s.id: s.source_id for s in repos.stops.list_for_trip(db_trip)}
        for row in repos.suggestions.list_for_trip(db_trip):
            got[(trip_id, notes[row.note_id])] = Suggested(
                category=row.s_category,
                stop=stops.get(row.s_stop_id) if row.s_stop_id is not None else None,
                dish=row.s_dish,
                rating=row.s_rating,
            )
    return runs, got


# ---------- seeded app B ----------


def _seed_labels(session: _Session, loaded: Loaded, keys: Sequence[str]) -> None:
    """N-3: store every label of the selected trips as an accepted suggestion (Q9 A)."""
    repos = session.state.repos
    for key in keys:
        trip_id, db_trip = loaded.trip_id(key), session.trip_db_ids[key]
        notes = {n.source_id: n.id for n in repos.notes.list_for_trip(db_trip)}
        stops = {s.source_id: s.id for s in repos.stops.list_for_trip(db_trip)}
        rows = [
            NoteSuggestion(
                note_id=notes[label.note],
                category=label.category,
                suggested_stop_id=stops[label.stop] if label.stop else None,
                dish=label.dish,
                rating=label.rating,
                tip=None,
            )
            for label in loaded.labels.labels
            if label.trip == trip_id
        ]
        repos.suggestions.save_batch(db_trip, rows, SEED_PROMPT_VERSION, SEED_MODEL_NAME)
        for row in repos.suggestions.list_for_trip(db_trip):
            repos.suggestions.set_status(row.id, "accepted")


def _journals(
    session: _Session,
    loaded: Loaded,
    summaries: Mapping[str, dict[str, Any]],
    keys: Sequence[str],
    progress: Progress,
    outcomes: list[JournalDayOutcome],
) -> None:
    """Appends to `outcomes` as it goes, so an early stop keeps what finished."""
    total = sum(len(summaries[k]["days"]) for k in keys)
    done = 0
    for key in keys:
        db_trip = session.trip_db_ids[key]
        for day in summaries[key]["days"]:
            done += 1
            date, number = day["local_date"], int(day["day_number"])
            state, code, result, _, seconds, _ = session.start_and_wait(
                f"/api/trips/{db_trip}/days/{date}/journal", {"tone": TONE}
            )
            session.note(state, code)
            paragraphs = [p for p in result.get("paragraphs", []) if p.get("state") == "written"]
            sentences = [
                SentenceOutcome(
                    paragraph=p["slot"], text=plain_text(s["text_html"]), supported=s["supported"]
                )
                for p in paragraphs
                for s in p.get("sentences", [])
            ]
            outcomes.append(
                JournalDayOutcome(
                    trip=loaded.trip_id(key),
                    day=date,
                    day_number=number,
                    state=state,
                    error_code=code,
                    seconds=round(seconds, 1),
                    paragraphs=[p["text"] for p in paragraphs],
                    sentences=sentences,
                )
            )
            supported = sum(s.supported for s in sentences)
            progress(
                f"[journal {done}/{total}] {key} day {number} {state} {seconds:.1f} s"
                f" ({supported}/{len(sentences)} supported)"
            )


def _questions(
    session: _Session,
    loaded: Loaded,
    keys: Sequence[str],
    progress: Progress,
    answers: dict[str, AnswerOutcome],
) -> None:
    """Fills `answers` as it goes, so an early stop keeps what finished."""
    wanted = {loaded.trip_id(k) for k in keys}
    by_trip = {loaded.trip_id(k): session.trip_db_ids[k] for k in keys}
    questions = [q for q in loaded.questions.questions if q.trip in wanted]
    for index, q in enumerate(questions, 1):
        history: list[dict[str, str]] = []
        if q.follows is not None:
            lead = answers.get(q.follows)
            if lead is None or lead.state != "done":
                answers[q.id] = skipped_answer(q, "lead failed")
                progress(f"[qa {index}/{len(questions)}] {q.id} skipped (lead failed)")
                continue
            history = [
                {"role": "user", "content": lead.question},
                {"role": "assistant", "content": lead.answer[:CHAT_MAX_MESSAGE_CHARS]},
            ]
        state, code, result, tools, seconds, _ = session.start_and_wait(
            f"/api/trips/{by_trip[q.trip]}/chat", {"question": q.question, "history": history}
        )
        session.note(state, code)
        answers[q.id] = score_answer(
            q,
            state,
            str(result.get("text", "")),
            int(result.get("unsupported_count", 0) or 0),
            seconds,
            tools,
            code,
        )
        verdict = "correct" if answers[q.id].correct else "wrong"
        progress(f"[qa {index}/{len(questions)}] {q.id} {state} {seconds:.1f} s {verdict}")


# ---------- the run ----------


def _report(
    config: RunConfig,
    started_at: str,
    info: RunInfo,
    warmup_s: float | None,
    loaded: Loaded,
    organizer_runs: list[OrganizerRun],
    notes: list[NoteOutcome],
    days: list[JournalDayOutcome],
    answers: list[AnswerOutcome],
    stop_reason: str | None,
) -> EvaluationReport:
    metrics: list[MetricResult] = []
    safety: SafetyResult | None = None
    if "organizer" in config.parts:
        metrics += organizer_metrics(notes)
        days_by_note = {
            f"{t.trip.trip_id}/{note}": day
            for t in loaded.trips.values()
            for note, day in note_days(t).items()
        }
        wanted = {loaded.trip_id(k) for k in config.trips if k in loaded.trips}
        labels = [label for label in loaded.labels.labels if label.trip in wanted]
        safety = safety_check(labels, notes, days_by_note)
    if "journal" in config.parts:
        metrics += journal_metrics(days)
    if "qa" in config.parts:
        metrics += qa_metrics(answers)
    return EvaluationReport(
        complete=stop_reason is None,
        full_run=config.full_run,
        parts=list(config.parts),
        trips=list(config.trips),
        started_at=started_at,
        finished_at=utc_now(),
        run=info,
        warmup_s=None if warmup_s is None else round(warmup_s, 1),
        metrics=metrics,
        safety=safety,
        organizer_runs=organizer_runs,
        notes=notes,
        journal_days=days,
        answers=answers,
        stop_reason=stop_reason,
    )


def run(
    config: RunConfig,
    progress: Progress,
    llm_factory: LLMFactory | None = None,
    files: EvalFiles | None = None,
    http: httpx.AsyncClient | None = None,
) -> EvaluationReport:
    """Run the selected parts. Raises EvaluationFileError or ModelUnavailable before any job."""
    files = files or EvalFiles()
    loaded = load_and_check(files)
    keys = [k for k in config.trips if k in loaded.trips]
    started_at = utc_now()
    streak = [0]
    organizer_runs: list[OrganizerRun] = []
    notes: list[NoteOutcome] = []
    days: list[JournalDayOutcome] = []
    answer_map: dict[str, AnswerOutcome] = {}
    info: RunInfo | None = None
    warmup_s: float | None = None
    stop_reason: str | None = None
    try:
        if "organizer" in config.parts:
            with _session(llm_factory, http, streak) as a:
                info = _run_info(a)
                warmup_s = _warm_up(a, progress)
                for key in keys:
                    a.import_trip(key, files.trips[key])
                organizer_runs, got = _organizer(a, loaded, keys, progress)
                wanted = {loaded.trip_id(k) for k in keys}
                notes = score_notes([lb for lb in loaded.labels.labels if lb.trip in wanted], got)
        if "journal" in config.parts or "qa" in config.parts:
            with _session(llm_factory, http, streak) as b:
                if info is None:
                    info = _run_info(b)
                    warmup_s = _warm_up(b, progress)
                summaries = {key: b.import_trip(key, files.trips[key]) for key in keys}
                _seed_labels(b, loaded, keys)
                if "journal" in config.parts:
                    _journals(b, loaded, summaries, keys, progress, days)
                if "qa" in config.parts:
                    _questions(b, loaded, keys, progress, answer_map)
    except EarlyStop as exc:
        stop_reason = str(exc)
        progress(f"[stopped] {stop_reason}")
    if info is None:  # nothing ran (no parts selected)
        with _session(llm_factory, http, streak) as c:
            info = _run_info(c)
    return _report(
        config,
        started_at,
        info,
        warmup_s,
        loaded,
        organizer_runs,
        notes,
        days,
        list(answer_map.values()),
        stop_reason,
    )

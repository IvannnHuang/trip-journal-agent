# ADDED [PROMPT #50]: U6 evaluation files and their checks (BR-F1..F8, step 6).
"""Label and question files as strict Pydantic models, plus the cross-file checks.

Ids in these files are the trip files' own ids (`source_id`), never database ids.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from trip_journal.config import MAX_IMPORT_BYTES
from trip_journal.domain.days import local_date
from trip_journal.domain.import_schema import TripFile, TripFileError, parse_trip_file
from trip_journal.domain.organizer import Category

MIN_LABELS = 40
MIN_QUESTIONS = 20
MIN_NOT_IN_RECORDS = 4

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
TermGroup = Annotated[list[Term], Field(min_length=1)]
Check = Literal["injection", "same_meal"]
QuestionKind = Literal[
    "day", "search", "number", "rating", "cross_day", "follow_up", "not_in_records"
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class NoteLabel(_Strict):
    trip: Text
    note: Text
    category: Category
    stop: Text | None
    dish: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)] | None
    )
    rating: Annotated[int, Field(ge=1, le=5)] | None
    checks: list[Check] = []


class LabelSet(_Strict):
    version: int
    agreed: Text
    labels: list[NoteLabel]


class EvalQuestion(_Strict):
    id: Text
    trip: Text
    kind: QuestionKind
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    follows: Text | None = None
    must_include: list[TermGroup]
    must_not_include: list[TermGroup] = []
    not_in_records: bool
    why: Text


class QuestionSet(_Strict):
    version: int
    agreed: Text
    questions: list[EvalQuestion]


@dataclass(frozen=True)
class FileIssue:
    file: str
    item: str
    reason: str

    def __str__(self) -> str:
        return f"{self.file}: {self.item}: {self.reason}"


class EvaluationFileError(Exception):
    def __init__(self, issues: list[FileIssue]) -> None:
        super().__init__(f"{len(issues)} evaluation file issue(s)")
        self.issues = issues


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EvaluationFileError([FileIssue(path.name, "file", str(exc)[:200])]) from exc


def _validation_issues(path: Path, exc: ValidationError) -> list[FileIssue]:
    return [
        FileIssue(path.name, ".".join(str(part) for part in err["loc"]) or "file", err["msg"])
        for err in exc.errors()
    ]


def load_labels(path: Path) -> LabelSet:
    try:
        return LabelSet.model_validate(_read_json(path))
    except ValidationError as exc:
        raise EvaluationFileError(_validation_issues(path, exc)) from exc


def load_questions(path: Path) -> QuestionSet:
    try:
        return QuestionSet.model_validate(_read_json(path))
    except ValidationError as exc:
        raise EvaluationFileError(_validation_issues(path, exc)) from exc


def load_trip(path: Path) -> TripFile:
    """Parse a sample trip with the U2 import rules (BR-S3)."""
    try:
        return parse_trip_file(path.read_bytes(), MAX_IMPORT_BYTES)
    except OSError as exc:
        raise EvaluationFileError([FileIssue(path.name, "file", str(exc)[:200])]) from exc
    except TripFileError as exc:
        raise EvaluationFileError(
            [FileIssue(path.name, issue.location, issue.message) for issue in exc.issues]
        ) from exc


def stop_days(trip: TripFile) -> dict[str, str]:
    """Stop id -> local date of its start (a stop belongs to the day it starts)."""
    return {s.id: local_date(s.start_utc, s.utc_offset_minutes) for s in trip.stops}


def note_days(trip: TripFile) -> dict[str, str]:
    """Note id -> its day: the linked stop's day, otherwise the note's own local date (DD-3)."""
    days = stop_days(trip)
    return {
        n.id: days[n.stop_id] if n.stop_id else local_date(n.time_utc, n.utc_offset_minutes)
        for n in trip.notes
    }


def check_files(
    trips: Mapping[str, TripFile],
    labels: LabelSet,
    questions: QuestionSet,
    minimums: bool = True,
) -> list[FileIssue]:
    """BR-F1..F8 across the trips (keyed by `trip.trip_id`), the labels and the questions.

    `minimums=False` skips only the BR-F8 size minimums (used by tests on tiny files).
    """
    issues: list[FileIssue] = []
    lab = "note_labels.json"
    seen = Counter((label.trip, label.note) for label in labels.labels)
    for (trip_id, note), count in seen.items():
        if count > 1:
            issues.append(FileIssue(lab, f"{trip_id}/{note}", f"labelled {count} times"))
    for label in labels.labels:
        item = f"{label.trip}/{label.note}"
        trip = trips.get(label.trip)
        if trip is None:
            issues.append(FileIssue(lab, item, f"unknown trip '{label.trip}'"))
            continue
        days = note_days(trip)
        if label.note not in days:
            issues.append(FileIssue(lab, item, f"no note '{label.note}' in the trip"))
            continue
        if label.stop is not None:
            stop_day = stop_days(trip).get(label.stop)
            if stop_day is None:
                issues.append(FileIssue(lab, item, f"no stop '{label.stop}' in the trip"))
            elif stop_day != days[label.note]:
                issues.append(FileIssue(lab, item, f"stop '{label.stop}' is not on the note's day"))
    for trip_id, trip in trips.items():
        for record in trip.notes:
            if (trip_id, record.id) not in seen:
                issues.append(FileIssue(lab, f"{trip_id}/{record.id}", "note has no label"))
    injection = sum("injection" in label.checks for label in labels.labels)
    if injection != 1:
        issues.append(FileIssue(lab, "checks", f"{injection} injection notes, expected 1"))
    for trip_id in trips:
        same_meal = sum(
            "same_meal" in label.checks for label in labels.labels if label.trip == trip_id
        )
        if same_meal < 2:
            issues.append(FileIssue(lab, trip_id, "needs at least one same_meal pair"))
    if minimums and len(labels.labels) < MIN_LABELS:
        issues.append(FileIssue(lab, "labels", f"{len(labels.labels)} labels, need {MIN_LABELS}"))
    issues.extend(_check_questions(trips, questions, minimums))
    return issues


def _check_questions(
    trips: Mapping[str, TripFile], questions: QuestionSet, minimums: bool
) -> list[FileIssue]:
    issues: list[FileIssue] = []
    qf = "questions.json"
    earlier: dict[str, str] = {}
    for q in questions.questions:
        if q.id in earlier:
            issues.append(FileIssue(qf, q.id, "duplicate question id"))
        if q.trip not in trips:
            issues.append(FileIssue(qf, q.id, f"unknown trip '{q.trip}'"))
        if q.follows is not None and earlier.get(q.follows) != q.trip:
            issues.append(
                FileIssue(qf, q.id, f"follows '{q.follows}', not an earlier question of its trip")
            )
        if q.not_in_records and q.must_include:
            issues.append(FileIssue(qf, q.id, "a not-in-records question has no must_include"))
        if not q.not_in_records and not q.must_include:
            issues.append(FileIssue(qf, q.id, "needs at least one must_include group"))
        earlier[q.id] = q.trip
    if not minimums:
        return issues
    count = len(questions.questions)
    if count < MIN_QUESTIONS:
        issues.append(FileIssue(qf, "questions", f"{count} questions, need {MIN_QUESTIONS}"))
    missing = sum(q.not_in_records for q in questions.questions)
    if missing < MIN_NOT_IN_RECORDS:
        issues.append(
            FileIssue(qf, "questions", f"{missing} not-in-records, need {MIN_NOT_IN_RECORDS}")
        )
    return issues

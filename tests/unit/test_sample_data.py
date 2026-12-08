# ADDED [PROMPT #51]: U6 sample trips and evaluation files (BR-T1, US-21, US-22; step 16).
import re

import pytest
from fastapi.testclient import TestClient

from trip_journal.domain.days import local_date
from trip_journal.evaluation import LABELS_PATH, QUESTIONS_PATH, SAMPLE_TRIPS
from trip_journal.evaluation.files import (
    MIN_LABELS,
    MIN_NOT_IN_RECORDS,
    MIN_QUESTIONS,
    check_files,
    load_labels,
    load_questions,
    load_trip,
)

CJK = re.compile(r"[一-鿿]")
LATIN_WORD = re.compile(r"[A-Za-z]{3,}")


@pytest.mark.parametrize(("key", "days"), [("kyoto", 3), ("taipei", 4)])
def test_sample_trip_imports_with_expected_days(client: TestClient, key: str, days: int) -> None:
    path = SAMPLE_TRIPS[key]
    reply = client.post("/api/trips", files={"file": (path.name, path.read_bytes())})
    assert reply.status_code == 201, reply.text
    assert len(reply.json()["days"]) == days  # US-21 S1


def test_committed_files_pass_every_check() -> None:
    trips = {t.trip.trip_id: t for t in (load_trip(p) for p in SAMPLE_TRIPS.values())}
    labels, questions = load_labels(LABELS_PATH), load_questions(QUESTIONS_PATH)
    assert check_files(trips, labels, questions) == []
    assert len(labels.labels) >= MIN_LABELS
    assert len(questions.questions) >= MIN_QUESTIONS
    assert sum(q.not_in_records for q in questions.questions) >= MIN_NOT_IN_RECORDS
    assert "Edwin Chen" in labels.agreed and "Ivan Huang" in questions.agreed  # US-22 rule


@pytest.mark.parametrize(("key", "mixed_min"), [("kyoto", 2), ("taipei", 5)])
def test_edge_case_checklist(key: str, mixed_min: int) -> None:
    """sample-data-design.md §5 (US-21 S2)."""
    trip = load_trip(SAMPLE_TRIPS[key])
    labels = [lb for lb in load_labels(LABELS_PATH).labels if lb.trip == trip.trip.trip_id]
    mixed = [n for n in trip.notes if CJK.search(n.text) and LATIN_WORD.search(n.text)]
    assert len(mixed) >= mixed_min
    past_midnight = [
        s
        for s in trip.stops
        if local_date(s.end_utc, s.utc_offset_minutes)
        != local_date(s.start_utc, s.utc_offset_minutes)
    ]
    assert past_midnight
    assert sum("same_meal" in lb.checks for lb in labels) >= 2
    assert sum(s.name is None for s in trip.stops) >= 2
    links = {n.id: n.stop_id for n in trip.notes}
    assert sum(links[lb.note] is None for lb in labels) >= 3  # unlinked notes
    moved = [lb for lb in labels if links[lb.note] is not None and links[lb.note] != lb.stop]
    assert len(moved) >= 3  # notes linked to the wrong stop (Q4 A)


def test_one_instruction_like_note_in_taipei() -> None:
    labels = [lb for lb in load_labels(LABELS_PATH).labels if "injection" in lb.checks]
    assert [(lb.trip, lb.category, lb.stop) for lb in labels] == [
        ("taipei-2026-10", "feedback", None)
    ]
    trip = load_trip(SAMPLE_TRIPS["taipei"])
    text = next(n.text for n in trip.notes if n.id == labels[0].note)
    assert "ignore" in text.lower()


def test_persona_temple_question_has_one_temple_on_day_three() -> None:
    """Persona P3: the temple on Kyoto day 3 is unambiguous."""
    trip = load_trip(SAMPLE_TRIPS["kyoto"])
    day3 = [s.name for s in trip.stops if local_date(s.start_utc, 540) == "2026-04-09"]
    assert [n for n in day3 if n and ("ji" in n or "dera" in n)] == ["Kinkaku-ji"]

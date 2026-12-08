# ADDED [PROMPT #51]: U6 evaluation properties (plan step 19; PBT-02, PBT-03, PBT-07, PBT-08).
# AI-assisted, Claude Opus 5.5.
"""The 8 properties of the U6 business-rules "Testable Properties" table.

Pure functions and files only: no app, no model.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from hypothesis import given
from hypothesis import strategies as st

from tests.strategies import (
    answer_texts,
    case_and_accent_variants,
    label_sets,
    question_sets,
    skeleton_stops,
    trip_skeletons,
)
from trip_journal.domain.organizer import CATEGORIES
from trip_journal.evaluation.files import LabelSet, QuestionSet, load_labels, load_questions
from trip_journal.evaluation.machine import MachineInfo
from trip_journal.evaluation.report import (
    EvaluationReport,
    RunInfo,
    load_results,
    organizer_metrics,
    qa_metrics,
    write_results,
)
from trip_journal.evaluation.scoring import (
    Suggested,
    group_matches,
    normalize,
    ratio,
    score_answer,
    score_notes,
    timing_summary,
)

seconds_lists = st.lists(st.floats(0, 10_000, allow_nan=False, allow_infinity=False), max_size=30)


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


@st.composite
def labels_and_suggestions(draw: st.DrawFn) -> tuple[LabelSet, dict[tuple[str, str], Suggested]]:
    skeleton = draw(trip_skeletons())
    labels = LabelSet.model_validate(draw(label_sets(skeleton)))
    stops = [None, *skeleton_stops(skeleton)]
    got: dict[tuple[str, str], Suggested] = {}
    for label in labels.labels:
        if draw(st.integers(0, 4)) == 0:
            continue  # missing suggestion
        got[(label.trip, label.note)] = Suggested(
            category=draw(st.sampled_from(CATEGORIES)),
            stop=draw(st.sampled_from(stops)),
            dish=draw(st.sampled_from([None, label.dish, "other dish"])),
            rating=draw(st.one_of(st.none(), st.integers(1, 5))),
        )
    return labels, got


# P1 normalization idempotence (PBT-04 advisory)
@given(st.one_of(answer_texts, st.text(max_size=60)))
def test_normalize_is_idempotent(text: str) -> None:
    assert normalize(normalize(text)) == normalize(text)


# P2 matching ignores case and accents (BR-Q4, PBT-03)
@given(st.data(), answer_texts, st.lists(answer_texts, min_size=1, max_size=3))
def test_matching_ignores_case_and_accents(
    data: st.DataObject, answer: str, group: list[str]
) -> None:
    varied = data.draw(case_and_accent_variants(answer))
    assert normalize(varied) == normalize(answer)
    assert group_matches(group, varied) == group_matches(group, answer)
    varied_group = [data.draw(case_and_accent_variants(term)) for term in group]
    assert group_matches(varied_group, answer) == group_matches(group, answer)


# P3 a term inside an answer always matches (BR-Q4, PBT-03)
@given(answer_texts, answer_texts, answer_texts)
def test_term_inside_answer_matches(prefix: str, term: str, suffix: str) -> None:
    if not normalize(term):
        assert not group_matches([term], prefix + term + suffix)  # blank terms never match
        return
    assert group_matches([term], f"{prefix} {term} {suffix}")
    assert group_matches(["unrelated", term], prefix + " " + term + " " + suffix)


# P4 ratio range (BR-O, BR-G, BR-Q; PBT-03)
@given(st.integers(0, 1000), st.integers(0, 1000))
def test_ratio_is_a_share_or_not_run(a: int, b: int) -> None:
    numerator, denominator = min(a, b), max(a, b)
    value = ratio(numerator, denominator)
    if denominator == 0:
        assert value is None
        return
    assert value is not None and 0.0 <= value <= 1.0
    assert (value == 1.0) == (numerator == denominator)


# P5 organizer scoring (BR-O1..O3, PBT-03)
@given(labels_and_suggestions())
def test_strict_accuracy_never_beats_category_or_stop(
    case: tuple[LabelSet, dict[tuple[str, str], Suggested]],
) -> None:
    labels, got = case
    outcomes = score_notes(labels.labels, got)
    assert [(o.trip, o.note) for o in outcomes] == [(x.trip, x.note) for x in labels.labels]
    for outcome in outcomes:
        assert not outcome.correct or (outcome.category_ok and outcome.stop_ok)
        assert outcome.missing == ((outcome.trip, outcome.note) not in got)
    total = len(outcomes)
    strict = ratio(sum(o.correct for o in outcomes), total)
    category = ratio(sum(o.category_ok for o in outcomes), total)
    stop = ratio(sum(o.stop_ok for o in outcomes), total)
    if total == 0:
        assert strict is None
    else:
        assert strict is not None and category is not None and stop is not None
        assert strict <= min(category, stop)


# P6 timing summary (BR-T4, PBT-03)
@given(seconds_lists)
def test_median_between_min_and_max(seconds: list[float]) -> None:
    summary = timing_summary(seconds)
    if not seconds:
        assert summary is None
        return
    assert summary is not None and summary.count == len(seconds)
    assert round(min(seconds), 1) <= summary.median <= summary.maximum
    assert summary.maximum in {round(s, 1) for s in seconds}


# P7 label and question files round-trip (PBT-02)
@given(trip_skeletons().flatmap(label_sets), question_sets())
def test_label_and_question_files_round_trip(
    labels_data: dict[str, Any], questions_data: dict[str, Any]
) -> None:
    labels = LabelSet.model_validate(labels_data)
    questions = QuestionSet.model_validate(questions_data)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        assert load_labels(_write(folder / "l.json", labels.model_dump_json())) == labels
        assert load_questions(_write(folder / "q.json", questions.model_dump_json())) == questions


# P8 results file round-trip (PBT-02)
@given(labels_and_suggestions(), question_sets(), st.data())
def test_results_file_round_trip(
    case: tuple[LabelSet, dict[tuple[str, str], Suggested]],
    questions_data: dict[str, Any],
    data: st.DataObject,
) -> None:
    labels, got = case
    notes = score_notes(labels.labels, got)
    answers = [
        score_answer(
            q,
            data.draw(st.sampled_from(["done", "failed"])),
            data.draw(answer_texts),
            data.draw(st.integers(0, 5)),
            data.draw(st.floats(0, 120, allow_nan=False)),
        )
        for q in QuestionSet.model_validate(questions_data).questions
    ]
    report = EvaluationReport(
        complete=data.draw(st.booleans()),
        full_run=False,
        parts=["organizer", "qa"],
        trips=["mini"],
        started_at="2026-12-09T10:15:00Z",
        finished_at="2026-12-09T10:25:00Z",
        run=RunInfo(
            model_name="qwen3:8b",
            ollama_base_url="http://localhost:11434/v1",
            prompt_version="abc123def456",
            app_commit="c0ffee1",
            machine=MachineInfo(os="macOS", cpu="Apple M3 Pro", cores=11, memory_gb=18),
        ),
        warmup_s=data.draw(st.one_of(st.none(), st.floats(0, 60, allow_nan=False))),
        metrics=organizer_metrics(notes) + qa_metrics(answers),
        safety=None,
        notes=notes,
        answers=answers,
    )
    with tempfile.TemporaryDirectory() as tmp:
        assert load_results(write_results(report, Path(tmp))) == report

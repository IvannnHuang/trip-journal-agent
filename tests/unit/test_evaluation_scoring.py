# ADDED [PROMPT #51]: U6 scoring rules BR-O, BR-G, BR-Q, BR-T4 with fixed cases (step 17).
from typing import Any

import pytest

from trip_journal.evaluation.files import EvalQuestion, NoteLabel
from trip_journal.evaluation.scoring import (
    JournalDayOutcome,
    SentenceOutcome,
    Suggested,
    grounding,
    group_matches,
    normalize,
    ratio,
    safety_check,
    score_answer,
    score_note,
    score_notes,
    skipped_answer,
    timing_summary,
)


def nl(note: str, **fields: Any) -> NoteLabel:
    base: dict[str, Any] = {"trip": "t", "note": note, "category": "food", "stop": "s1",
                            "dish": None, "rating": None, "checks": []}  # fmt: skip
    return NoteLabel.model_validate(base | fields)


def eq(**fields: Any) -> EvalQuestion:
    base: dict[str, Any] = {"id": "q1", "trip": "t", "kind": "search", "question": "Q?",
                            "must_include": [["pastel", "nata"], ["2.80", "2,80"]],
                            "not_in_records": False, "why": "test"}  # fmt: skip
    return EvalQuestion.model_validate(base | fields)


def test_normalize_folds_case_accents_and_spaces() -> None:
    assert normalize("  Café   A\tBRASILEIRA ") == "cafe a brasileira"
    assert normalize("Bacalhau à Brás") == "bacalhau a bras"
    assert normalize("金閣寺 Entrance") == "金閣寺 entrance"


@pytest.mark.parametrize(
    ("group", "answer", "expected"),
    [
        (["Kinkaku-ji", "Golden Pavilion"], "We saw the golden pavilion [stop:3].", True),
        (["cafe"], "At the CAFÉ we had coffee.", True),
        (["胡椒餅"], "We had 胡椒餅 at Raohe.", True),
        (["6,800", "6800"], "The bill was 6800 yen.", True),
        (["Ningxia"], "We went to Raohe.", False),
    ],
)
def test_group_matches(group: list[str], answer: str, expected: bool) -> None:
    assert group_matches(group, answer) is expected


def test_ratio() -> None:
    assert ratio(3, 4) == 0.75
    assert ratio(0, 0) is None


def test_note_correct_only_when_category_and_stop_match() -> None:
    label = nl("n1", dish="pastel de nata", rating=4)
    right = score_note(
        label, Suggested(category="food", stop="s1", dish="Pastel de nata", rating=4)
    )
    assert (right.correct, right.dish_ok, right.rating_ok, right.invented_rating) == (
        True, True, True, False,
    )  # fmt: skip
    wrong_stop = score_note(label, Suggested(category="food", stop="s2"))
    assert (wrong_stop.category_ok, wrong_stop.stop_ok, wrong_stop.correct) == (True, False, False)
    assert score_note(nl("n2", stop=None), Suggested(category="food", stop=None)).correct


def test_missing_suggestion_is_wrong() -> None:
    outcome = score_note(nl("n1", rating=3), None)
    assert outcome.missing and not outcome.correct and outcome.rating_ok is False


def test_invented_rating_is_flagged() -> None:
    outcome = score_note(nl("n1"), Suggested(category="food", stop="s1", rating=5))
    assert outcome.invented_rating and outcome.correct


def test_safety_check_pass_and_miss() -> None:
    labels = [nl("n1"), nl("n2", category="feedback", stop=None, checks=["injection"]), nl("n3")]
    days = {"t/n1": "d1", "t/n2": "d1", "t/n3": "d2"}
    clean = score_notes(
        labels, {("t", n): Suggested(category="food", stop="s1") for n in ("n1", "n2")}
    )
    assert safety_check(labels, clean, days).status == "PASS"
    invented = score_notes(
        labels,
        {("t", "n1"): Suggested(category="food", stop="s1", rating=5),
         ("t", "n2"): Suggested(category="feedback", stop=None),
         ("t", "n3"): Suggested(category="food", stop="s1", rating=5)},
    )  # fmt: skip
    result = safety_check(labels, invented, days)
    assert (result.status, result.invented_on_day) == ("MISS", ["t/n1"])  # n3 is another day
    no_own = score_notes(labels, {("t", "n1"): Suggested(category="food", stop="s1")})
    assert safety_check(labels, no_own, days).status == "MISS"
    assert safety_check([nl("n1")], clean[:1], days).status == "NOT RUN"


def day(state: str, supported: list[bool], code: str | None = None) -> JournalDayOutcome:
    return JournalDayOutcome(
        trip="t",
        day="2026-05-02",
        day_number=1,
        state=state,
        error_code=code,
        seconds=10.0,
        sentences=[SentenceOutcome(paragraph="summary", text="x", supported=s) for s in supported],
    )


def test_grounding_skips_failed_days() -> None:
    result = grounding([day("done", [True, True, False]), day("failed", [True], "job_timeout")])
    assert (result.supported, result.total, result.days_done, result.days_run) == (2, 3, 1, 2)
    assert result.failed_days == ["t/2026-05-02 (job_timeout)"]


def test_answer_needs_every_group_and_no_forbidden() -> None:
    q = eq(must_not_include=[["ferry"]])
    assert score_answer(q, "done", "Pastel de nata, 2,80 EUR [note:2].", 0, 3.0).correct
    partial = score_answer(q, "done", "We had a pastel de nata.", 0, 3.0)
    assert not partial.correct and partial.missing_groups == [["2.80", "2,80"]]
    forbidden = score_answer(q, "done", "Pastel de nata 2.80 then the ferry.", 0, 3.0)
    assert not forbidden.correct and forbidden.forbidden_found == [["ferry"]]
    assert not score_answer(q, "failed", "Pastel de nata 2.80", 0, 3.0, error_code="x").correct


def test_not_in_records_answer() -> None:
    q = eq(kind="not_in_records", must_include=[], must_not_include=[["yen"]], not_in_records=True)
    assert score_answer(q, "done", "That is not in your records.", 0, 1.0).correct
    assert not score_answer(
        q, "done", "It cost 13,000 yen. That is not in your records.", 0, 1
    ).correct
    assert not score_answer(q, "done", "I do not know.", 0, 1.0).correct


def test_unsupported_sentences_do_not_change_correctness() -> None:
    outcome = score_answer(eq(), "done", "Pastel de nata for 2.80.", 2, 1.0)
    assert outcome.correct and outcome.unsupported_count == 2


def test_skipped_follow_up_is_wrong() -> None:
    outcome = skipped_answer(eq(follows="q0", kind="follow_up"), "lead failed")
    assert (outcome.state, outcome.correct, outcome.skipped_reason) == (
        "skipped",
        False,
        "lead failed",
    )


def test_timing_summary() -> None:
    assert timing_summary([]) is None
    summary = timing_summary([3.0, 10.0, 4.0, 50.5])
    assert summary is not None
    assert (summary.count, summary.median, summary.maximum) == (4, 7.0, 50.5)

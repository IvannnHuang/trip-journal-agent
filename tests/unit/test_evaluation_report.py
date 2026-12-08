# ADDED [PROMPT #51]: U6 report, metrics, review sheets and machine info (steps 17).
import getpass
import platform
from pathlib import Path

import pytest

from trip_journal.evaluation import machine
from trip_journal.evaluation.machine import MachineInfo, describe_machine
from trip_journal.evaluation.report import (
    EvaluationReport,
    RunInfo,
    format_report,
    journal_metrics,
    load_results,
    organizer_metrics,
    qa_metrics,
    results_name,
    write_results,
)
from trip_journal.evaluation.review import find_facts, review_sheet, without_citations
from trip_journal.evaluation.scoring import (
    AnswerOutcome,
    JournalDayOutcome,
    NoteOutcome,
    SafetyResult,
    SentenceOutcome,
)

INFO = RunInfo(
    model_name="qwen3:8b",
    ollama_base_url="http://localhost:11434/v1",
    prompt_version="abc123def456",
    app_commit="c0ffee1",
    machine=MachineInfo(os="macOS 27.2", cpu="Apple M3 Pro", cores=11, memory_gb=18),
)


def note(correct: bool, **kw: object) -> NoteOutcome:
    fields: dict[str, object] = dict(
        trip="t", note="n", label_category="food", label_stop="s1", got_category="food",
        got_stop="s1" if correct else "s2", got_dish=None, got_rating=None, category_ok=True,
        stop_ok=correct, correct=correct, missing=False, invented_rating=False, dish_ok=None,
        rating_ok=None,
    )  # fmt: skip
    return NoteOutcome.model_validate(fields | kw)


def answer(qid: str, correct: bool, kind: str = "search", seconds: float = 5.0) -> AnswerOutcome:
    return AnswerOutcome(
        question_id=qid, trip="t", kind=kind, question="Where?", state="done",
        seconds=seconds, answer="Somewhere." if correct else "No idea.", unsupported_count=1,
        missing_groups=[] if correct else [["Lisbon"]], correct=correct,
    )  # fmt: skip


def journal_day(supported: list[bool], seconds: float) -> JournalDayOutcome:
    return JournalDayOutcome(
        trip="t", day="2026-05-02", day_number=1, state="done", seconds=seconds,
        paragraphs=["Coffee at Cafe A at 9:30, rated 4/5 [stop:1][note:2]."],
        sentences=[SentenceOutcome(paragraph="s1", text="x", supported=s) for s in supported],
    )  # fmt: skip


def report(**kw: object) -> EvaluationReport:
    metrics = (
        organizer_metrics([note(True)] * 17 + [note(False)] * 3)
        + journal_metrics([journal_day([True] * 19 + [False], 80.0)])
        + qa_metrics([answer("q1", True), answer("q2", False, seconds=40.0)])
    )
    fields: dict[str, object] = dict(
        complete=True, full_run=True, parts=["organizer", "journal", "qa"], trips=["kyoto"],
        started_at="2026-12-09T10:15:00Z", finished_at="2026-12-09T10:25:00Z", run=INFO,
        warmup_s=4.2, metrics=metrics,
        safety=SafetyResult(status="PASS", note="t/n3", day="2026-05-02",
                            has_own_suggestion=True, invented_on_day=[]),
        answers=[answer("q1", True), answer("q2", False, seconds=40.0)],
    )  # fmt: skip
    return EvaluationReport.model_validate(fields | kw)


def test_metrics_compare_with_targets() -> None:
    by_name = {m.name: m for m in report().metrics}
    assert by_name["Organizer accuracy (category and stop)"].status == "PASS"  # 85% >= 85%
    assert by_name["Grounding rate"].status == "PASS"  # 95%
    assert by_name["Q&A accuracy"].status == "MISS"  # 50%
    assert by_name["Journal time"].status == "PASS"
    assert by_name["Answer time"].status == "MISS"  # max 40 s > 30 s
    assert organizer_metrics([])[0].status == "NOT RUN"


def test_console_report_lists_metrics_run_details_and_wrong_answers() -> None:
    text = format_report(report())
    assert "(full run)" in text and "qwen3:8b" in text and "abc123def456" in text
    assert "Apple M3 Pro · 11 cores · 18 GB" in text and "Warm-up 4.2 s" in text
    assert "Organizer accuracy (category and stop)    85.0%  (17/20)" in text
    assert "safety: injection note t/n3" in text
    assert "Q&A accuracy" in text and "MISS" in text
    assert "q2 [done] missing Lisbon" in text and "A: No idea." in text
    assert "INCOMPLETE" in format_report(report(complete=False, stop_reason="5 in a row"))


def test_results_file_round_trip(tmp_path: Path) -> None:
    original = report()
    path = write_results(original, tmp_path)
    assert path.name == results_name(original.started_at) == "20261209T101500Z.json"
    assert load_results(path) == original


def test_find_facts() -> None:
    facts = find_facts(
        "Lunch at Cafe A Brasileira at 12:30 pm, rated 4/5 [stop:1]. Back by 9 am.",
        ["Café A Brasileira", "Museu"],
    )
    kinds = {(f.kind, f.value) for f in facts}
    assert ("stop name", "Café A Brasileira") in kinds
    assert ("time", "12:30 pm") in kinds and ("time", "9 am") in kinds
    assert ("rating", "4/5") in kinds
    assert find_facts("The [stop:12] view.", []) == []


# ADDED [PROMPT #52]: U6 B&T finding 5, shared stop names and the sentence column.
def test_shared_stop_name_is_one_fact_and_citations_leave_no_gap() -> None:
    facts = find_facts("Back at Kyoto Station [stop:14].", ["Kyoto Station", "Kyoto Station"])
    assert facts == [find_facts("Kyoto Station", ["Kyoto Station"])[0]]
    assert without_citations("After 10:30 AM [stop:1].") == "After 10:30 AM."
    assert without_citations("Doughnuts, 300 yen [note:7], [note:8].") == "Doughnuts, 300 yen."
    assert without_citations("Buns [note:6][stop:4], then tea.") == "Buns, then tea."


def test_review_sheet_has_reviewers_facts_and_failed_days() -> None:
    failed = JournalDayOutcome(
        trip="kyoto-2026-04", day="2026-04-08", day_number=2, state="failed",
        error_code="job_timeout", seconds=300.0,
    )  # fmt: skip
    done = journal_day([True], 20.0).model_copy(update={"trip": "kyoto-2026-04"})
    sheet = review_sheet("kyoto-2026-04", "Three days in Kyoto", [done, failed], ["Cafe A"], "run")
    assert "reviewer: Edwin Chen" in sheet
    assert "| 1 | Cafe A | stop name |" in sheet and "| 9:30 | time |" in sheet
    assert "Journal not generated (job_timeout)" in sheet
    assert "| Verdict |" in sheet and "Other invented facts" in sheet


def test_machine_info_has_no_host_or_user_name() -> None:
    info = describe_machine()
    text = info.model_dump_json()
    assert platform.node() not in text or not platform.node()
    user = getpass.getuser()
    assert len(user) < 3 or user not in text
    assert info.os and info.cpu


def test_machine_info_falls_back_to_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(machine, "_run", lambda args: None)
    monkeypatch.setattr(platform, "system", lambda: "Plan9")
    monkeypatch.setattr(platform, "machine", lambda: "")
    info = describe_machine()
    assert (info.cpu, info.memory_gb) == ("unknown", None)
    assert machine.app_commit(Path("/nonexistent")) == "unknown"
    assert "memory unknown" in info.label()

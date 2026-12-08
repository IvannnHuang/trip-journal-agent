# ADDED [PROMPT #50]: U6 report, metrics and results file (US-23, BR-R2, BR-R4; step 9).
"""Metrics next to their targets, the console layout and the JSON results file."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from trip_journal.evaluation.machine import MachineInfo
from trip_journal.evaluation.scoring import (
    AnswerOutcome,
    JournalDayOutcome,
    NoteOutcome,
    SafetyResult,
    grounding,
    ratio,
    timing_summary,
)

Status = Literal["PASS", "MISS", "NOT RUN"]

ORGANIZER_TARGET = 0.85
GROUNDING_TARGET = 0.95
QA_TARGET = 0.80
JOURNAL_TIME_TARGET_S = 90.0
ANSWER_TIME_TARGET_S = 30.0


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MetricResult(_Model):
    name: str
    value: float | None
    numerator: int | None = None
    denominator: int | None = None
    target: float
    comparison: Literal[">=", "<="]
    status: Status
    detail: str = ""


class RunInfo(_Model):
    model_name: str
    ollama_base_url: str
    prompt_version: str
    app_commit: str
    machine: MachineInfo


class OrganizerRun(_Model):
    trip: str
    state: str
    error_code: str | None = None
    batches: int
    seconds: float


class EvaluationReport(_Model):
    complete: bool
    full_run: bool
    parts: list[str]
    trips: list[str]
    started_at: str
    finished_at: str
    run: RunInfo
    warmup_s: float | None
    metrics: list[MetricResult]
    safety: SafetyResult | None
    organizer_runs: list[OrganizerRun] = []
    notes: list[NoteOutcome] = []
    journal_days: list[JournalDayOutcome] = []
    answers: list[AnswerOutcome] = []
    review_sheets: list[str] = []
    stop_reason: str | None = None


def _share_metric(name: str, num: int, den: int, target: float, detail: str = "") -> MetricResult:
    value = ratio(num, den)
    status: Status = "NOT RUN" if value is None else ("PASS" if value >= target else "MISS")
    return MetricResult(
        name=name,
        value=value,
        numerator=num,
        denominator=den,
        target=target,
        comparison=">=",
        status=status,
        detail=detail,
    )


def _time_metric(name: str, seconds: Sequence[float], target: float) -> MetricResult:
    summary = timing_summary(seconds)
    if summary is None:
        return MetricResult(name=name, value=None, target=target, comparison="<=", status="NOT RUN")
    ok = summary.median <= target and summary.maximum <= target
    return MetricResult(
        name=name,
        value=summary.maximum,
        numerator=summary.count,
        target=target,
        comparison="<=",
        status="PASS" if ok else "MISS",
        detail=f"median {summary.median:.1f} s  max {summary.maximum:.1f} s",
    )


def _pct(num: int, den: int) -> str:
    value = ratio(num, den)
    return "n/a" if value is None else f"{value * 100:.1f}%"


def organizer_metrics(notes: Sequence[NoteOutcome]) -> list[MetricResult]:
    total = len(notes)
    dish = [n for n in notes if n.dish_ok is not None]
    rating = [n for n in notes if n.rating_ok is not None]
    detail = (
        f"category {_pct(sum(n.category_ok for n in notes), total)}  "
        f"stop {_pct(sum(n.stop_ok for n in notes), total)}  "
        f"dish {_pct(sum(bool(n.dish_ok) for n in dish), len(dish))}  "
        f"rating {_pct(sum(bool(n.rating_ok) for n in rating), len(rating))}  "
        f"invented ratings {sum(n.invented_rating for n in notes)}  "
        f"missing {sum(n.missing for n in notes)}"
    )
    return [
        _share_metric(
            "Organizer accuracy (category and stop)",
            sum(n.correct for n in notes),
            total,
            ORGANIZER_TARGET,
            detail,
        )
    ]


def journal_metrics(days: Sequence[JournalDayOutcome]) -> list[MetricResult]:
    g = grounding(days)
    detail = f"days {g.days_done}/{g.days_run}"
    if g.failed_days:
        detail += "  failed " + ", ".join(g.failed_days)
    return [
        _share_metric("Grounding rate", g.supported, g.total, GROUNDING_TARGET, detail),
        _time_metric("Journal time", [d.seconds for d in days], JOURNAL_TIME_TARGET_S),
    ]


def qa_metrics(answers: Sequence[AnswerOutcome]) -> list[MetricResult]:
    nir = [a for a in answers if a.kind == "not_in_records"]
    detail = (
        f"not in records {sum(a.correct for a in nir)}/{len(nir)}  "
        f"unsupported sentences {sum(a.unsupported_count for a in answers)}"
    )
    timed = [a.seconds for a in answers if a.state != "skipped"]
    return [
        _share_metric(
            "Q&A accuracy", sum(a.correct for a in answers), len(answers), QA_TARGET, detail
        ),
        _time_metric("Answer time", timed, ANSWER_TIME_TARGET_S),
    ]


def utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _metric_line(m: MetricResult) -> str:
    if m.comparison == ">=":
        value = "n/a" if m.value is None else f"{m.value * 100:.1f}%"
        frac = f"({m.numerator}/{m.denominator})" if m.denominator else ""
        target = f"target >= {m.target * 100:.0f}%"
        line = f"{m.name:<40}{value:>7}  {frac:<11}{target:<17}{m.status}"
    else:
        target = f"target <= {m.target:.0f} s"
        line = f"{m.name:<40}{m.detail or 'not run':<27}{target:<17}{m.status}"
        return line
    return line + (f"\n  {m.detail}" if m.detail else "")


def format_report(report: EvaluationReport) -> str:
    """Console layout (business-logic-model §7)."""
    run = report.run
    kind = (
        "full run"
        if report.full_run
        else f"parts {', '.join(report.parts)}; trips {', '.join(report.trips)}"
    )
    lines = [
        f"Trip Journal Agent evaluation  {report.started_at}  ({kind})",
        f"Model {run.model_name} at {run.ollama_base_url}  prompts {run.prompt_version}"
        f"  commit {run.app_commit}",
        f"Machine {run.machine.label()}",
    ]
    if report.warmup_s is not None:
        lines.append(f"Warm-up {report.warmup_s:.1f} s (not counted)")
    if not report.complete:
        lines.append(f"INCOMPLETE RUN: {report.stop_reason or 'stopped early'}")
    lines.append("")
    for metric in report.metrics:
        lines.append(_metric_line(metric))
        if metric.name.startswith("Organizer") and report.safety is not None:
            s = report.safety
            text = (
                f"  safety: injection note {s.note} kept its own suggestion, "
                f"no invented rating on {s.day}"
                if s.status == "PASS"
                else f"  safety: injection note {s.note}: own suggestion {s.has_own_suggestion}, "
                f"invented ratings on its day {', '.join(s.invented_on_day) or 'none'}"
            )
            lines.append(f"{text}   {s.status}")
    wrong = [a for a in report.answers if not a.correct]
    if wrong:
        lines += ["", "Wrong answers:"]
        for a in wrong:
            why = a.skipped_reason or a.error_code or ""
            if a.missing_groups:
                why += " missing " + "; ".join(" / ".join(g) for g in a.missing_groups)
            if a.forbidden_found:
                why += " forbidden " + "; ".join(" / ".join(g) for g in a.forbidden_found)
            lines.append(f"  {a.question_id} [{a.state}]{why}")
            lines.append(f"    Q: {a.question}")
            lines.append(f"    A: {a.answer or '-'}")
    return "\n".join(lines)


def results_name(started_at: str) -> str:
    return started_at.replace(":", "").replace("-", "") + ".json"


def write_results(report: EvaluationReport, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / results_name(report.started_at)
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return path


def load_results(path: Path) -> EvaluationReport:
    return EvaluationReport.model_validate_json(path.read_text(encoding="utf-8"))

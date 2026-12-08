# ADDED [PROMPT #50]: U6 evaluation command (US-23, BR-R3, BR-R6, U6-NFR-U.1..U.3; step 12).
"""Measure the success metrics on the sample trips.

Run from the project root:

    uv run python -m scripts.evaluate [--part organizer|journal|qa|all] [--trip kyoto|taipei|both]

Exit codes: 0 finished (also when a target is missed), 1 file, import or model problem or an
early stop, 2 bad arguments, 130 interrupted.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from trip_journal.config import ENV_LOG_LEVEL
from trip_journal.evaluation import RESULTS_DIR, REVIEW_DIR, SAMPLE_TRIPS
from trip_journal.evaluation.files import EvaluationFileError, load_trip
from trip_journal.evaluation.report import format_report, results_name, write_results
from trip_journal.evaluation.review import review_sheet, write_review_sheet
from trip_journal.evaluation.runner import PARTS, ModelUnavailable, RunConfig, run


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m scripts.evaluate",
        description="Measure grounding, organizer accuracy, Q&A accuracy and timings "
        "on the synthetic sample trips (U6).",
    )
    parser.add_argument("--part", choices=[*PARTS, "all"], default="all")
    parser.add_argument("--trip", choices=[*SAMPLE_TRIPS, "both"], default="both")
    parser.add_argument(
        "--verbose", action="store_true", help="app logs at INFO instead of WARNING"
    )
    return parser.parse_args(argv)


def config_from(args: argparse.Namespace) -> RunConfig:
    parts = PARTS if args.part == "all" else (args.part,)
    trips = tuple(SAMPLE_TRIPS) if args.trip == "both" else (args.trip,)
    return RunConfig(parts=parts, trips=trips)


def progress(line: str) -> None:
    print(line, file=sys.stderr, flush=True)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    os.environ[ENV_LOG_LEVEL] = "INFO" if args.verbose else "WARNING"
    config = config_from(args)
    try:
        report = run(config, progress)
    except EvaluationFileError as exc:
        print("Evaluation files have issues; nothing was run:", file=sys.stderr)
        for issue in exc.issues:
            print(f"  {issue}", file=sys.stderr)
        return 1
    except ModelUnavailable as exc:
        print(
            f"The model is not available ({exc}). Start Ollama and pull the model "
            "(ollama pull qwen3:8b), then run again.",
            file=sys.stderr,
        )
        return 1
    except KeyboardInterrupt:
        print("Interrupted; no results written.", file=sys.stderr)
        return 130
    if report.full_run and report.complete:
        stamp = results_name(report.started_at).removesuffix(".json")
        for key, path in SAMPLE_TRIPS.items():
            trip = load_trip(path)
            trip_id = trip.trip.trip_id
            days = [d for d in report.journal_days if d.trip == trip_id]
            names = [s.name for s in trip.stops if s.name]
            sheet = review_sheet(trip_id, trip.trip.title, days, names, report.started_at)
            target = write_review_sheet(REVIEW_DIR / f"{key}-{stamp}.md", sheet)
            report.review_sheets.append(str(target.relative_to(REVIEW_DIR.parents[1])))
    path = write_results(report, RESULTS_DIR)
    print(format_report(report))
    print(f"\nResults: {path.relative_to(RESULTS_DIR.parents[1])}")
    for sheet_path in report.review_sheets:
        print(f"Review sheet: {sheet_path}")
    summary = {m.name: m.status for m in report.metrics}
    print(json.dumps(summary, ensure_ascii=False), file=sys.stderr)
    return 0 if report.complete else 1


if __name__ == "__main__":
    sys.exit(main())

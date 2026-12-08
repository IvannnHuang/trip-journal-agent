# ADDED [PROMPT #50]: U6 evaluation package (C24). AI-assisted, Claude Opus 5.5.
"""Evaluation of the vision's success metrics on the synthetic sample trips (U6, FR-11).

`files` loads and checks the evaluation files, `scoring` holds the pure scoring rules,
`report` builds and prints the report, `review` writes the manual review sheets,
`machine` describes the laptop, and `runner` drives the app. `scripts/evaluate.py` is the
command-line entry point.
"""

from pathlib import Path
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[2]
SAMPLE_TRIPS: Final = {
    "kyoto": ROOT / "sample_data" / "trip_kyoto.json",
    "taipei": ROOT / "sample_data" / "trip_taipei.json",
}
TRIP_IDS: Final = {"kyoto": "kyoto-2026-04", "taipei": "taipei-2026-10"}
LABELS_PATH: Final = ROOT / "evaluation" / "note_labels.json"
QUESTIONS_PATH: Final = ROOT / "evaluation" / "questions.json"
RESULTS_DIR: Final = ROOT / "evaluation" / "results"
REVIEW_DIR: Final = ROOT / "evaluation" / "manual_review"

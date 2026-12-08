# ADDED [PROMPT #43]: reproducible U5 real-model acceptance run on disposable sample data.
"""Run from the project root with python -m scripts.check_u5_model."""

import json
import sys
from pathlib import Path
from time import perf_counter

from fastapi.testclient import TestClient

from trip_journal.api.deps import AppState
from trip_journal.domain.organizer import NoteSuggestion
from trip_journal.main import create_app

SAMPLE = Path(__file__).resolve().parents[1] / "sample_data" / "minimal_trip.json"
CASES = [
    ("day", "Where did we go on day 1?"),
    ("search", "What did we have at the café?"),
    ("follow-up", "How much did we pay for both?"),
    ("ratings", "Which dish did I rate most highly?"),
    ("missing", "What was the ferry ticket price?"),
    ("other-trip", "Which platform did we use on the Kyoto trip?"),
]


def seed(client: TestClient, state: AppState) -> int:
    response = client.post("/api/trips", files={"file": (SAMPLE.name, SAMPLE.read_bytes())})
    response.raise_for_status()
    trip: int = response.json()["trip_id"]
    dinner = next(note for note in state.repos.notes.list_for_trip(trip) if note.source_id == "n7")
    ratings = state.repos.suggestions
    ratings.save_batch(
        trip,
        [
            NoteSuggestion(
                note_id=dinner.id,
                category="food",
                suggested_stop_id=dinner.stop_id,
                dish="Bacalhau à Brás",
                rating=5,
                tip=None,
            )
        ],
        "acceptance-fixture",
        "manual",
    )
    ratings.set_status(ratings.list_for_trip(trip)[0].id, "accepted")
    other = state.repos.trips.add("qa-other-trip", "Kyoto trip")
    state.repos.notes.add(other, "train", "We used platform 17.", "2026-05-02T08:00:00Z", 540)
    return trip


def main() -> int:
    app = create_app(":memory:")
    with TestClient(app) as client:
        state: AppState = app.state.trip
        assert client.portal is not None
        status = client.portal.call(state.settings.model_status)
        if not status.ok:
            print(f"Model unavailable: {status.model_name} at {status.base_url}", file=sys.stderr)
            return 1
        print(f"Model: {status.model_name} at {status.base_url}", file=sys.stderr)
        trip = seed(client, state)
        history: list[dict[str, str]] = []
        failures = 0
        for case, question in CASES:
            if case == "follow-up" and not history:
                print(json.dumps({"case": case, "state": "skipped", "reason": "search failed"}))
                failures += 1
                continue
            started = perf_counter()
            response = client.post(
                f"/api/trips/{trip}/chat",
                json={"question": question, "history": history if case == "follow-up" else []},
            )
            response.raise_for_status()
            job = client.portal.call(state.jobs.wait, response.json()["job_id"])
            result = job.result or {}
            text = result.get("text", "")
            print(
                json.dumps(
                    {
                        "case": case,
                        "state": job.state,
                        "seconds": round(perf_counter() - started, 1),
                        "tool_steps": [[step.step, step.name] for step in job.trace if step.step],
                        "unsupported_count": result.get("unsupported_count"),
                        "answer": text,
                        "error": job.error.code if job.error else None,
                    },
                    ensure_ascii=True,
                ),
                flush=True,
            )
            if case == "search" and job.state == "done":
                history = [
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": text[:2000]},
                ]
            failures += int(job.state != "done")
    return int(failures > 0)


if __name__ == "__main__":
    sys.exit(main())

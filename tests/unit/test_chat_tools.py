# ADDED [PROMPT #42]: trip Q&A tools tests.
import json
import sqlite3

import httpx
import pytest

from tests.conftest import FakeOllama, Seed
from trip_journal.agent.chat_tools import cap_tool_result, chat_registry
from trip_journal.agent.llm import ToolCall
from trip_journal.agent.tools import ToolContext, default_registry, unwrap_tool_result
from trip_journal.data.repositories import Repositories
from trip_journal.domain.grounding import Citation
from trip_journal.places.lookup import PlaceLookup
from trip_journal.services.chat import ChatService


@pytest.mark.parametrize(
    "args", ['{"min_rating":0}', '{"limit":21}', '{"trip_id":1}', '{"min_rating":6}', '{"limit":0}']
)
async def test_bad_args(chat_trip: Seed, chat_service: ChatService, args: str) -> None:
    ctx = ToolContext(chat_trip.trip_id, chat_service.repos, chat_service.places)
    result = await chat_registry().execute(
        ToolCall(id=None, name="list_rated_notes", arguments_json=args), ctx
    )
    assert result.error and result.error.kind == "invalid_arguments"


async def test_reviewed_fields(chat_trip: Seed, chat_service: ChatService) -> None:
    ctx = ToolContext(chat_trip.trip_id, chat_service.repos, chat_service.places)
    result = await chat_registry().execute(
        ToolCall(id=None, name="list_rated_notes", arguments_json="{}"), ctx
    )
    edited, accepted = unwrap_tool_result(result.content)["records"]
    assert (edited["rating"], edited["category"], edited["dish"], edited["stop_id"]) == (
        5,
        "food",
        "cake",
        None,
    )
    assert (accepted["rating"], accepted["dish"], accepted["stop_id"]) == (
        3,
        "original",
        chat_trip.stops[0],
    )
    assert result.returned_ids == [Citation("note", i) for i in reversed(chat_trip.notes[:2])]
    assert "list_rated_notes" not in default_registry().names


# ADDED [PROMPT #43]: run the real chat lookup with the online provider available.
@pytest.mark.parametrize("enabled", [False, True])
async def test_lookup_place_is_trip_scoped_and_read_only(
    seed: Seed,
    repos: Repositories,
    conn: sqlite3.Connection,
    http: httpx.AsyncClient,
    ollama: FakeOllama,
    enabled: bool,
) -> None:
    ollama.nominatim = lambda _: httpx.Response(200, json={"name": "Online name"})
    ctx = ToolContext(seed.trip_id, repos, PlaceLookup(lambda: enabled, repos.place_cache, http))
    stamp = "2026-06-03T12:00:00Z"
    repos.stops.add(seed.other_trip_id, "other", "Other stop", stamp, stamp, 0, 1, 2)
    uncached = repos.stops.add(seed.trip_id, "uncached", None, stamp, stamp, 0, 3, 4)
    repos.place_cache.put("1.0000", "2.0000", "Other cached name")
    repos.place_cache.put("46.5000", "14.2000", "Cached name")
    before = conn.total_changes

    registry = chat_registry()
    cases = [
        (46.36251, 14.09379, "Lake Bled", "import", seed.stops[0]),
        (
            46.5,
            14.2,
            "Cached name" if enabled else None,
            "cache" if enabled else "none",
            seed.stops[1],
        ),
        (3, 4, None, "none", uncached),
        (1, 2, None, "none", None),
        (5, 6, None, "none", None),
    ]
    for lat, lon, name, source, stop_id in cases:
        call = ToolCall(
            id=None, name="lookup_place", arguments_json=json.dumps({"lat": lat, "lon": lon})
        )
        outcome = await registry.execute(call, ctx)
        assert outcome.error is None
        assert unwrap_tool_result(outcome.content)["record"] == {
            "name": name,
            "source": source,
            "stop_id": stop_id,
        }
        assert outcome.returned_ids == ([Citation("stop", stop_id)] if stop_id else [])

    assert not ollama.requests
    assert conn.total_changes == before


def test_drop_from_end() -> None:
    items = [{"value": "small"}, {"value": "x" * 3000}, {"value": "small"}]
    body, kept = cap_tool_result(items, 3000)
    assert json.loads(body) == {"records": items[:1], "truncated": True} and kept == items[:1]


async def test_only_sent_ids(chat_trip: Seed, chat_service: ChatService) -> None:
    ctx = ToolContext(chat_trip.trip_id, chat_service.repos, chat_service.places)
    for i in range(5):
        ctx.repos.notes.add(ctx.trip_id, str(i), "budget" + "x" * 1100, "2026-06-01T00:00:00Z", 0)
    result = await chat_registry().execute(
        ToolCall(id=None, name="search_notes", arguments_json='{"query":"budget"}'), ctx
    )
    payload = unwrap_tool_result(result.content)
    assert len(result.content.splitlines()[1]) <= 3000
    assert payload["truncated"] and 0 < len(payload["records"]) < 5
    assert all(r["truncated"] for r in payload["records"])
    assert result.returned_ids == [Citation("note", r["note_id"]) for r in payload["records"]]

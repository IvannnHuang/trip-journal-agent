# ADDED [PROMPT #42]: U5 invariants P-1 through P-5.
import json
from contextlib import closing

from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from tests.strategies import chat_answer_parts, chat_histories, chat_rating_rows, chat_tool_items
from trip_journal.agent.chat import ChatRequest, trim_history
from trip_journal.agent.chat_tools import cap_tool_result
from trip_journal.config import NOT_IN_RECORDS
from trip_journal.data.db import connect, init_schema
from trip_journal.data.repositories import Repositories
from trip_journal.domain.grounding import Citation, check_text


@given(chat_histories())
def test_trim(turns: list[dict[str, str]]) -> None:
    history = ChatRequest.model_validate({"question": "q", "history": turns}).history
    result = trim_history(history)
    assert len(result) == min(6, len(history))
    for i, (actual, original) in enumerate(zip(result, history[-6:], strict=True)):
        assert actual.role == original.role == ("assistant" if i % 2 else "user")
        expected = original.content
        if actual.role == "assistant" and len(expected) > 600:
            expected = expected[:599] + "…"
        assert actual.content == expected


@given(chat_answer_parts, st.sets(st.sampled_from([Citation("note", 1), Citation("stop", 2)])))
def test_grounding(parts: list[str], known: set[Citation]) -> None:
    checks = check_text("\n".join(parts), known, allow_not_in_records=True)
    for part, check in zip(parts, checks, strict=True):
        expected = part == NOT_IN_RECORDS or any(str(cid) in part for cid in known)
        assert check.supported == expected and check.exempt == (part == NOT_IN_RECORDS)


@given(st.one_of(chat_histories(), chat_histories(valid=False)))
def test_request_round_trip(turns: list[dict[str, str]]) -> None:
    retained = turns[-20:]
    valid = len(retained) % 2 == 0 and all(
        t["role"] == ("assistant" if i % 2 else "user") and 1 <= len(t["content"]) <= 2000
        for i, t in enumerate(retained)
    )
    try:
        request = ChatRequest.model_validate({"question": " q ", "history": turns})
    except ValidationError:
        assert not valid
    else:
        assert valid and ChatRequest.model_validate_json(request.model_dump_json()) == request


@given(chat_rating_rows, st.integers(1, 5), st.integers(1, 20))
def test_reviewed_rating_order(
    rows: list[tuple[str, int | None, int | None, bool, int]], minimum: int, limit: int
) -> None:
    with closing(connect(":memory:")) as conn:
        init_schema(conn)
        repos = Repositories.from_connection(conn)
        trip = repos.trips.add("a", "A")
        other = repos.trips.add("b", "B")
        expected = []
        for i, (status, suggested, edited, foreign, offset) in enumerate(rows):
            owner = other if foreign else trip
            note = repos.notes.add(owner, str(i), "text", "2026-06-01T12:00:00Z", offset * 60)
            conn.execute(
                """INSERT INTO note_suggestions (trip_id,note_id,status,s_category,s_rating,
               f_rating,prompt_version,model_name,created_at)
               VALUES(?,?,?,'food',?,?,'1','fake','now')""",
                (owner, note, status, suggested, edited),
            )
            rating = edited if status == "edited" else suggested
            if (
                owner == trip
                and status in ("accepted", "edited")
                and rating is not None
                and rating >= minimum
            ):
                expected.append((-rating, offset, note))
        result = repos.suggestions.list_rated(trip, minimum, limit)
        assert [r["note_id"] for r in result] == [note for _, _, note in sorted(expected)[:limit]]


@given(chat_tool_items)
def test_cap(items: list[dict[str, str]]) -> None:
    body, kept = cap_tool_result(items, 3000)
    assert len(body) <= 3000 and json.loads(body) == {
        "records": kept,
        "truncated": len(kept) < len(items),
    }
    assert kept == items[: len(kept)]

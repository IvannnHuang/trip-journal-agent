# ADDED [PROMPT #42]: trip Q&A service tests.
import asyncio
import logging
import sqlite3
from unittest.mock import patch

import httpx
import pytest

from tests.agent.test_loop import call
from tests.conftest import Seed
from trip_journal.agent.chat import ChatRequest, ChatTurn
from trip_journal.agent.llm import FakeLLMClient, LLMReply, ModelStatus
from trip_journal.main import create_app
from trip_journal.services.chat import ChatService
from trip_journal.services.jobs import JobProgress, JobRef


@pytest.mark.parametrize("ending", ["step_limit", "empty", "length", "model_timeout"])
async def test_failed_job_keeps_trace(
    chat_trip: Seed, chat_service: ChatService, ending: str
) -> None:
    tool = call("search_notes", '{"query":"cake"}')
    script: list[LLMReply | BaseException] = [tool]
    if ending == "step_limit":
        script += [tool] * 3
    elif ending == "empty":
        script.append(LLMReply(content=" <think>empty</think> "))
    elif ending == "length":
        script.append(LLMReply(content="partial", finish_reason="length"))
    else:
        script.append(TimeoutError())
    fake = FakeLLMClient(script)
    chat_service.llm_factory = lambda _: fake
    job = await chat_service.start_question(chat_trip.trip_id, ChatRequest(question="where?"))
    status = await chat_service.jobs.wait(job.job_id)
    assert status.state == "failed" and status.result is None and status.error
    assert status.error.trace == status.trace
    assert [r.name for r in status.trace[:2]] == ["trip_days", "search_notes"]
    if ending == "model_timeout":
        assert status.error.code == ending
    else:
        assert "The agent could not finish" in status.error.message
    assert len(fake.calls) == (4 if ending == "step_limit" else 2)


async def test_job_budget_and_private_log(
    chat_service: ChatService,
    chat_trip: Seed,
    conn: sqlite3.Connection,
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret = "private answer"
    # CHANGED [PROMPT #43]: an invented tool name must stay out of every log line.
    private_tool = "private_model_generated_name"
    llm = FakeLLMClient(
        [
            call("search_notes", '{"query":"cream cake"}'),
            call(private_tool, "{}"),
            LLMReply(content=secret),
        ]
    )
    chat_service.llm_factory = lambda _: llm
    req = ChatRequest(
        question="private question",
        history=[
            ChatTurn(role="user", content="private history"),
            ChatTurn(role="assistant", content="private reply"),
        ],
    )
    before = conn.total_changes
    with (
        caplog.at_level(logging.INFO),
        patch.object(chat_service.jobs, "start", wraps=chat_service.jobs.start) as start,
    ):
        job = await chat_service.start_question(chat_trip.trip_id, req)
        status = await chat_service.jobs.wait(job.job_id)
    assert start.call_args.kwargs == {"timeout_s": 600.0}
    assert status.kind == "chat" and status.result and status.result["text"] == secret
    assert conn.total_changes == before
    assert private_tool not in caplog.text
    known, unknown = [r.message for r in caplog.records if r.message.startswith("tool.call ")]
    assert "tool=search_notes" in known
    assert "tool=unknown" in unknown and "error=unknown_tool" in unknown
    (line,) = [r.message for r in caplog.records if r.message.startswith("chat.end")]
    assert all(s not in line for s in ["private", "cream cake", "Lunch"])
    for token in [
        f"trip_id={chat_trip.trip_id}",
        "history_messages=2",
        "question_chars=16",
        "steps=3",
        "tools=search_notes,unknown",
        "sentences=1",
        "unsupported_count=1",
        "duration_ms=",
        "outcome=ok",
    ]:
        assert token in line


async def test_precheck_order(http: httpx.AsyncClient) -> None:
    # Observe the public codes while a different job kind holds the shared slot.
    # CHANGED [PROMPT #44]: second reply for the F-1 re-ask.
    good = FakeLLMClient([LLMReply(content="done"), LLMReply(content="done")])
    down = FakeLLMClient(
        [],
        status_value=ModelStatus(
            model_name="fake", base_url="local", reachable=False, model_installed=False
        ),
    )
    selected = down
    app = create_app(":memory:", http=http, env={}, llm_factory=lambda _: selected)
    state = app.state.trip
    trip = state.repos.trips.add("trip", "Trip")
    release = asyncio.Event()

    async def hold(_: JobProgress) -> JobRef:
        await release.wait()
        return JobRef(job_id="test", kind="journal")

    job = state.jobs.start("journal", hold)
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as web:
            # Validation precedes the trip, model and job-slot checks.
            for payload, code in [
                ({"question": " "}, "bad_question"),
                ({"question": "q", "history": "invalid"}, "bad_history"),
            ]:
                reply = await web.post("/api/trips/-1/chat", json=payload)
                assert (reply.status_code, reply.json()["code"]) == (422, code)
            for tid, model, expected, code in [
                (-1, down, 404, "trip_not_found"),
                (trip, down, 503, "model_unavailable"),
                (trip, good, 429, "busy"),
            ]:
                selected = model
                reply = await web.post(f"/api/trips/{tid}/chat", json={"question": "Where?"})
                assert (reply.status_code, reply.json()["code"]) == (expected, code)
            release.set()
            await state.jobs.wait(job.job_id)
            reply = await web.post(f"/api/trips/{trip}/chat", json={"question": "Where?"})
            assert reply.status_code == 202
            job_id = reply.json()["job_id"]
            await state.jobs.wait(job_id)
            assert (await web.get(f"/api/jobs/{job_id}")).json()["result"]["text"] == "done"
    finally:
        release.set()
        await state.jobs.wait(job.job_id)
        state.conn.close()

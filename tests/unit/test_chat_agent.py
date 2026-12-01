# ADDED [PROMPT #42]: trip Q&A agent tests.
import logging

import pytest

from tests.agent.test_loop import call
from tests.conftest import Seed
from trip_journal.agent.chat import ChatRequest, ChatTurn
from trip_journal.agent.llm import FakeLLMClient, LLMReply
from trip_journal.config import NOT_IN_RECORDS
from trip_journal.services.chat import ChatService


@pytest.mark.parametrize(
    "tool,args,kind,index,label",
    [
        ("list_day_stops", '{"day":"2026-06-01"}', "stop", 0, "stops of 2026-06-01"),
        ("search_notes", '{"query":"cake"}', "note", 1, "notes about 'cake'"),
        ("list_rated_notes", "{}", "note", 1, "your ratings"),
    ],
)
async def test_grounded_tool_answer(
    chat_trip: Seed,
    chat_service: ChatService,
    tool: str,
    args: str,
    kind: str,
    index: int,
    label: str,
) -> None:
    cid = (chat_trip.stops if kind == "stop" else chat_trip.notes)[index]
    answer = f"Found it [{kind}:{cid}]. {NOT_IN_RECORDS}"
    llm = FakeLLMClient([call(tool, args), LLMReply(content="<think>hidden</think>" + answer)])
    chat_service.llm_factory = lambda _: llm
    progress: list[str] = []
    view = await chat_service.answer_now(
        chat_trip.trip_id, ChatRequest(question="Where?"), progress.append
    )
    assert view.text == answer and view.question == "Where?" and view.history_ok
    assert view.unsupported_count == 0 and len(view.sentences) == 2
    assert f"/citations/{kind}/{cid}" in view.sentences[0].text_html
    assert len(view.trace) == 2 and view.trace[0].name == "trip_days"
    assert (view.trace[0].step, view.trace[0].group, view.trace[0].returned_ids) == (
        0,
        "prefetch",
        [],
    )
    assert llm.calls[0][0] == llm.calls[1][0]
    assert "Day 3 = 2026-06-03 (0 stops, 1 notes)" in llm.calls[0][0]["content"]
    assert (
        llm.timeouts == [240, 240]
        and llm.max_tokens == [512, 512]
        and llm.reasoning_efforts == ["none"] * 2
    )
    assert progress == [
        "Loading the trip's days…",
        "Thinking (step 1 of 4)…",
        "Looking up: " + label,
        "Thinking (step 2 of 4)…",
        "Checking sources…",
    ]


async def test_follow_up_scopes_history(chat_trip: Seed, chat_service: ChatService) -> None:
    other = chat_service.repos.notes.list_for_trip(chat_trip.other_trip_id)[0].id
    here = chat_trip.notes[0]
    prior = f"Here [note:{here}]. Elsewhere [note:{other}]."
    history = [ChatTurn(role="user", content="Earlier?"), ChatTurn(role="assistant", content=prior)]
    llm = FakeLLMClient([LLMReply(content=prior), LLMReply(content=NOT_IN_RECORDS)])
    chat_service.llm_factory = lambda _: llm
    req = ChatRequest(question="After lunch?", history=history)
    view = await chat_service.answer_now(chat_trip.trip_id, req, lambda _: None)
    assert llm.calls[0][1:-1] == [t.model_dump() for t in history]
    assert [s.supported for s in view.sentences] == [True, False] and view.unsupported_count == 1
    view = await chat_service.answer_now(
        chat_trip.trip_id, ChatRequest(question="And the coast trip?"), lambda _: None
    )
    assert view.text == NOT_IN_RECORDS and view.history_ok and view.unsupported_count == 0


async def test_prompt_warning_once(
    chat_trip: Seed, chat_service: ChatService, caplog: pytest.LogCaptureFixture
) -> None:
    # Grow the prompt above the budget after the first model call.
    req = ChatRequest(
        question="where?",
        history=[
            turn
            for _ in range(3)
            for turn in (
                ChatTurn(role="user", content="q" * 2000),
                ChatTurn(role="assistant", content="a" * 600),
            )
        ],
    )
    llm = FakeLLMClient(
        [call("list_day_stops", '{"day":"2026-06-01"}')] * 2 + [LLMReply(content=NOT_IN_RECORDS)]
    )
    chat_service.llm_factory = lambda _: llm
    with caplog.at_level(logging.WARNING):
        await chat_service.answer_now(chat_trip.trip_id, req, lambda _: None)
    sizes = [sum(len(m["content"]) for m in messages) for messages in llm.calls]
    assert [r.message for r in caplog.records if r.message.startswith("chat.prompt_large")] == [
        f"chat.prompt_large chars={next(n for n in sizes if n > 12000)}"
    ]

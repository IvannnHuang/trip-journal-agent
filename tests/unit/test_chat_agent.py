# ADDED [PROMPT #42]: trip Q&A agent tests.
import logging

import pytest

from tests.agent.test_loop import call
from tests.conftest import Seed
from trip_journal.agent.chat import RETRY_NOTE, ChatRequest, ChatTurn, needs_lookup
from trip_journal.agent.llm import FakeLLMClient, LLMReply
from trip_journal.agent.loop import ToolCallRecord
from trip_journal.config import NOT_IN_RECORDS
from trip_journal.domain.grounding import Citation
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
    # CHANGED [PROMPT #44]: the other-trip id triggers the F-1 re-ask; the model repeats itself.
    # CHANGED [PROMPT #46]: the second question's no-tool exemption is re-asked once too.
    llm = FakeLLMClient([LLMReply(content=prior)] * 2 + [LLMReply(content=NOT_IN_RECORDS)] * 2)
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


# ADDED [PROMPT #44]: F-1, re-ask once when a new question is answered without a lookup.
PREFETCH = ToolCallRecord(step=0, group="prefetch", name="trip_days", arguments={})


@pytest.mark.parametrize(
    "text,trace,history,expected",
    [
        ("We went to the castle [stop:1].", [PREFETCH], set(), True),
        ("We went to the castle.", [PREFETCH], set(), True),
        (NOT_IN_RECORDS, [PREFETCH], set(), True),  # CHANGED [PROMPT #46]: finding 3
        ("As before [stop:1].", [PREFETCH], {"stop:1"}, False),
        ("As before [stop:1][stop:2].", [PREFETCH], {"stop:1"}, True),
        (
            "Looked up [stop:1].",
            [PREFETCH, ToolCallRecord(step=1, name="list_day_stops", arguments={})],
            set(),
            False,
        ),
    ],
)
def test_needs_lookup(
    text: str, trace: list[ToolCallRecord], history: set[str], expected: bool
) -> None:
    known = {Citation(kind, int(n)) for kind, n in (c.split(":") for c in history)}
    assert needs_lookup(text, trace, known) is expected


async def test_no_tool_answer_is_re_asked_once(
    chat_trip: Seed, chat_service: ChatService, caplog: pytest.LogCaptureFixture
) -> None:
    cid = chat_trip.stops[0]
    llm = FakeLLMClient(
        [
            LLMReply(content="We went to the castle [stop:999999]."),
            call("list_day_stops", '{"day":"2026-06-01"}'),
            LLMReply(content=f"We started here [stop:{cid}]."),
        ]
    )
    chat_service.llm_factory = lambda _: llm
    progress: list[str] = []
    with caplog.at_level(logging.INFO):
        view = await chat_service.answer_now(
            chat_trip.trip_id, ChatRequest(question="Where on day 1?"), progress.append
        )
    assert view.unsupported_count == 0 and view.text == f"We started here [stop:{cid}]."
    assert len(llm.calls) == 3 and llm.calls[1][-1] == {"role": "user", "content": RETRY_NOTE}
    assert [r.name for r in view.trace] == ["trip_days", "list_day_stops"]
    assert progress[1:4] == [
        "Thinking (step 1 of 4)…",
        "Thinking (step 2 of 4)…",
        "Looking up: stops of 2026-06-01",
    ]
    assert sum("chat.retry reason=no_tool" in r.getMessage() for r in caplog.records) == 1


async def test_no_re_ask_after_tool_answer(chat_trip: Seed, chat_service: ChatService) -> None:
    replies = [call("list_day_stops", '{"day":"2026-06-01"}'), LLMReply(content="Made up.")]
    llm = FakeLLMClient(replies)
    chat_service.llm_factory = lambda _: llm
    await chat_service.answer_now(chat_trip.trip_id, ChatRequest(question="Q?"), lambda _: None)
    assert len(llm.calls) == len(replies)


# ADDED [PROMPT #46]: finding 3, a no-tool exemption is re-asked once; a second one is kept.
@pytest.mark.parametrize("second", ["exemption", "tool"])
async def test_exemption_without_tool_is_re_asked(
    chat_trip: Seed, chat_service: ChatService, second: str
) -> None:
    cid = chat_trip.stops[0]
    follow = (
        [LLMReply(content=NOT_IN_RECORDS)]
        if second == "exemption"
        else [
            call("list_day_stops", '{"day":"2026-06-01"}'),
            LLMReply(content=f"Here [stop:{cid}]."),
        ]
    )
    llm = FakeLLMClient([LLMReply(content=NOT_IN_RECORDS), *follow])
    chat_service.llm_factory = lambda _: llm
    view = await chat_service.answer_now(
        chat_trip.trip_id, ChatRequest(question="Q?"), lambda _: None
    )
    assert len(llm.calls) == 1 + len(follow)
    assert llm.calls[1][-1] == {"role": "user", "content": RETRY_NOTE}
    assert view.unsupported_count == 0
    expected = NOT_IN_RECORDS if second == "exemption" else f"Here [stop:{cid}]."
    assert view.text == expected


async def test_re_ask_needs_steps_left(chat_trip: Seed, chat_service: ChatService) -> None:
    # Re-ask still answers within the four-step budget; a second no-tool reply is kept.
    llm = FakeLLMClient([LLMReply(content="Castle."), LLMReply(content="Castle again.")])
    chat_service.llm_factory = lambda _: llm
    view = await chat_service.answer_now(
        chat_trip.trip_id, ChatRequest(question="Q?"), lambda _: None
    )
    assert len(llm.calls) == 2 and view.text == "Castle again." and view.unsupported_count == 1

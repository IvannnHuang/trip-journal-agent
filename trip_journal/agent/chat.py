# ADDED [PROMPT #42]: validated chat turns, day index and a trip-scoped agent run.
import logging
from collections.abc import Callable, Sequence
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from trip_journal import config
from trip_journal.agent.chat_tools import chat_registry
from trip_journal.agent.llm import LLMClient, ToolCall
from trip_journal.agent.loop import AgentLoop, ToolCallRecord, trace_arguments
from trip_journal.agent.prompts import PromptLibrary
from trip_journal.agent.tools import ToolContext
from trip_journal.config import NOT_IN_RECORDS
from trip_journal.domain.grounding import Citation, extract_citations
from trip_journal.domain.views import DaySummary
from trip_journal.services.errors import AgentOutputCutError, ChatIncompleteError, ModelCallError

log = logging.getLogger(__name__)


class ChatTurn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=config.CHAT_MAX_MESSAGE_CHARS)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question: str = Field(min_length=1, max_length=config.CHAT_MAX_QUESTION_CHARS)
    history: list[ChatTurn] = Field(default_factory=list)

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("history", mode="before")
    @classmethod
    def drop_oldest(cls, value: object) -> object:
        return value[-config.CHAT_MAX_INCOMING_MESSAGES :] if isinstance(value, list) else value

    @field_validator("history")
    @classmethod
    def check_pairs(cls, turns: list[ChatTurn]) -> list[ChatTurn]:
        if len(turns) % 2 or any(
            t.role != ("assistant" if i % 2 else "user") for i, t in enumerate(turns)
        ):
            raise ValueError("history must contain user/assistant pairs")
        return turns


class DayEntry(BaseModel):
    number: int
    date: str
    stop_count: int
    note_count: int


class TripDayIndex(BaseModel):
    trip_name: str
    days: list[DayEntry]


def build_day_index(trip_name: str, days: Sequence[DaySummary]) -> TripDayIndex:
    return TripDayIndex(
        trip_name=trip_name,
        days=[
            DayEntry(
                number=d.day_number,
                date=d.local_date,
                stop_count=d.stop_count,
                note_count=d.note_count,
            )
            for d in days
        ],
    )


def render_day_index(index: TripDayIndex) -> str:
    return "\n".join(
        [
            f"Trip: {index.trip_name}",
            *(
                f"Day {d.number} = {d.date} ({d.stop_count} stops, {d.note_count} notes)"
                for d in index.days
            ),
        ]
    )


def trim_history(
    history: Sequence[ChatTurn],
    keep: int = config.CHAT_HISTORY_MESSAGES,
    answer_chars: int = config.CHAT_HISTORY_ANSWER_CHARS,
) -> list[ChatTurn]:
    turns = history[max(0, len(history) - keep) :]
    return [
        t.model_copy(update={"content": t.content[: answer_chars - 1] + "…"})
        if t.role == "assistant" and len(t.content) > answer_chars
        else t
        for t in turns
    ]


def history_citations(history: Sequence[ChatTurn]) -> set[Citation]:
    return {cid for t in history if t.role == "assistant" for cid in extract_citations(t.content)}


# ADDED [PROMPT #44]: F-1, re-ask once when the model answers a new question without a lookup.
RETRY_NOTE = (
    "You answered without calling a tool, so the answer cannot be checked. "
    "Call the right tool for this question now, then answer again with citations "
    f"from its results, or reply exactly: {NOT_IN_RECORDS}"
)


def needs_lookup(text: str, trace: Sequence[ToolCallRecord], history_ids: set[Citation]) -> bool:
    """True when no tool ran and the answer is not fully backed by earlier answers.

    CHANGED [PROMPT #46]: the exemption sentence alone is re-asked too when no tool ran,
    so the model has to look before it says a fact is not in the records.
    """
    if any(row.group != "prefetch" for row in trace):
        return False
    cited = set(extract_citations(text))
    return not cited or not cited <= history_ids


class ChatAnswer(BaseModel):
    text: str
    trace: list[ToolCallRecord]
    stopped_reason: Literal["final_answer", "step_limit"]
    known_ids: set[Citation]


class ChatAgent:
    def __init__(self, llm: LLMClient, prompts: PromptLibrary) -> None:
        self.llm = llm
        self.prompts = prompts
        self.steps = 0

    async def answer(
        self,
        context: ToolContext,
        day_index: TripDayIndex,
        history: Sequence[ChatTurn],
        question: str,
        on_step: Callable[[str], None],
        on_tool_call: Callable[[ToolCallRecord], None] | None = None,
    ) -> ChatAnswer:
        trace = []
        self.steps = 0
        warned = False

        def record(row: ToolCallRecord) -> None:
            trace.append(row)
            if on_tool_call:
                on_tool_call(row)

        def before_call(messages: list[dict[str, Any]]) -> None:
            nonlocal warned
            self.steps += 1
            on_step(f"Thinking (step {self.steps} of {config.CHAT_MAX_STEPS})…")
            size = sum(len(m.get("content") or "") for m in messages)
            if size > config.CHAT_PROMPT_WARN_CHARS and not warned:
                log.warning("chat.prompt_large chars=%d", size)
                warned = True

        def lookup(call: ToolCall) -> None:
            args = trace_arguments(call.arguments_json)
            label = call.name
            if label == "list_day_stops":
                label = f"stops of {args.get('day', '')}"
            elif label == "search_notes":
                label = f"notes about '{args.get('query', '')}'"
            elif label == "list_rated_notes":
                label = "your ratings"
            on_step(f"Looking up: {label}")

        record(ToolCallRecord(step=0, group="prefetch", name="trip_days", arguments={}))
        turns = trim_history(history)
        prompt = self.prompts.get("chat") + "\n\n" + render_day_index(day_index)
        messages = [t.model_dump() for t in turns] + [{"role": "user", "content": question}]
        loop = AgentLoop(
            self.llm,
            chat_registry(lookup),
            max_steps=config.CHAT_MAX_STEPS,
            reasoning_effort=config.CHAT_REASONING_EFFORT,
            call_timeout_s=config.CHAT_CALL_TIMEOUT_S,
            request_timeout_s=config.CHAT_CALL_TIMEOUT_S,
            max_tokens=config.CHAT_MAX_TOKENS,
        )
        history_ids = history_citations(turns) & context.repos.trips.known_citation_ids(
            context.trip_id
        )
        try:
            result = await loop.run(
                prompt, messages, context, on_tool_call=record, before_call=before_call
            )
            # CHANGED [PROMPT #44]: F-1, one re-ask with the remaining steps.
            remaining = config.CHAT_MAX_STEPS - self.steps
            if (
                result.final_text
                and remaining > 0
                and needs_lookup(result.final_text, trace, history_ids)
            ):
                log.info("chat.retry reason=no_tool")
                messages += [
                    {"role": "assistant", "content": result.final_text},
                    {"role": "user", "content": RETRY_NOTE},
                ]
                loop.max_steps = remaining
                result = await loop.run(
                    prompt, messages, context, on_tool_call=record, before_call=before_call
                )
        except (ModelCallError, AgentOutputCutError) as exc:
            exc.trace = list(trace)
            raise
        # AgentLoop already applies strip_think to the final reply.
        if result.stopped_reason == "step_limit" or not result.final_text:
            raise ChatIncompleteError(list(trace))
        known = {cid for row in trace for cid in row.returned_ids} | history_ids
        return ChatAnswer(
            text=result.final_text,
            trace=trace,
            stopped_reason=result.stopped_reason,
            known_ids=known,
        )

# ADDED [PROMPT #42]: read-only chat jobs, sentence grounding and count-only run logs.
import asyncio
import logging
from collections.abc import Callable
from time import perf_counter

from trip_journal.agent.chat import ChatAgent, ChatRequest, build_day_index
from trip_journal.agent.chat_tools import chat_registry
from trip_journal.agent.llm import LLMClient
from trip_journal.agent.loop import ToolCallRecord
from trip_journal.agent.prompts import PromptLibrary
from trip_journal.agent.tools import ToolContext
from trip_journal.config import CHAT_JOB_TIMEOUT_S
from trip_journal.data.repositories import Repositories, TripRow
from trip_journal.domain.grounding import check_text
from trip_journal.domain.views import AnswerView, SentenceView
from trip_journal.logs import kv
from trip_journal.places.lookup import PlaceLookup
from trip_journal.services.errors import ModelUnavailableError, NotFoundError
from trip_journal.services.jobs import JobProgress, JobRef, JobRunner
from trip_journal.services.journal import sentence_html
from trip_journal.services.settings import Settings, SettingsService
from trip_journal.services.trips import TripService

log = logging.getLogger(__name__)
TOOL_NAMES = frozenset(chat_registry().names)


class ChatService:
    def __init__(
        self,
        repos: Repositories,
        jobs: JobRunner,
        settings: SettingsService,
        trips: TripService,
        llm_factory: Callable[[Settings], LLMClient],
        prompts: PromptLibrary,
        places: PlaceLookup,
    ) -> None:
        self.repos = repos
        self.jobs = jobs
        self.settings = settings
        self.trips = trips
        self.llm_factory = llm_factory
        self.prompts = prompts
        self.places = places

    def _trip(self, trip_id: int) -> TripRow:
        trip = self.repos.trips.get(trip_id)
        if trip is None:
            raise NotFoundError(code="trip_not_found")
        return trip

    async def start_question(self, trip_id: int, request: ChatRequest) -> JobRef:
        self._trip(trip_id)
        llm = self.llm_factory(self.settings.get())
        status = await llm.status()
        if not status.ok:
            raise ModelUnavailableError(status)
        self._trip(trip_id)

        async def work(progress: JobProgress) -> AnswerView:
            return await self._answer(trip_id, request, llm, progress.step, progress.tool_call)

        return self.jobs.start("chat", work, timeout_s=CHAT_JOB_TIMEOUT_S)

    async def answer_now(
        self, trip_id: int, request: ChatRequest, on_step: Callable[[str], None]
    ) -> AnswerView:
        return await self._answer(
            trip_id, request, self.llm_factory(self.settings.get()), on_step, None
        )

    async def _answer(
        self,
        trip_id: int,
        request: ChatRequest,
        llm: LLMClient,
        on_step: Callable[[str], None],
        on_tool: Callable[[ToolCallRecord], None] | None,
    ) -> AnswerView:
        started = perf_counter()
        outcome = "failed"
        sentences: list[SentenceView] = []
        unsupported = 0
        names: list[str] = []
        agent = ChatAgent(llm, self.prompts)

        def record(row: ToolCallRecord) -> None:
            if row.step:
                names.append(row.name if row.name in TOOL_NAMES else "unknown")
            if on_tool:
                on_tool(row)

        try:
            on_step("Loading the trip's days…")
            trip = self._trip(trip_id)
            index = build_day_index(trip.title, self.trips.list_days(trip_id))
            answer = await agent.answer(
                ToolContext(trip_id, self.repos, self.places),
                index,
                request.history,
                request.question,
                on_step,
                record,
            )
            on_step("Checking sources…")
            sentences = [
                SentenceView(
                    text_html=sentence_html(trip_id, "chat", c.sentence), supported=c.supported
                )
                for c in check_text(answer.text, answer.known_ids, allow_not_in_records=True)
            ]
            unsupported = sum(not s.supported for s in sentences)
            view = AnswerView(
                question=request.question,
                text=answer.text,
                sentences=sentences,
                unsupported_count=unsupported,
                trace=answer.trace,
                history_ok=True,
            )
            outcome = "ok"
            return view
        except asyncio.CancelledError:
            outcome = "cancelled"
            raise
        finally:
            log.info(
                kv(
                    "chat.end",
                    trip_id=trip_id,
                    history_messages=len(request.history),
                    question_chars=len(request.question),
                    steps=agent.steps,
                    tools=",".join(names),
                    sentences=len(sentences),
                    unsupported_count=unsupported,
                    duration_ms=round((perf_counter() - started) * 1000),
                    outcome=outcome,
                )
            )

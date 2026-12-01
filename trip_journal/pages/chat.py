# ADDED [PROMPT #42]: page-only conversation and form-to-job adapter.
import json
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from trip_journal.agent.chat import ChatRequest
from trip_journal.api.deps import AppState, get_state
from trip_journal.config import CHAT_MAX_INCOMING_MESSAGES, CHAT_MAX_MESSAGE_CHARS
from trip_journal.pages.render import render_fragment, render_page
from trip_journal.pages.trips import not_found_page
from trip_journal.services.errors import (
    AppError,
    BadHistoryError,
    BadQuestionError,
    ModelBusyError,
    ModelUnavailableError,
    NotFoundError,
    to_user_facing,
)

router = APIRouter(prefix="/trips/{trip_id}/ask", include_in_schema=False)
StateDep = Annotated[AppState, Depends(get_state)]


@router.get("")
async def page(request: Request, state: StateDep, trip_id: int) -> HTMLResponse:
    try:
        state.trips.set_active_trip(trip_id)
        trip = state.trips.get_summary(trip_id)
    except NotFoundError as exc:
        return await not_found_page(request, state, exc)
    status = await state.llm_factory(state.settings.get()).status()
    # CHANGED [PROMPT #43]: keep browser history within the request limits.
    return await render_page(
        request,
        state,
        "chat/page.html",
        {
            "trip": trip,
            "history_messages": CHAT_MAX_INCOMING_MESSAGES,
            "history_message_chars": CHAT_MAX_MESSAGE_CHARS,
        },
        status=status,
    )


def form_request(question: str, history: str) -> ChatRequest:
    try:
        turns = json.loads(history)
    except (ValueError, RecursionError):
        turns = None  # ChatRequest reports the first invalid field, as on the JSON route.
    try:
        return ChatRequest.model_validate({"question": question, "history": turns})
    except ValidationError as exc:
        if exc.errors()[0]["loc"][:1] == ("history",):
            raise BadHistoryError() from exc
        raise BadQuestionError() from exc


@router.post("")
async def ask(
    request: Request,
    state: StateDep,
    trip_id: int,
    question: Annotated[str, Form()] = "",
    history: Annotated[str, Form()] = "[]",
) -> HTMLResponse:
    try:
        chat = form_request(question, history)
        ref = await state.chat.start_question(trip_id, chat)
    except AppError as exc:
        error = to_user_facing(exc)
        if isinstance(exc, ModelBusyError):
            error.code = "busy"
            error.message = "Another AI task is running. Try again when it finishes."
            error.action = ""
        elif isinstance(exc, ModelUnavailableError):
            error.code = "model_unavailable"
        response = render_fragment(
            request, "chat/error.html", {"error": error, "question": question}
        )
        response.status_code = exc.http_status
        return response
    # CHANGED [PROMPT #43]: render an answer even if the job finished before the first poll.
    job = state.jobs.status(ref.job_id)
    return render_fragment(
        request, "_partials/job_progress.html", {"job": job, "view": state.job_views.get(job.kind)}
    )

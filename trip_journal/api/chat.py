# ADDED [PROMPT #42]: trip Q&A JSON endpoint and field-specific errors.
from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.routing import APIRoute

from trip_journal.agent.chat import ChatRequest
from trip_journal.api.deps import AppState, get_state
from trip_journal.services.errors import (
    AppError,
    BadHistoryError,
    BadQuestionError,
    ModelBusyError,
    ModelUnavailableError,
    to_user_facing,
)
from trip_journal.services.jobs import JobRef


class ChatRoute(APIRoute):
    """Keep chat's validation and pre-check codes local to its JSON route."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handle = super().get_route_handler()

        async def dispatch(request: Request) -> Response:
            try:
                return await handle(request)
            except RequestValidationError as exc:
                loc = exc.errors()[0]["loc"]
                if loc[:1] != ("body",):
                    raise
                issue = BadHistoryError() if loc[1:2] == ("history",) else BadQuestionError()
                view = to_user_facing(issue)
                status = issue.http_status
            except AppError as err:
                view = to_user_facing(err)
                status = err.http_status
                if isinstance(err, ModelBusyError):
                    view.code = "busy"
                elif isinstance(err, ModelUnavailableError):
                    view.code = "model_unavailable"
            return JSONResponse(view.model_dump(mode="json"), status_code=status)

        return dispatch


router = APIRouter(tags=["chat"], route_class=ChatRoute)


@router.post("/api/trips/{trip_id}/chat", status_code=202, response_model=JobRef)
async def ask(
    trip_id: int, chat: ChatRequest, state: Annotated[AppState, Depends(get_state)]
) -> JobRef:
    return await state.chat.start_question(trip_id, chat)

# ADDED [PROMPT #42]: reviewed ratings and bounded chat tool results.
import json
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from trip_journal.agent.llm import ToolCall
from trip_journal.agent.tools import (
    LookupPlaceArgs,
    NoteView,
    ToolContext,
    ToolFn,
    ToolOutcome,
    ToolRegistry,
    default_registry,
    truncate_text,
    unwrap_tool_result,
    wrap_tool_result,
)
from trip_journal.config import CHAT_TOOL_RESULT_MAX_CHARS
from trip_journal.domain.grounding import extract_citations
from trip_journal.places.lookup import PlaceName, cache_key


class ListRatedNotesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    min_rating: int = Field(default=1, ge=1, le=5)
    limit: int = Field(default=10, ge=1, le=20)


class RatedNoteView(NoteView):
    rating: int
    category: str
    dish: str | None


async def list_rated_notes(args: ListRatedNotesArgs, ctx: ToolContext) -> list[RatedNoteView]:
    rows = ctx.repos.suggestions.list_rated(ctx.trip_id, args.min_rating, args.limit)
    result = []
    for row in rows:
        fields = dict(row)
        fields["text"], fields["truncated"] = truncate_text(row["text"])
        result.append(RatedNoteView(**fields, cite=f"[note:{row['note_id']}]"))
    return result


# ADDED [PROMPT #43]: only look up coordinates recorded on a stop in this trip.
async def lookup_trip_place(args: LookupPlaceArgs, ctx: ToolContext) -> PlaceName:
    stop = ctx.repos.stops.find_by_coordinates(
        ctx.trip_id, cache_key(args.lat), cache_key(args.lon)
    )
    if stop is None:
        return PlaceName(name=None, source="none")
    return await ctx.places.lookup(
        args.lat, args.lon, imported_name=stop.name, stop_id=stop.id, allow_online=False
    )


def cap_tool_result(
    items: list[dict[str, Any]], max_chars: int
) -> tuple[str, list[dict[str, Any]]]:
    """Keep the longest prefix that fits, counting the same JSON escaping as the tool wrapper."""

    def encode(value: object) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    parts = []
    size = len('{"records":[],"truncated":true}')
    for i, item in enumerate(items):
        encoded = encode(item)
        size += len(encoded) + int(i > 0)
        if size + int(i == len(items) - 1) > max_chars:
            break
        parts.append(encoded)
    truncated = len(parts) < len(items)
    body = '{"records":[' + ",".join(parts) + '],"truncated":' + encode(truncated) + "}"
    if len(body) > max_chars:
        raise ValueError("budget too small for the result envelope")
    return body, items[: len(parts)]


class CappedRegistry(ToolRegistry):
    def __init__(
        self, base: ToolRegistry, on_lookup: Callable[[ToolCall], None] | None = None
    ) -> None:
        self.base = base
        self.on_lookup = on_lookup

    @property
    def names(self) -> list[str]:
        return self.base.names

    def register(
        self, name: str, args_model: type[BaseModel], fn: ToolFn, description: str
    ) -> None:
        self.base.register(name, args_model, fn, description)

    def schemas(self) -> list[dict[str, Any]]:
        return self.base.schemas()

    async def execute(self, call: ToolCall, context: ToolContext) -> ToolOutcome:
        if self.on_lookup:
            self.on_lookup(call)
        outcome = await self.base.execute(call, context)
        payload = unwrap_tool_result(outcome.content)
        if "records" in payload:
            body, kept = cap_tool_result(payload["records"], CHAT_TOOL_RESULT_MAX_CHARS)
            capped = json.loads(body)
            capped["truncated"] |= payload["truncated"]
            ids = [cid for item in kept for cid in extract_citations(item["cite"])]
            return ToolOutcome(content=wrap_tool_result(capped), returned_ids=ids)
        if len(outcome.content.split("\n", 2)[1]) > CHAT_TOOL_RESULT_MAX_CHARS:
            return ToolOutcome(content=wrap_tool_result({"truncated": True}), error=outcome.error)
        return outcome


def chat_registry(on_lookup: Callable[[ToolCall], None] | None = None) -> CappedRegistry:
    base = default_registry()
    # CHANGED [PROMPT #43]: replace the shared online-capable lookup in the chat registry.
    base.register(
        "lookup_place",
        LookupPlaceArgs,
        lookup_trip_place,
        "Get an imported or cached name for coordinates of a stop in the active trip.",
    )
    base.register(
        "list_rated_notes",
        ListRatedNotesArgs,
        list_rated_notes,
        "List the trip's reviewed ratings, highest first.",
    )
    return CappedRegistry(base, on_lookup)

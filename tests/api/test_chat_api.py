# ADDED [PROMPT #42]: public chat request and finished job contracts.
import pytest
from fastapi.testclient import TestClient

from tests.fixtures.organizer import import_sample_trip, wait_job
from trip_journal.agent.llm import FakeLLMClient, LLMReply, ModelStatus
from trip_journal.api.deps import AppState
from trip_journal.services.jobs import JobRunner


def test_question_returns_answer_view(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    answer = "That is not in your records."
    # CHANGED [PROMPT #46]: a no-tool exemption is re-asked once, so script it twice.
    state.chat.llm_factory = lambda _: FakeLLMClient([LLMReply(content=answer)] * 2)
    reply = client.post(f"/api/trips/{trip}/chat", json={"question": " Where? "})
    assert reply.status_code == 202 and reply.json()["kind"] == "chat"
    job = wait_job(client, reply.json()["job_id"])
    assert job["state"] == "done"
    view = job["result"]
    assert (view["question"], view["text"], view["history_ok"]) == ("Where?", answer, True)
    assert view["unsupported_count"] == 0 and view["sentences"][0]["supported"]
    assert view["trace"][0]["name"] == "trip_days"


def test_chat_error_codes(organizer_client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    url = f"/api/trips/{trip}/chat"
    request = {"question": "Where?"}
    for payload, code in [
        ({"question": ""}, "bad_question"),
        ({**request, "history": [{}]}, "bad_history"),
    ]:
        reply = client.post(url, json=payload)
        assert (reply.status_code, reply.json()["code"]) == (422, code)
    missing = client.post("/api/trips/-1/chat", json=request)
    assert (missing.status_code, missing.json()["code"]) == (404, "trip_not_found")
    monkeypatch.setattr(JobRunner, "running", property(lambda _: object()))
    busy = client.post(url, json=request)
    assert (busy.status_code, busy.json()["code"]) == (429, "busy")
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    down = ModelStatus(reachable=False, model_installed=False, model_name="fake", base_url="x")
    state.chat.llm_factory = lambda _: FakeLLMClient([], status_value=down)
    unavailable = client.post(url, json=request)
    assert (unavailable.status_code, unavailable.json()["code"]) == (503, "model_unavailable")

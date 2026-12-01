# ADDED [PROMPT #42]: Ask page, job fragments, escaping and recoverable errors.
import json
import re
from html import escape, unescape

import pytest
from fastapi.testclient import TestClient

from tests.agent.test_loop import call
from tests.fixtures.organizer import SAMPLE_DAY, import_sample_trip, wait_job
from trip_journal.agent.chat import ChatRequest
from trip_journal.agent.llm import FakeLLMClient, LLMReply, ModelStatus
from trip_journal.api.deps import AppState
from trip_journal.config import CHAT_MAX_INCOMING_MESSAGES, CHAT_MAX_MESSAGE_CHARS
from trip_journal.services.jobs import JobRef, JobRunner


def test_empty_and_missing(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    html = client.get(f"/trips/{trip}/ask").text
    assert "A day in Lisbon" in html and f'href="/trips/{trip}"' in html
    for hook in ("ask-form", "ask-question", "ask-submit", "ask-clear", "conversation"):
        assert html.count(f'data-testid="{hook}"') == 1
    assert 'aria-describedby="ask-error"' in html and 'id="ask-error"' in html
    assert 'maxlength="500"' in html and 'name="history" value="[]"' in html
    # ADDED [PROMPT #43]: the hidden field uses the same limits as ChatRequest.
    assert f'data-max-messages="{CHAT_MAX_INCOMING_MESSAGES}"' in html
    assert f'data-max-message-chars="{CHAT_MAX_MESSAGE_CHARS}"' in html
    assert 'data-testid="conversation" aria-live="polite"></div>' in html
    assert html.count('id="cite-panel-chat"') == 1
    assert "/static/chat.js" in html
    missing = client.get("/trips/-1/ask")
    assert missing.status_code == 404 and 'data-code="trip_not_found"' in missing.text


def test_answer_progress_followup_and_escaping(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    url = f"/trips/{trip}/ask"
    raw = "<script>private</script>"
    note = state.repos.notes.add(trip, "unsafe", raw, SAMPLE_DAY + "T12:00:00Z", 0)
    answer = f"Recorded {raw} [note:{note}]."
    fake = FakeLLMClient(
        [
            call("search_notes", '{"query":"private"}'),
            LLMReply(content=answer),
            LLMReply(content=f"Again [note:{note}]. Unknown."),
        ],
        delay_s=0.05,
    )
    state.chat.llm_factory = lambda _: fake
    reply = client.post(url, data={"question": raw, "history": "[]"})
    assert "Loading the trip's days…" in unescape(reply.text) and 'role="status"' in reply.text
    assert re.search(r"\(\d+ s\)", reply.text)
    job = re.search(r'hx-get="(/jobs/([^/]+)/fragment)"', reply.text)
    assert job and wait_job(client, job[2])["state"] == "done"
    html = client.get(job[1]).text
    assert f'data-question="{escape(raw)}"' in html and f'data-answer="{escape(answer)}"' in html
    assert 'data-history-ok="true"' in html and 'data-testid="answer"' in html
    assert 'hx-target="#cite-panel-chat"' in html and 'id="cite-panel-chat"' not in html
    assert f'data-testid="cite-note-{note}"' in html
    assert "unsupported sentences" not in html
    assert '<details data-testid="answer-trace">' in html and html.count("<details") == 1
    assert "prefetch (loaded by the app)" in html and "trip_days" in html
    panel = client.get(f"/trips/{trip}/citations/note/{note}").text
    assert raw not in html + panel and escape(raw) in panel
    history = [{"role": "user", "content": raw}, {"role": "assistant", "content": answer}]
    followup = client.post(url, data={"question": "Again?", "history": json.dumps(history)})
    job = re.search(r'hx-get="(/jobs/([^/]+)/fragment)"', followup.text)
    assert job and wait_job(client, job[2])["state"] == "done"
    assert fake.calls[-1][-3:-1] == history
    html = client.get(job[1]).text
    assert 'data-testid="answer-unsupported"' in html and "(unsupported)" in html
    assert "1 unsupported sentence<" in html
    reload = client.get(url).text
    assert 'name="history" value="[]"' in reload and raw not in reload and answer not in reload


def test_failed_job_fragment(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    state.chat.llm_factory = lambda _: FakeLLMClient([LLMReply(content=" ")])
    reply = client.post(f"/trips/{trip}/ask", data={"question": "Where?"})
    job = re.search(r'hx-get="(/jobs/([^/]+)/fragment)"', reply.text)
    assert job and wait_job(client, job[2])["state"] == "failed"
    html = client.get(job[1]).text
    assert 'data-testid="answer-failed" data-history-ok="false"' in html
    assert "The agent could not finish" in html and "trip_days" in html
    assert '<details data-testid="answer-trace">' in html and html.count("<details") == 1


# ADDED [PROMPT #43]: immediate completions use the answer view and preserve the full text.
def test_immediate_answer_keeps_full_text(
    organizer_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    answer = "Some text " + "\U0001f30d" * CHAT_MAX_MESSAGE_CHARS + "."
    # CHANGED [PROMPT #44]: second reply for the F-1 re-ask.
    state.chat.llm_factory = lambda _: FakeLLMClient(
        [LLMReply(content=answer), LLMReply(content=answer)]
    )
    start_question = state.chat.start_question

    async def start_and_finish(trip_id: int, request: ChatRequest) -> JobRef:
        ref = await start_question(trip_id, request)
        await state.jobs.wait(ref.job_id)
        return ref

    monkeypatch.setattr(state.chat, "start_question", start_and_finish)
    reply = client.post(f"/trips/{trip}/ask", data={"question": "Where?"})
    assert reply.status_code == 200 and 'data-state="done"' in reply.text
    assert 'data-history-ok="true"' in reply.text and f'data-answer="{answer}"' in reply.text
    assert f"{answer}\n" in reply.text


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("bad_question", 422),
        ("bad_history", 422),
        ("busy", 429),
        ("model_unavailable", 503),
        ("trip_not_found", 404),
    ],
)
def test_form_error(
    organizer_client: TestClient, monkeypatch: pytest.MonkeyPatch, code: str, status: int
) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    question = "  " if code == "bad_question" else "  <script>Q?</script>  "
    if code == "busy":
        monkeypatch.setattr(JobRunner, "running", property(lambda _: object()))
    if code == "model_unavailable":
        down = ModelStatus(reachable=False, model_installed=False, model_name="fake", base_url="x")
        state.chat.llm_factory = lambda _: FakeLLMClient([], status_value=down)
    url = f"/trips/{-1 if code == 'trip_not_found' else trip}/ask"
    reply = client.post(
        url, data={"question": question, "history": "<script>" if code == "bad_history" else "[]"}
    )
    assert reply.status_code == status and f'data-code="{code}"' in reply.text
    assert f'data-question="{escape(question)}"' in reply.text and "<script>" not in reply.text
    if code == "busy":
        assert "Another AI task is running. Try again when it finishes." in reply.text
    if code == "model_unavailable":
        assert 'data-testid="model-banner"' in reply.text

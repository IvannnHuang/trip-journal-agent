# ADDED [PROMPT #51]: U6 CI-1 page tests (plan step 20): the hooks and fragments the reload resume
# in chat.js and journal.js depends on. AI-assisted, Claude Opus 5.5.
"""CI-1: a running answer or journal job survives a page reload in the same tab.

The scripts keep `{job_id, started_at}` in sessionStorage and, on load, poll
`/jobs/<id>/fragment` again. These tests check the server side of that contract: the hooks are
still on the pages, the running fragment carries a job URL the scripts can parse, a resumed poll
gets the finished view, and an unknown job id ends the poll with an alert (no `hx-get`), so a
reload after a server restart does not poll forever.
"""

from __future__ import annotations

import re

from fastapi.testclient import TestClient

from tests.fixtures.organizer import SAMPLE_DAY, import_sample_trip, wait_job
from trip_journal.agent.llm import FakeLLMClient, LLMReply
from trip_journal.api.deps import AppState

HX = {"HX-Request": "true"}
# The same shape the scripts parse: /^\/jobs\/([^/]+)\/fragment$/
JOB_URL = re.compile(r'hx-get="(/jobs/([^/"]+)/fragment)"')


def test_ask_page_keeps_resume_hooks_and_script(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    html = client.get(f"/trips/{trip}/ask").text
    assert 'id="ask-form"' in html and 'data-testid="ask-form"' in html
    assert 'id="ask-job"' in html and 'hx-target="#ask-job"' in html
    assert re.search(rf'hx-post="/trips/{trip}/ask"', html)
    script = client.get("/static/chat.js")
    assert script.status_code == 200
    for piece in ("tj.job.ask.", "sessionStorage", "/fragment", "clearJob()", "htmx.process"):
        assert piece in script.text


def test_journal_page_keeps_resume_hooks_and_script(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    html = client.get(f"/trips/{trip}/days/{SAMPLE_DAY}/journal").text
    assert 'id="journal-job"' in html and 'data-testid="write-journal"' in html
    assert 'hx-target="#journal-job"' in html and 'id="journal-live"' in html
    script = client.get("/static/journal.js")
    assert script.status_code == 200
    for piece in ("tj.job.journal.", "sessionStorage", "/fragment", "clearJob()", "htmx.process"):
        assert piece in script.text


def test_resumed_answer_poll_gets_the_answer(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    # Two replies: an uncited answer is asked again once (F-1).
    fake = FakeLLMClient(
        [LLMReply(content="Not much."), LLMReply(content="Not much.")], delay_s=0.05
    )
    state.chat.llm_factory = lambda _: fake
    reply = client.post(f"/trips/{trip}/ask", data={"question": "What?", "history": "[]"})
    running = JOB_URL.search(reply.text)
    assert running and 'data-state="running"' in reply.text
    # A reload: the page comes back empty and the script polls the stored id again.
    assert 'data-testid="answer"' not in client.get(f"/trips/{trip}/ask").text
    assert wait_job(client, running[2])["state"] == "done"
    resumed = client.get(running[1], headers=HX).text
    assert 'data-testid="answer"' in resumed and not JOB_URL.search(resumed)


def test_resumed_journal_poll_gets_the_draft(organizer_client: TestClient) -> None:
    client = organizer_client
    trip = import_sample_trip(client)
    state: AppState = client.app.state.trip  # type: ignore[attr-defined]
    state.journal.llm_factory = lambda _: FakeLLMClient(
        [LLMReply(content="## summary\nA quiet day.")], delay_s=0.05
    )
    reply = client.post(
        f"/api/trips/{trip}/days/{SAMPLE_DAY}/journal", data={"tone": "casual"}, headers=HX
    )
    running = JOB_URL.search(reply.text)
    assert running and 'data-state="running"' in reply.text
    assert wait_job(client, running[2])["state"] == "done"
    resumed = client.get(running[1], headers=HX).text
    assert "data-journal-result" in resumed and not JOB_URL.search(resumed)


def test_unknown_job_ends_the_resumed_poll(organizer_client: TestClient) -> None:
    gone = organizer_client.get("/jobs/no-such-job/fragment", headers=HX)
    assert gone.status_code == 200  # swapped by htmx, so both scripts see the alert
    assert 'role="alert"' in gone.text and "data-code=" in gone.text
    assert not JOB_URL.search(gone.text)

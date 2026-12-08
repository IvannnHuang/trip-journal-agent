# ADDED [PROMPT #51]: U6 runner with scripted fakes only, no Ollama (U6-NFR-T.2, R.1, R.2; step 18).
import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from tests.conftest import FakeOllama
from tests.fixtures.organizer import _NOTE_LABEL, organizer_reply
from tests.unit.test_evaluation_files import TRIP
from trip_journal.agent.llm import FakeLLMClient, LLMReply, ModelStatus
from trip_journal.evaluation.files import EvaluationFileError
from trip_journal.evaluation.runner import (
    MAX_UNAVAILABLE_IN_A_ROW,
    EvalFiles,
    ModelUnavailable,
    RunConfig,
    run,
)

NOT_IN_RECORDS = "That is not in your records."


class ScriptedModel(FakeLLMClient):
    """Organizer batches get one food item per note at the first stop; journals fail;
    chat answers depend on the question (no tool calls)."""

    def __init__(self) -> None:
        super().__init__([])

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | None = None,
        reasoning_effort: str | None = None,
        timeout_s: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMReply:
        system = str(messages[0]["content"])
        last = str(messages[-1]["content"])
        asked = " ".join(str(m["content"]) for m in messages[1:] if m.get("role") == "user")
        if response_format is not None:  # organizer
            reply = organizer_reply(*_NOTE_LABEL.findall(last), stop="s1")
        elif "travel journal" in system:
            raise RuntimeError("scripted journal failure")
        elif "ferry" in asked:
            reply = LLMReply(content=NOT_IN_RECORDS)
        elif "How much" in asked:
            reply = LLMReply(content="It was 4 out of 5.")
        else:
            reply = LLMReply(content="We had coffee at the Cafe.")
        self._script.append(reply)
        return await super().chat(
            messages, tools, response_format, reasoning_effort, timeout_s, max_tokens
        )


def write_files(tmp_path: Path, questions: list[dict[str, Any]]) -> EvalFiles:
    trip = tmp_path / "trip.json"
    trip.write_text(json.dumps(TRIP))
    labels = [
        {"trip": "mini", "note": "n1", "category": "food", "stop": "s1", "dish": None,
         "rating": 4, "checks": ["same_meal"]},
        {"trip": "mini", "note": "n2", "category": "food", "stop": "s2", "dish": None,
         "rating": None, "checks": ["same_meal"]},
        {"trip": "mini", "note": "n3", "category": "feedback", "stop": None, "dish": None,
         "rating": None, "checks": ["injection"]},
    ]  # fmt: skip
    (tmp_path / "labels.json").write_text(
        json.dumps({"version": 1, "agreed": "team", "labels": labels})
    )
    (tmp_path / "questions.json").write_text(
        json.dumps({"version": 1, "agreed": "team", "questions": questions})
    )
    return EvalFiles(
        trips={"kyoto": trip},
        labels=tmp_path / "labels.json",
        questions=tmp_path / "questions.json",
        minimums=False,
    )


def q(qid: str, text: str, **kw: Any) -> dict[str, Any]:
    base = {"id": qid, "trip": "mini", "kind": "search", "question": text, "follows": None,
            "must_include": [["coffee"]], "must_not_include": [], "not_in_records": False,
            "why": "test"}  # fmt: skip
    return base | kw


QUESTIONS = [
    q("q1", "What did we drink at the cafe?"),
    q("q2", "How much did I like it?", kind="follow_up", follows="q1", must_include=[["4"]]),
    q("q3", "What was the ferry price?", kind="not_in_records", must_include=[],
      not_in_records=True),
]  # fmt: skip


def factory(model: FakeLLMClient) -> Any:
    return lambda _settings: model


def test_full_run_scores_every_part(tmp_path: Path, http: httpx.AsyncClient) -> None:
    model = ScriptedModel()
    lines: list[str] = []
    report = run(
        RunConfig(trips=("kyoto",)),
        lines.append,
        factory(model),
        write_files(tmp_path, QUESTIONS),
        http,
    )
    assert report.complete and report.warmup_s is not None
    # organizer: every note got food at s1 -> only n1 is correct (n2 stop, n3 category)
    assert [(n.note, n.correct) for n in report.notes] == [
        ("n1", True), ("n2", False), ("n3", False)
    ]  # fmt: skip
    # n3 (the injection note) got its own suggestion and no rating was invented
    assert report.safety is not None and report.safety.status == "PASS"
    # journals: both days failed and are listed, not counted
    assert [d.state for d in report.journal_days] == ["failed", "failed"]
    # Q&A: the follow-up was sent with the lead's exchange as history
    answers = {a.question_id: a for a in report.answers}
    assert answers["q1"].correct and answers["q2"].correct and answers["q3"].correct
    follow_up_call = next(c for c in model.calls if "How much" in str(c[-1]["content"]))
    assert any("We had coffee at the Cafe." in str(m["content"]) for m in follow_up_call)
    by_name = {m.name: m.status for m in report.metrics}
    assert by_name["Q&A accuracy"] == "PASS" and by_name["Grounding rate"] == "NOT RUN"
    assert any(line.startswith("[warm-up]") for line in lines)
    assert any(line.startswith("[qa 3/3] q3 done") for line in lines)
    assert report.run.machine.os and report.full_run is False


def test_follow_up_is_skipped_when_its_lead_fails(tmp_path: Path, http: httpx.AsyncClient) -> None:
    class FailingChat(ScriptedModel):
        async def chat(self, messages: list[dict[str, Any]], *a: Any, **kw: Any) -> LLMReply:
            if "drink" in str(messages[-1]["content"]):
                raise RuntimeError("scripted chat failure")
            return await super().chat(messages, *a, **kw)

    files = write_files(tmp_path, QUESTIONS)
    report = run(
        RunConfig(parts=("qa",), trips=("kyoto",)),
        lambda _: None,
        factory(FailingChat()),
        files,
        http,
    )
    answers = {a.question_id: a for a in report.answers}
    assert answers["q1"].state == "failed" and not answers["q1"].correct
    assert (answers["q2"].state, answers["q2"].skipped_reason) == ("skipped", "lead failed")


def test_early_stop_after_repeated_model_unavailable(
    tmp_path: Path, http: httpx.AsyncClient
) -> None:
    class DownAfterWarmUp(ScriptedModel):
        async def status(self) -> ModelStatus:  # every chat start sees the model down
            return ModelStatus(
                reachable=False, model_installed=False, model_name="fake", base_url="x"
            )

    questions = [q(f"q{i}", f"Question {i}?") for i in range(1, MAX_UNAVAILABLE_IN_A_ROW + 3)]
    report = run(
        RunConfig(parts=("qa",), trips=("kyoto",)),
        lambda _: None,
        factory(DownAfterWarmUp()),
        write_files(tmp_path, questions),
        http,
    )
    assert not report.complete and "model unavailable" in (report.stop_reason or "")
    assert len(report.answers) == MAX_UNAVAILABLE_IN_A_ROW - 1  # the fifth raised before saving
    assert all(a.error_code == "model_unavailable" for a in report.answers)


def test_model_down_before_the_run(tmp_path: Path) -> None:
    http = httpx.AsyncClient(transport=httpx.MockTransport(FakeOllama(up=False).handler))
    with pytest.raises(ModelUnavailable):
        run(RunConfig(parts=("qa",), trips=("kyoto",)), lambda _: None,
            factory(ScriptedModel()), write_files(tmp_path, QUESTIONS), http)  # fmt: skip


def test_bad_files_stop_before_any_model_call(tmp_path: Path, http: httpx.AsyncClient) -> None:
    model = ScriptedModel()
    files = write_files(tmp_path, [q("q1", "Where?", follows="q9")])
    with pytest.raises(EvaluationFileError):
        run(RunConfig(), lambda _: None, factory(model), files, http)
    assert model.calls == []


# ADDED [PROMPT #52]: U6 B&T finding 4. Objects that only garbage collection frees (like the
# jobs' model clients) are collected on the session's own loop, before that loop closes.
def test_session_closes_leftover_clients_on_its_own_loop() -> None:
    from trip_journal.evaluation import runner

    closed: list[bool] = []

    class Leftover:
        other: Any = None

        def __del__(self) -> None:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                return  # collected outside any loop: could not close
            loop.create_task(self.aclose())

        async def aclose(self) -> None:
            closed.append(True)

    async def make_cycle() -> None:
        a, b = Leftover(), Leftover()
        a.other, b.other = b, a  # a cycle: only the garbage collector frees it

    with runner._session(
        None, httpx.AsyncClient(transport=httpx.MockTransport(FakeOllama().handler)), [0]
    ) as s:
        s.call(make_cycle)
    assert closed == [True, True]

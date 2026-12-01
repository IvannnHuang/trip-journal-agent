# ADDED [PROMPT #42]: trip Q&A request tests.
import pytest
from pydantic import ValidationError

from trip_journal.agent.chat import ChatRequest


@pytest.mark.parametrize("question", ["", "   ", "x" * 501, None, 3])
def test_bad_question(question: object) -> None:
    with pytest.raises(ValidationError):
        ChatRequest.model_validate({"question": question})


@pytest.mark.parametrize(
    "history",
    [
        None,
        "[]",
        [{"role": "user", "content": "q"}],
        [{"role": "assistant", "content": "a"}, {"role": "user", "content": "q"}],
        [{"role": "user", "content": ""}, {"role": "assistant", "content": "a"}],
        [{"role": "user", "content": "q"}, {"role": "assistant", "content": "x" * 2001}],
        [{"role": "system", "content": "q"}, {"role": "assistant", "content": "a"}],
    ],
)
def test_bad_history(history: object) -> None:
    with pytest.raises(ValidationError):
        ChatRequest.model_validate({"question": "q", "history": history})


def test_drop_oldest_before_checking_roles() -> None:
    pairs = [{"role": "user", "content": "q"}, {"role": "assistant", "content": "a" * 2000}] * 10
    req = ChatRequest.model_validate({"question": " " + "x" * 500 + " ", "history": [{}, *pairs]})
    assert len(req.history) == 20 and req.question == "x" * 500
    assert ChatRequest(question="q").history == []

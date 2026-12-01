# ADDED [PROMPT #42]: trip Q&A history tests.
from trip_journal.agent.chat import ChatTurn, trim_history


def test_suffix_and_assistant_cut() -> None:
    history = [
        t
        for i in range(4)
        for t in (
            ChatTurn(role="user", content=str(i) * 1000),
            ChatTurn(role="assistant", content="a" * 601),
        )
    ]
    trimmed = trim_history(history)
    assert trimmed[::2] == history[2::2]
    assert len(trimmed) == 6 and all(t.content == "a" * 599 + "…" for t in trimmed[1::2])
    assert history[-1].content == "a" * 601

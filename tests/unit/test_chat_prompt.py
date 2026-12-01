# ADDED [PROMPT #42]: trip Q&A prompt tests.
from trip_journal.agent.prompts import PromptLibrary
from trip_journal.config import NOT_IN_RECORDS


def test_prompt_grounding_and_day_rules() -> None:
    prompt = PromptLibrary().get("chat")
    assert NOT_IN_RECORDS in prompt and "Every sentence ends with at least one citation" in prompt
    assert "use the list to find the date" in prompt

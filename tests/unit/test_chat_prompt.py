# ADDED [PROMPT #42]: trip Q&A prompt tests.
from trip_journal.agent.prompts import PromptLibrary
from trip_journal.config import NOT_IN_RECORDS


def test_prompt_grounding_and_day_rules() -> None:
    prompt = PromptLibrary().get("chat")
    assert NOT_IN_RECORDS in prompt and "Every sentence ends with at least one citation" in prompt
    assert "use the list to find the date" in prompt


# ADDED [PROMPT #46]: finding 1 rules (place names via stops, ratings only from the tool).
def test_prompt_place_and_rating_rules() -> None:
    prompt = PromptLibrary().get("chat")
    assert "Place names are stored on stops" in prompt
    assert "Give a rating only when `list_rated_notes` returned it" in prompt
    assert "Never state a fact that the record you cite does not say" in prompt
    assert "do not add the sentence" in prompt

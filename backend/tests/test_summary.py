import asyncio

from app.services import llm


def test_short_message_is_not_sent_to_the_model(monkeypatch):
    async def fail(*args, **kwargs):
        raise AssertionError("model called")

    monkeypatch.setattr(llm, "generate", fail)
    text = "Envoie le CV vendredi."
    assert asyncio.run(llm.summarize(text)) == text


def test_long_message_is_summarized(monkeypatch):
    async def fake(*args, **kwargs):
        return "court"

    monkeypatch.setattr(llm, "generate", fake)
    assert asyncio.run(llm.summarize("mot " * 40)) == "court"

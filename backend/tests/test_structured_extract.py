import asyncio
from datetime import datetime, timezone

from app.services import llm


REFERENCE = datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc)


def extract(monkeypatch, content, description, due_date_text):
    async def fake_generate(task, text, tone=""):
        return (
            '{"tasks":[{"kind":"task","description":"%s",'
            '"due_date_text":"%s"}]}' % (description, due_date_text)
        )

    monkeypatch.setattr(llm, "generate", fake_generate)
    result = asyncio.run(llm.structured_extract(content, REFERENCE))
    return result["tasks"][0]["due_date"]


def test_translated_date_is_recovered(monkeypatch):
    due_date = extract(
        monkeypatch,
        "Préparer le rapport technique pour lundi prochain à 14h.",
        "Préparer le rapport technique",
        "Monday",
    )
    assert due_date == datetime(2027, 1, 4, 14, 0, tzinfo=timezone.utc)


def test_english_still_uses_ollama_expression(monkeypatch):
    due_date = extract(
        monkeypatch,
        "Prepare the report next monday.",
        "Prepare the report",
        "next monday",
    )
    assert due_date == datetime(2027, 1, 4, 0, 0, tzinfo=timezone.utc)

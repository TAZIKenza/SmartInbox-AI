from datetime import datetime, timezone

from app.connectors.gmail_sync import clean_text
from app.services.llm import deadline_task

EMAIL = ("Param\u00e8tres de notification\n\n\u00c0 remettre demain\n\nProjet\n"
         "Rapport+code\nDate limite : 1 janv.\nAfficher le devoir\n\n"
         "Google LLC, 1600 Amphitheatre\nCe message vous a \u00e9t\u00e9 envoy\u00e9")
R = datetime(2026, 12, 31, 23, 55, tzinfo=timezone.utc)


def test_footer_and_menu_are_removed():
    text = clean_text(EMAIL)
    assert "Google LLC" not in text and "notification" not in text
    assert "Date limite" in text


def test_deadline_goes_to_next_year():
    task = deadline_task(clean_text(EMAIL), R)
    assert task["due_date"] == datetime(2027, 1, 1, 23, 59, tzinfo=timezone.utc)
    assert task["description"] == "Rendre : Projet - Rapport+code"


def test_no_deadline_line():
    assert deadline_task("Envoie le CV vendredi.", R) is None

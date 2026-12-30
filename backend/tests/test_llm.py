from datetime import datetime, timezone

from app.services.llm import parse_due_date


REFERENCE = datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc)


def test_french_weekday_with_time():
    result = parse_due_date(
        "lundi prochain a 14:00",
        "Préparer le rapport lundi prochain a 14:00.",
        REFERENCE,
    )
    assert result == datetime(2027, 1, 4, 14, 0, tzinfo=timezone.utc)


def test_french_weekday_with_minutes():
    result = parse_due_date(
        "vendredi prochain a 14:30",
        "Envoyer le fichier vendredi prochain a 14:30.",
        REFERENCE,
    )
    assert result == datetime(2027, 1, 1, 14, 30, tzinfo=timezone.utc)


def test_english_weekday():
    result = parse_due_date(
        "next monday",
        "Prepare the report next monday.",
        REFERENCE,
    )
    assert result == datetime(2027, 1, 4, 0, 0, tzinfo=timezone.utc)


def test_relative_date():
    result = parse_due_date(
        "dans 7 jours",
        "Terminer le rapport dans 7 jours.",
        REFERENCE,
    )
    assert result == datetime(2027, 1, 5, 10, 0, tzinfo=timezone.utc)


def test_date_not_present_in_message():
    result = parse_due_date(
        "lundi prochain",
        "Préparer le rapport demain.",
        REFERENCE,
    )
    assert result is None


def test_empty_expression():
    result = parse_due_date(None, "Préparer le rapport.", REFERENCE)
    assert result is None

"""Detect date expressions directly in the original message."""

import re

WEEKDAY = r"(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"

# Optional time, such as "à 14h" or "à 9h30".
TIME = r"(?:\s+(?:à|a)\s+(?:[01]?\d|2[0-3])(?:h(?:[0-5]\d)?|:[0-5]\d)(?!\w))?"

DATE_PATTERN = re.compile(
    r"(?<![\w-])"
    r"(?:"
    rf"(?:ce\s+)?{WEEKDAY}(?!\s+(?:dernier|passé))(?:\s+prochain)?"
    r"|demain"
    r"|dans\s+\d+\s+(?:jours?|semaines?|mois)"
    r")"
    r"(?![\w-])"
    rf"{TIME}",
    re.IGNORECASE,
)


def find_date_expressions(content: str) -> list[str]:
    """Return date expressions exactly as written, in message order."""
    return [match.group(0) for match in DATE_PATTERN.finditer(content)]

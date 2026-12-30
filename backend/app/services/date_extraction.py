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


STOPWORDS = {
    "le", "la", "les", "un", "une", "des", "de", "du", "au", "aux", "et",
    "à", "en", "pour", "avec", "ce", "cette", "mon", "ma", "ton", "ta",
}


def _keywords(text: str) -> set[str]:
    """Keep the first 4 letters so that 'Envoie' matches 'Envoyer'."""
    words = re.findall(r"\w{2,}", text.casefold())
    return {word[:4] for word in words if word not in STOPWORDS}


def find_due_expression(description: str, content: str) -> str | None:
    """Return the deadline of a task, or None when in doubt."""
    task_words = _keywords(description)
    if not task_words:
        return None

    sentences = re.split(r"[.!?;\n]+", content)
    scores = [
        len(task_words & _keywords(sentence)) / len(task_words)
        for sentence in sentences
    ]
    best = max(scores, default=0)

    # Most task words must be found, in one sentence only.
    if best <= 0.5 or scores.count(best) != 1:
        return None

    # A description covering several sentences mixes several actions.
    covered = 0
    for part in sentences:
        words = _keywords(DATE_PATTERN.sub(" ", part))
        if words and len(words & task_words) / len(words) > 0.5:
            covered += 1
    if covered > 1:
        return None

    sentence = sentences[scores.index(best)]
    matches = list(DATE_PATTERN.finditer(sentence))
    if len(matches) != 1:
        return None

    # "la réunion de lundi" describes an event, not a deadline.
    before = sentence[: matches[0].start()]
    if re.search(r"\b(?:de|du|d['\u2019])\s*$", before, re.IGNORECASE):
        return None

    return matches[0].group(0)

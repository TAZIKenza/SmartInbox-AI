import re

import json
from datetime import datetime, timezone

import httpx
import dateparser

from app.core.config import settings
from app.services.date_extraction import find_date_expressions, find_due_expression
from ai.smartinbox_ai.prompts import prompt


async def generate(task: str, content: str, tone: str = "") -> str:
    """
    Envoie une demande à Ollama et retourne le texte généré.
    """

    payload = {
        "model": settings.ollama_model,
        "prompt": prompt(task, content, tone),
        "stream": False,
    }

    url = settings.ollama_base_url.rstrip("/") + "/api/generate"

    try:
        async with httpx.AsyncClient(
            timeout=settings.ollama_timeout_seconds
        ) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            result = response.json()

    except httpx.TimeoutException as exc:
        raise TimeoutError("ollama_timeout") from exc

    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"ollama_http_error: HTTP {exc.response.status_code}"
        ) from exc

    except httpx.RequestError as exc:
        raise RuntimeError("ollama_connection_error") from exc

    except (ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError("ollama_invalid_response") from exc

    if not isinstance(result, dict):
        raise RuntimeError("ollama_invalid_response")

    generated_text = result.get("response")

    if not isinstance(generated_text, str) or not generated_text.strip():
        raise RuntimeError("ollama_empty_response")

    return generated_text.strip()


def extract_json(raw: str) -> dict:
    """
    Extrait un objet JSON depuis la réponse du modèle.
    Accepte également les blocs Markdown contenant du JSON.
    """

    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("invalid_llm_output")

    text = raw.strip()

    if text.startswith("```"):
        lines = text.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        text = "\n".join(lines).strip()

    decoder = json.JSONDecoder()

    for index, char in enumerate(text):
        if char == "{":
            try:
                data, _ = decoder.raw_decode(text[index:])

                if isinstance(data, dict):
                    return data

            except json.JSONDecodeError:
                continue

    raise ValueError("invalid_llm_output")



def parse_due_date(
    date_expression: str | None,
    content: str,
    reference_date: datetime,
) -> datetime | None:
    """
    Interprète une échéance uniquement si l'expression
    existe réellement dans le message.
    """

    import re
    from datetime import timedelta

    if not isinstance(date_expression, str):
        return None

    expression = date_expression.strip()

    if not expression or len(expression) > 100:
        return None

    if expression.casefold() not in content.casefold():
        return None

    if reference_date.tzinfo is None:
        reference_date = reference_date.replace(tzinfo=timezone.utc)

    normalized = expression.casefold().strip()

    # Normaliser les heures françaises : 12h -> 12:00
    normalized = re.sub(
        r"\b(\d{1,2})h(\d{2})?\b",
        lambda m: f"{int(m.group(1)):02d}:{m.group(2) or '00'}",
        normalized,
    )

    normalized = re.sub(r"\bmidi\b", "12:00", normalized)
    normalized = re.sub(r"\bminuit\b", "00:00", normalized)

    weekdays = {
        "lundi": 0,
        "mardi": 1,
        "mercredi": 2,
        "jeudi": 3,
        "vendredi": 4,
        "samedi": 5,
        "dimanche": 6,
    }

    # Jour français avec heure facultative.
    weekday_pattern = (
        r"(?:(?:ce\s+)?"
        r"(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"
        r"(?:\s+prochain)?"
        r"|prochain\s+"
        r"(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"
        r")"
        r"(?:\s+(?:à|a|at)\s+(\d{1,2}:\d{2}))?"
    )

    weekday_match = re.fullmatch(weekday_pattern, normalized)

    if weekday_match:
        weekday_name = weekday_match.group(1) or weekday_match.group(2)
        time_text = weekday_match.group(3)

        target_weekday = weekdays[weekday_name]
        days_ahead = (target_weekday - reference_date.weekday()) % 7

        if days_ahead == 0:
            days_ahead = 7

        result = reference_date + timedelta(days=days_ahead)

        hour = 0
        minute = 0

        if time_text:
            hour, minute = map(int, time_text.split(":"))

            if hour > 23 or minute > 59:
                return None

        return result.replace(
            hour=hour,
            minute=minute,
            second=0,
            microsecond=0,
        )

    # Jours anglais avec ou sans next.
    english_weekdays = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }

    english_match = re.fullmatch(
        r"(?:next\s+)?"
        r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday)",
        normalized,
    )

    if english_match:
        target_weekday = english_weekdays[english_match.group(1)]
        days_ahead = (target_weekday - reference_date.weekday()) % 7

        if days_ahead == 0:
            days_ahead = 7

        result = reference_date + timedelta(days=days_ahead)

        return result.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

    settings_parser = {
        "RELATIVE_BASE": reference_date,
        "PREFER_DATES_FROM": "future",
        "RETURN_AS_TIMEZONE_AWARE": True,
        "PREFER_LOCALE_DATE_ORDER": True,
        "DATE_ORDER": "DMY",
        "TIMEZONE": "UTC",
    }

    try:
        languages = ["fr"] if any(
            word in normalized
            for word in ["demain", "aujourd", "dans ", "semaine", "mois"]
        ) else ["en"]

        parsed_date = dateparser.parse(
            normalized,
            languages=languages,
            settings=settings_parser,
        )

    except (ValueError, TypeError, OverflowError):
        return None

    if parsed_date is None:
        return None

    if parsed_date.tzinfo is None:
        parsed_date = parsed_date.replace(
            tzinfo=reference_date.tzinfo
        )
    else:
        parsed_date = parsed_date.astimezone(
            reference_date.tzinfo
        )

    return parsed_date



MONTHS = ["janv", "f\u00e9vr", "mars", "avr", "mai", "juin",
          "juil", "ao\u00fbt", "sept", "oct", "nov", "d\u00e9c"]


def deadline_task(content: str, received_at) -> dict | None:
    """Read an explicit 'Date limite : 1 janv.' line without using the model."""
    match = re.search(r"(?im)^\s*date limite\s*:\s*(\d{1,2})(?:er)?\s+([^\W\d_]+)", content)
    if not match or not received_at:
        return None
    word = match.group(2).casefold()
    month = next((i + 1 for i, name in enumerate(MONTHS) if word.startswith(name)), None)
    if not month:
        return None
    try:
        due = received_at.replace(month=month, day=int(match.group(1)),
                                  hour=23, minute=59, second=0, microsecond=0)
        if (received_at - due).days > 60:
            due = due.replace(year=due.year + 1)
    except ValueError:
        return None
    lines = [x.strip() for x in content[:match.start()].splitlines() if x.strip()]
    lines = [x for x in lines[-2:]
             if not x.casefold().startswith(("\u00e0 remettre", "nouveau"))]
    title = " - ".join(lines) or "Travail \u00e0 rendre"
    return {"kind": "task", "description": f"Rendre : {title}"[:300], "due_date": due}


async def structured_extract(
    content: str,
    received_at: datetime | None = None,
) -> dict:
    explicit = deadline_task(content, received_at)
    if explicit:
        return {"tasks": [explicit]}
    """
    Extrait les tâches et leurs éventuelles échéances.

    Le modèle doit conserver la langue originale du message
    et copier exactement les expressions de date.
    Python vérifie et interprète ensuite les échéances.
    """

    if not isinstance(content, str) or not content.strip():
        return {"tasks": []}

    if received_at is None:
        received_at = datetime.now(timezone.utc)

    task = (
        "Analyse le message fourni et extrais uniquement "
        "les actions concrètes réellement demandées.\n\n"

        "REGLES OBLIGATOIRES :\n"
        "1. Conserve exactement la langue originale du message. "
        "Si le message est en français, écris les descriptions "
        "en français. Ne traduis jamais en anglais.\n"

        "2. Une tache contient UNE SEULE action, avec un seul verbe. "
        "Si le message demande deux actions, retourne deux objets "
        "dans la liste tasks. Ne recopie jamais tout le message "
        "dans une description.\n"

        "3. Ne transforme pas une simple information, suggestion "
        "ou publicité en tâche.\n"

        "4. Pour due_date_text, copie mot pour mot l'expression "
        "de date présente dans le message original. "
        "Ne la traduis pas, ne la reformule pas et ne la raccourcis pas.\n"

        "5. Conserve les mots qui précisent la date, notamment "
        "'prochain', ainsi que l'heure exacte.\n"

        "6. Si aucune échéance explicite n'existe pour une tâche, "
        "utilise null.\n"

        "7. Ne calcule aucune date et n'invente aucune échéance.\n"

        "8. La description doit décrire l'action demandée, "
        "dans la langue du message.\n\n"

        "FORMAT DE SORTIE : retourne uniquement un JSON valide :\n"

        '{"tasks":[{"kind":"task",'
        '"description":"description dans la langue originale",'
        '"due_date_text":"expression exacte du message ou null"}]}\n\n'

        "Si aucune action concrète n'existe, retourne : "
        '{"tasks":[]}'
    )

    raw = await generate(task, content)
    data = extract_json(raw)

    tasks = data.get("tasks")

    if not isinstance(tasks, list):
        raise ValueError("invalid_tasks_structure")

    validated_tasks = []

    for item in tasks[:20]:

        if not isinstance(item, dict):
            continue

        description = item.get("description")

        if not isinstance(description, str):
            continue

        description = description.strip()

        if not description:
            continue

        kind = item.get("kind", "task")

        if not isinstance(kind, str):
            kind = "task"

        kind = kind.strip()[:20] or "task"

        description = faithful_description(description, content)
        # Dates found in the message take priority over the model output.
        if find_date_expressions(content):
            date_expression = find_due_expression(description, content)
        else:
            date_expression = item.get("due_date_text")

        due_date = parse_due_date(
            date_expression=date_expression,
            content=content,
            reference_date=received_at,
        )

        validated_tasks.append({
            "kind": kind,
            "description": description[:1000],
            "due_date": due_date,
        })

    return {"tasks": validated_tasks}

async def summarize(content: str) -> str:
    """Return short messages as they are: the model tends to invent details."""
    if len(content.split()) <= 30:
        return content.strip()
    return await generate("Résume ce message en 2 phrases maximum", content)


def faithful_description(description: str, content: str) -> str:
    """Show the original text when the model translated it or made up a number."""
    arabic = re.compile("[\u0600-\u06ff]")
    translated = arabic.search(content) and not arabic.search(description)
    invented = set(re.findall(r"\d+", description)) - set(re.findall(r"\d+", content))
    if translated or invented:
        return content.strip()[:300]
    return description

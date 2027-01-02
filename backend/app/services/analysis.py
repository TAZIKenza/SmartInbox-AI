
import logging

from sqlalchemy import select, desc

from ai.smartinbox_ai.classification import predict
from ai.smartinbox_ai.urgency import predict_urgency
from ai.smartinbox_ai.sentiment import predict_sentiment
from ai.smartinbox_ai.preprocessing import detect_language

from app.core.config import settings
from app.services.llm import generate, structured_extract
from app.services.llm import summarize
from app.models import Analysis, ExternalMessage, Task


logger = logging.getLogger(__name__)


def adjust_category(category, message, db):
    """Correct V16 on real emails fetched from the Gmail inbox."""
    if message.platform != "gmail":
        return category
    db.flush()
    synced = db.scalar(select(ExternalMessage).where(
        ExternalMessage.message_id == message.id))
    if not synced:
        return category
    if "(classroom)" in message.sender.casefold():
        return "important_professional"
    # Gmail already removed spam from the inbox.
    return "notification" if category == "spam" else category


def run_core(message, db):
    category, confidence = predict(
        message.content,
        settings.models_dir,
        settings.classifier_backend
    )

    predicted = category
    category = adjust_category(category, message, db)
    urgency = predict_urgency(message.content, category)

    latest = db.scalar(
        select(Analysis)
        .where(Analysis.message_id == message.id)
        .order_by(desc(Analysis.version))
    )

    next_version = latest.version + 1 if latest else 1

    analysis = Analysis(
        message_id=message.id,
        version=next_version,
        status="core_done",
        category=category,
        confidence=confidence,
        urgency=urgency,
        models={
            "classifier": settings.classifier_backend,
            "classifier_prediction": predicted,
            "urgency": "rules"
        }
    )

    db.add(analysis)
    message.language = detect_language(message.content)

    db.commit()
    db.refresh(analysis)

    return analysis


async def run_enrichment(analysis_id, message, db):
    analysis = db.get(Analysis, analysis_id)

    if analysis is None:
        logger.error("Analysis not found: %s", analysis_id)
        return

    errors = []

    # 1. Sentiment : analyse locale, indépendante du LLM.
    try:
        analysis.sentiment = predict_sentiment(message.content)
        analysis.models = {
            **(analysis.models or {}),
            "sentiment": "lexical_baseline"
        }

    except Exception:
        logger.exception("Sentiment analysis failed: %s", analysis_id)
        errors.append("sentiment_error")

    # 2. Résumé : opération indépendante.
    try:
        summary = await summarize(message.content)

        if summary and summary.strip():
            analysis.summary = summary.strip()
        else:
            errors.append("summary_empty")

    except Exception as exc:
        logger.exception("Summary generation failed: %s", analysis_id)

        error_text = str(exc).lower()

        if "timeout" in error_text:
            errors.append("llm_timeout")
        elif "connection" in error_text or "unavailable" in error_text:
            errors.append("model_unavailable")
        else:
            errors.append("summary_error")

    # 3. Extraction des tâches et de leurs échéances.
    try:
        extracted = await structured_extract(
            message.content,
            received_at=message.received_at
        )

        extracted_tasks = extracted.get("tasks", [])

        existing_tasks = db.scalars(
            select(Task).where(Task.analysis_id == analysis.id)
        ).all()

        # Indexer les tâches existantes pour éviter les doublons.
        existing_by_description = {
            task.description.strip().casefold(): task
            for task in existing_tasks
        }

        for item in extracted_tasks[:20]:

            if not isinstance(item, dict):
                continue

            description = item.get("description")

            if not isinstance(description, str):
                continue

            description = description.strip()

            if not description:
                continue

            normalized_description = description.casefold()

            due_date = item.get("due_date")

            existing_task = existing_by_description.get(
                normalized_description
            )

            # Si la tâche existe déjà, compléter son échéance
            # uniquement si elle n'en possède pas encore.
            if existing_task is not None:

                if existing_task.due_date is None and due_date is not None:
                    existing_task.due_date = due_date

                continue

            kind = item.get("kind", "task")

            if not isinstance(kind, str):
                kind = "task"

            kind = kind.strip()[:20] or "task"

            new_task = Task(
                analysis_id=analysis.id,
                kind=kind,
                description=description[:1000],
                due_date=due_date
            )

            db.add(new_task)

            existing_by_description[normalized_description] = new_task

    except Exception as exc:
        logger.exception("Task extraction failed: %s", analysis_id)

        error_text = str(exc).lower()

        if "timeout" in error_text:
            errors.append("llm_timeout")
        elif "connection" in error_text or "unavailable" in error_text:
            errors.append("model_unavailable")
        else:
            errors.append("task_extraction_error")

    # 4. Statut final : conserver les résultats partiels.
    analysis.models = {
        **(analysis.models or {}),
        "llm": settings.ollama_model
    }

    analysis.status = "completed"

    if errors:
        analysis.error_code = ",".join(sorted(set(errors)))[:50]
    else:
        analysis.error_code = None

    db.commit()
    db.refresh(analysis)

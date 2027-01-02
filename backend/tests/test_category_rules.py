from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.models import ExternalMessage, Message
from app.services.analysis import adjust_category


def check(sender, category, synced):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, autoflush=False)() as db:
        message = Message(user_id="u", platform="gmail", sender=sender,
                          content="x", content_hash="h",
                          received_at=datetime.now(timezone.utc))
        db.add(message)
        db.flush()
        if synced:
            db.add(ExternalMessage(account_id="a", external_id="e",
                                   message_id=message.id))
        return adjust_category(category, message, db)


def test_classroom_is_professional():
    assert check("Prof (Classroom)", "spam", True) == "important_professional"


def test_inbox_email_is_never_spam():
    assert check("Google", "spam", True) == "notification"


def test_other_categories_are_kept():
    assert check("Sara", "personal", True) == "personal"


def test_demo_messages_are_not_changed():
    assert check("Prof (Classroom)", "spam", False) == "spam"

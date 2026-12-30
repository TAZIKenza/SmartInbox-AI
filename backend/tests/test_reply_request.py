import pytest
from pydantic import ValidationError

from app.main import app
from app.schemas import ReplyRequest


def test_intent_is_accepted_and_optional():
    assert ReplyRequest(tone="professional", intent="accept").intent == "accept"
    assert ReplyRequest(tone="professional").intent is None


def test_unknown_intent_is_rejected():
    with pytest.raises(ValidationError):
        ReplyRequest(tone="professional", intent="promise")

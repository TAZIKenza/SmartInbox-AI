
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.smartinbox_ai.classification import predict, predict_rules
from ai.smartinbox_ai.urgency import predict_urgency
from ai.smartinbox_ai.preprocessing import normalize_text


def test_classification():
    assert predict_rules("Urgent réunion client aujourd'hui")[0] == "important_professional"


def test_classification_v16():
    label, confidence = predict(
        "Bonjour, votre entretien de recrutement est confirmé pour demain.",
        models_dir="ai/models",
        backend="svm",
    )
    assert label == "important_professional"
    assert confidence is None


def test_urgency():
    assert predict_urgency("Please reply immediately") == "high"


def test_unicode_normalization():
    assert normalize_text("cafe\u0301") == "café"

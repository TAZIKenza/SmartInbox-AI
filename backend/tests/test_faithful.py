from app.services.llm import faithful_description

ARABIC = "\u064a\u0631\u062c\u0649 \u0625\u0631\u0633\u0627\u0644 \u0627\u0644\u062a\u0642\u0631\u064a\u0631"


def test_translated_arabic_task_keeps_original():
    assert faithful_description("envoyer le rapport avant 15h", ARABIC) == ARABIC


def test_invented_number_keeps_original():
    text = "Envoie le rapport avant la fin de la journee."
    assert faithful_description("Envoyer le rapport avant 15h", text) == text


def test_correct_description_is_kept():
    text = "Prepare la demo dans 3 jours."
    assert faithful_description("Preparer la demo dans 3 jours", text) == "Preparer la demo dans 3 jours"

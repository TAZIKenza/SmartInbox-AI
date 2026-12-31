from ai.smartinbox_ai.urgency import predict_urgency


def test_arabic_today_is_high():
    text = "اجتماع مهم اليوم"
    assert predict_urgency(text) == "high"


def test_arabic_tomorrow_is_medium():
    assert predict_urgency("نلتقي غدا") == "medium"


def test_spam_is_never_urgent():
    text = "Cliquez immediatement, urgent !"
    assert predict_urgency(text, "spam") == "low"


def test_normal_urgent_message_stays_high():
    assert predict_urgency("urgent", "important_professional") == "high"

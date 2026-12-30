def predict_urgency(text: str):
    t = text.lower()
    high = ["immédiatement", "immediately", "urgent", "asap", "aujourd'hui", "today", "maintenant", "الآن", "عاجل"]
    medium = ["demain", "tomorrow", "cette semaine", "this week", "bientôt", "قريبا"]
    if any(x in t for x in high): return "high"
    if any(x in t for x in medium): return "medium"
    return "low"

def predict_urgency(text: str, category: str | None = None):
    # A spam must never look urgent, whatever words it uses.
    if category == "spam":
        return "low"
    t = text.lower()
    high = ["اليوم", "aujourd’hui", "immédiatement", "immediately", "urgent", "asap", "aujourd'hui", "today", "maintenant", "الآن", "عاجل"]
    medium = ["غدا", "غدًا", "demain", "tomorrow", "cette semaine", "this week", "bientôt", "قريبا"]
    if any(x in t for x in high): return "high"
    if any(x in t for x in medium): return "medium"
    return "low"

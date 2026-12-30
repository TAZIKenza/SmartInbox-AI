def predict_sentiment(text: str):
    # Baseline lexicale explicite ; remplacer/évaluer avec un modèle multilingue entraîné.
    positive = ["merci", "super", "excellent", "bravo", "happy", "great", "شكرا", "ممتاز"]
    negative = ["problème", "retard", "erreur", "déçu", "angry", "bad", "failed", "مشكلة", "سيء"]
    t = text.lower()
    p, n = sum(w in t for w in positive), sum(w in t for w in negative)
    return "positive" if p > n else "negative" if n > p else "neutral"

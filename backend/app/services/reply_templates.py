"""Fixed replies: the user chooses the intention, nothing is invented."""

SENTENCES = {
    "accept": "C'est noté, je m'en occupe.",
    "decline": "Je ne pourrai malheureusement pas donner suite à cette demande.",
    "clarify": "Pourriez-vous préciser votre demande, s'il vous plaît ?",
}

TONES = {
    "professional": ("Bonjour,", "Cordialement."),
    "friendly": ("Salut,", "Bonne journée !"),
    "formal": ("Madame, Monsieur,", "Veuillez agréer mes salutations distinguées."),
}


def build_reply(intent: str, tone: str) -> str:
    greeting, closing = TONES.get(tone, TONES["professional"])
    return f"{greeting}\n\n{SENTENCES[intent]}\n\n{closing}"

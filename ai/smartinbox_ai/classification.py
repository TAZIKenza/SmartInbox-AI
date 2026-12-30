import joblib
from functools import lru_cache
from pathlib import Path

LABELS = [
    "important_professional",
    "personal",
    "promotional",
    "notification",
    "spam",
]

RULES = {
    "spam": [
        "gagnez",
        "congratulations",
        "click here",
        "cliquez ici",
        "verify your account",
        "تحقق من حسابك",
    ],
    "promotional": [
        "promotion",
        "promo",
        "soldes",
        "réduction",
        "discount",
        "offre spéciale",
        "خصم",
    ],
    "notification": [
        "notification",
        "code de vérification",
        "verification code",
        "mise à jour",
        "delivery",
        "livraison",
    ],
    "important_professional": [
        "réunion",
        "meeting",
        "rapport",
        "deadline",
        "urgent",
        "client",
        "entretien",
        "projet",
        "موعد",
        "اجتماع",
    ],
    "personal": [
        "salut",
        "coucou",
        "hello",
        "comment ça va",
        "famille",
        "صباح الخير",
    ],
}


def predict_rules(text: str):
    t = text.lower()

    scores = {
        category: sum(1 for word in words if word in t)
        for category, words in RULES.items()
    }

    label = max(scores, key=scores.get)

    if scores[label] == 0:
        label = "personal"

    total = sum(scores.values())
    confidence = min(
        0.95,
        0.50 + (scores[label] / max(total, 1)) * 0.4,
    )

    return label, round(confidence, 3)


@lru_cache(maxsize=4)
def load_classifier(model_path: str):
    path = Path(model_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Modèle de classification introuvable : {path}"
        )

    model = joblib.load(path)

    if not hasattr(model, "predict"):
        raise TypeError("Le fichier chargé ne contient pas un modèle prédictif.")

    return model


def predict(
    text: str,
    models_dir: str = "ai/models",
    backend: str = "rules",
):
    if backend == "rules":
        return predict_rules(text)

    if backend != "svm":
        raise ValueError(
            f"Backend de classification inconnu : {backend}"
        )

    model_path = Path(models_dir) / "classifier_v16.joblib"
    model = load_classifier(str(model_path.resolve()))

    label = str(model.predict([text])[0])

    if label not in LABELS:
        raise ValueError(f"Classe prédite inconnue : {label}")

    # LinearSVC ne fournit pas de probabilités calibrées.
    # On conserve le format de retour attendu par le backend,
    # mais on ne présente pas une marge comme une confiance.
    return label, None

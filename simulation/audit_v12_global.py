
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


# ============================================================
# CONFIGURATION : uniquement les 5 datasets V12 officiels
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DATASETS = {
    "important_professional": BASE_DIR / "synthetic_messages_v12_important_professional.json",
    "notification": BASE_DIR / "synthetic_messages_v12_notification.json",
    "personal": BASE_DIR / "synthetic_messages_v12_personal.json",
    "promotional": BASE_DIR / "synthetic_messages_v12_promotional.json",
    "spam": BASE_DIR / "synthetic_messages_v12_spam.json",
}

EXPECTED_CATEGORIES = set(DATASETS.keys())
EXPECTED_LANGUAGES = {"fr", "en", "ar"}
EXPECTED_ROWS_PER_CATEGORY = 90
EXPECTED_FAMILIES_PER_CATEGORY = 30
EXPECTED_ROWS_PER_LANGUAGE = 30

REQUIRED_FIELDS = {
    "id",
    "content",
    "category",
    "language",
    "template_family",
    "template_group",
    "urgency",
    "sentiment",
    "source",
}


# ============================================================
# OUTILS
# ============================================================

def normalize_content(content):
    """Normalise un texte pour détecter les doublons potentiels."""
    text = unicodedata.normalize("NFKC", content).casefold()

    # Retire les accents et signes diacritiques.
    text = "".join(
        char for char in unicodedata.normalize("NFD", text)
        if unicodedata.category(char) != "Mn"
    )

    # Retire la ponctuation et les symboles.
    text = "".join(
        char if char.isalnum() else " "
        for char in text
    )

    return re.sub(r"\s+", " ", text).strip()


def print_section(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


# ============================================================
# CHARGEMENT
# ============================================================

all_rows = []
errors = []
warnings = []

print_section("AUDIT GLOBAL DES DATASETS SMARTINBOX AI - V12")

for expected_category, path in DATASETS.items():
    if not path.exists():
        errors.append(f"Fichier manquant : {path.name}")
        continue

    try:
        with path.open("r", encoding="utf-8") as file:
            rows = json.load(file)
    except Exception as exc:
        errors.append(f"Erreur de lecture de {path.name} : {exc}")
        continue

    if not isinstance(rows, list):
        errors.append(f"{path.name} : le JSON ne contient pas une liste.")
        continue

    print(f"{path.name} : {len(rows)} messages")

    for row in rows:
        if not isinstance(row, dict):
            errors.append(
                f"{path.name} : un élément n'est pas un objet JSON."
            )
            continue

        row["_audit_file"] = path.name
        row["_expected_category"] = expected_category
        all_rows.append(row)


if not all_rows:
    print("\nAucun message valide à auditer.")
    raise SystemExit(1)


# ============================================================
# 1. VOLUME GLOBAL ET CATEGORIES
# ============================================================

print_section("1. VOLUME GLOBAL ET CATEGORIES")

print(f"Nombre total de messages : {len(all_rows)}")
print(f"Nombre attendu : {len(DATASETS) * EXPECTED_ROWS_PER_CATEGORY}")

if len(all_rows) != len(DATASETS) * EXPECTED_ROWS_PER_CATEGORY:
    errors.append("Le nombre total de messages n'est pas égal à 450.")

category_counts = Counter(row.get("category") for row in all_rows)

for category in sorted(EXPECTED_CATEGORIES):
    count = category_counts.get(category, 0)
    print(f"{category} : {count} messages")

    if count != EXPECTED_ROWS_PER_CATEGORY:
        errors.append(
            f"{category} : {count} messages au lieu de "
            f"{EXPECTED_ROWS_PER_CATEGORY}."
        )

unexpected_categories = set(category_counts) - EXPECTED_CATEGORIES

if unexpected_categories:
    errors.append(
        f"Catégories inattendues : {sorted(unexpected_categories)}"
    )


# Vérifie que chaque fichier contient bien sa catégorie attendue.
for row in all_rows:
    if row.get("category") != row["_expected_category"]:
        errors.append(
            f"{row['_audit_file']} : catégorie incorrecte "
            f"pour le message {row.get('id')} "
            f"(attendu : {row['_expected_category']}, "
            f"trouvé : {row.get('category')})."
        )


# ============================================================
# 2. REPARTITION DES LANGUES
# ============================================================

print_section("2. REPARTITION DES LANGUES")

for category in sorted(EXPECTED_CATEGORIES):
    category_rows = [
        row for row in all_rows
        if row.get("category") == category
    ]

    language_counts = Counter(
        row.get("language") for row in category_rows
    )

    print(f"\n{category} : {dict(language_counts)}")

    if set(language_counts) != EXPECTED_LANGUAGES:
        errors.append(
            f"{category} : langues incorrectes "
            f"({sorted(language_counts)})."
        )

    for language in sorted(EXPECTED_LANGUAGES):
        count = language_counts.get(language, 0)

        if count != EXPECTED_ROWS_PER_LANGUAGE:
            errors.append(
                f"{category}/{language} : {count} messages "
                f"au lieu de {EXPECTED_ROWS_PER_LANGUAGE}."
            )


# ============================================================
# 3. FAMILLES DE SCENARIOS ET TRADUCTIONS
# ============================================================

print_section("3. FAMILLES DE SCENARIOS ET TRADUCTIONS")

for category in sorted(EXPECTED_CATEGORIES):
    category_rows = [
        row for row in all_rows
        if row.get("category") == category
    ]

    families = defaultdict(list)

    for row in category_rows:
        family = row.get("template_family")
        families[family].append(row)

    print(f"\n{category} : {len(families)} familles")

    if len(families) != EXPECTED_FAMILIES_PER_CATEGORY:
        errors.append(
            f"{category} : {len(families)} familles au lieu de 30."
        )

    for family, family_rows in sorted(
        families.items(),
        key=lambda item: str(item[0])
    ):
        if not family:
            errors.append(f"{category} : famille vide.")
            continue

        languages = [row.get("language") for row in family_rows]
        language_counts = Counter(languages)

        if len(family_rows) != 3:
            errors.append(
                f"{category}/{family} : {len(family_rows)} messages "
                f"au lieu de 3."
            )

        if set(languages) != EXPECTED_LANGUAGES:
            errors.append(
                f"{category}/{family} : traductions incomplètes "
                f"({dict(language_counts)})."
            )

        if any(count != 1 for count in language_counts.values()):
            errors.append(
                f"{category}/{family} : une langue apparaît "
                f"plusieurs fois ({dict(language_counts)})."
            )

        groups = {
            row.get("template_group")
            for row in family_rows
        }

        if None in groups or "" in groups:
            errors.append(
                f"{category}/{family} : template_group manquant."
            )
        elif len(groups) != 1:
            errors.append(
                f"{category}/{family} : template_group incohérent "
                f"entre les traductions ({groups})."
            )


# ============================================================
# 4. CHAMPS OBLIGATOIRES ET ANNOTATIONS
# ============================================================

print_section("4. CHAMPS OBLIGATOIRES ET ANNOTATIONS")

for row in all_rows:
    missing_fields = REQUIRED_FIELDS - set(row.keys())

    if missing_fields:
        errors.append(
            f"{row.get('id', 'ID inconnu')} : champs manquants "
            f"{sorted(missing_fields)}."
        )
        continue

    for field in (
        "id",
        "content",
        "category",
        "language",
        "template_family",
        "template_group",
        "source",
    ):
        value = row.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(
                f"{row.get('id')} : champ '{field}' vide ou invalide."
            )

    if row.get("urgency") is not None:
        warnings.append(
            f"{row.get('id')} : urgency est déjà renseigné."
        )

    if row.get("sentiment") is not None:
        warnings.append(
            f"{row.get('id')} : sentiment est déjà renseigné."
        )

print("Vérification des champs terminée.")


# ============================================================
# 5. IDENTIFIANTS DUPLIQUES
# ============================================================

print_section("5. IDENTIFIANTS")

ids = [
    row.get("id")
    for row in all_rows
    if row.get("id") is not None
]

id_counts = Counter(ids)
duplicate_ids = {
    identifier: count
    for identifier, count in id_counts.items()
    if count > 1
}

print(f"Identifiants présents : {len(ids)}")
print(f"Identifiants uniques : {len(set(ids))}")

if duplicate_ids:
    for identifier, count in duplicate_ids.items():
        errors.append(
            f"ID dupliqué : {identifier} ({count} occurrences)."
        )
else:
    print("Aucun identifiant dupliqué.")


# ============================================================
# 6. DOUBLONS EXACTS ET NORMALISES
# ============================================================

print_section("6. DOUBLONS DE CONTENU")

exact_contents = defaultdict(list)
normalized_contents = defaultdict(list)

for row in all_rows:
    content = row.get("content")

    if not isinstance(content, str) or not content.strip():
        continue

    exact_contents[content].append(row)

    normalized = normalize_content(content)

    if normalized:
        normalized_contents[normalized].append(row)


exact_duplicates = {
    content: rows
    for content, rows in exact_contents.items()
    if len(rows) > 1
}

normalized_duplicates = {
    content: rows
    for content, rows in normalized_contents.items()
    if len(rows) > 1
}

print(f"Contenus exacts dupliqués : {len(exact_duplicates)}")
print(f"Contenus normalisés dupliqués : {len(normalized_duplicates)}")

for content, rows in exact_duplicates.items():
    details = [
        f"{row.get('id')} ({row.get('category')}/{row.get('language')})"
        for row in rows
    ]
    errors.append(
        f"Doublon exact : {details} | contenu : {content[:100]}"
    )

for content, rows in normalized_duplicates.items():
    # Un doublon normalisé déjà exact a déjà été signalé.
    if len({row.get("content") for row in rows}) == 1:
        continue

    details = [
        f"{row.get('id')} ({row.get('category')}/{row.get('language')})"
        for row in rows
    ]

    errors.append(
        f"Doublon après normalisation : {details} "
        f"| contenu normalisé : {content[:100]}"
    )


# ============================================================
# 7. COHERENCE DES FAMILLES ENTRE CATEGORIES
# ============================================================

print_section("7. COHERENCE DES FAMILLES")

family_categories = defaultdict(set)

for row in all_rows:
    family = row.get("template_family")

    if family:
        family_categories[family].add(row.get("category"))

cross_category_families = {
    family: categories
    for family, categories in family_categories.items()
    if len(categories) > 1
}

if cross_category_families:
    print("Familles réutilisées dans plusieurs catégories :")

    for family, categories in sorted(cross_category_families.items()):
        print(f"- {family} : {sorted(categories)}")

    warnings.append(
        "Certaines familles portent le même nom dans plusieurs catégories. "
        "À examiner s'il s'agit de scénarios réellement identiques."
    )
else:
    print("Aucune famille réutilisée entre catégories.")


# ============================================================
# 8. RESULTAT FINAL
# ============================================================

print_section("RESULTAT FINAL")

print(f"Messages analysés : {len(all_rows)}")
print(f"Erreurs : {len(errors)}")
print(f"Avertissements : {len(warnings)}")

if errors:
    print("\nERREURS A CORRIGER :")

    for index, error in enumerate(errors, start=1):
        print(f"{index}. {error}")

if warnings:
    print("\nAVERTISSEMENTS A EXAMINER :")

    for index, warning in enumerate(warnings, start=1):
        print(f"{index}. {warning}")

if not errors:
    print("\nAUDIT STRUCTUREL GLOBAL : REUSSI")
    print("Les contrôles automatiques n'ont détecté aucune erreur.")
else:
    print("\nAUDIT GLOBAL : ECHEC")
    print("Ne lance pas encore l'entraînement du classificateur.")

print("\nIMPORTANT : cet audit vérifie la structure et les doublons.")
print("Il ne remplace pas la validation sémantique des messages.")

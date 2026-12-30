import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

DATASETS = [
    ("important_professional", Path("simulation/synthetic_messages_v12_important_professional.json")),
    ("notification", Path("simulation/synthetic_messages_v12_notification.json")),
    ("personal", Path("simulation/synthetic_messages_v12_personal.json")),
    ("promotional", Path("simulation/synthetic_messages_v12_promotional.json")),
    ("spam", Path("simulation/synthetic_messages_v15_spam.json")),
]

EXPECTED_LANGUAGES = {"fr", "en", "ar"}
EXPECTED_PER_DATASET = 90
EXPECTED_PER_LANGUAGE = 30
EXPECTED_FAMILIES = 30
EXPECTED_PER_FAMILY = 3

def normalize(text):
    text = unicodedata.normalize("NFKC", str(text)).casefold()
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"[^\w\s]", "", text, flags=re.UNICODE)
    return text

def load_dataset(expected_category, path):
    if not path.exists():
        return None, [f"FICHIER MANQUANT : {path.as_posix()}"]
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return None, [f"ERREUR JSON : {path.as_posix()} -> {exc}"]
    errors = []
    if not isinstance(rows, list):
        return None, [f"FORMAT INVALIDE : la racine doit être une liste dans {path.as_posix()}"]
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"Entrée #{i} : ce n'est pas un objet JSON.")
            continue
        for field in ("id", "category", "language", "template_family", "content"):
            if field not in row:
                errors.append(f"Entrée #{i} : champ manquant '{field}'.")
        if row.get("category") != expected_category:
            errors.append(
                f"Entrée #{i} ({row.get('id', 'ID inconnu')}) : catégorie "
                f"'{row.get('category')}' au lieu de '{expected_category}'."
            )
        if row.get("language") not in EXPECTED_LANGUAGES:
            errors.append(
                f"Entrée #{i} ({row.get('id', 'ID inconnu')}) : langue inattendue "
                f"'{row.get('language')}'."
            )
        if not str(row.get("content", "")).strip():
            errors.append(f"Entrée #{i} ({row.get('id', 'ID inconnu')}) : contenu vide.")
    return rows, errors

def main():
    report = []
    all_rows = []
    all_errors = []
    report.append("AUDIT GLOBAL SMARTINBOX AI - DATASETS V12 + SPAM V15")
    report.append("=" * 78)
    report.append("Fichiers sources explicitement sélectionnés (aucun glob).")
    report.append("")

    for expected_category, path in DATASETS:
        rows, errors = load_dataset(expected_category, path)
        report.append("=" * 78)
        report.append(f"DATASET : {expected_category}")
        report.append(f"FICHIER : {path.as_posix()}")
        report.append("-" * 78)
        if rows is None:
            report.extend(errors)
            all_errors.extend(errors)
            continue

        languages = Counter(row.get("language") for row in rows if isinstance(row, dict))
        families = defaultdict(list)
        ids = [row.get("id") for row in rows if isinstance(row, dict)]
        for row in rows:
            if isinstance(row, dict):
                families[row.get("template_family")].append(row)

        report.append(f"Messages : {len(rows)} (attendu : {EXPECTED_PER_DATASET})")
        report.append(f"Familles : {len(families)} (attendu : {EXPECTED_FAMILIES})")
        report.append(f"Répartition langues : {dict(sorted(languages.items()))}")
        report.append(f"Identifiants uniques dans le fichier : {len(set(ids))}/{len(ids)}")

        if len(rows) != EXPECTED_PER_DATASET:
            errors.append(f"Nombre de messages incorrect : {len(rows)} au lieu de {EXPECTED_PER_DATASET}.")
        if len(families) != EXPECTED_FAMILIES:
            errors.append(f"Nombre de familles incorrect : {len(families)} au lieu de {EXPECTED_FAMILIES}.")
        for lang in sorted(EXPECTED_LANGUAGES):
            if languages.get(lang, 0) != EXPECTED_PER_LANGUAGE:
                errors.append(
                    f"Répartition {lang} incorrecte : {languages.get(lang, 0)} "
                    f"au lieu de {EXPECTED_PER_LANGUAGE}."
                )
        if len(set(ids)) != len(ids):
            duplicates = [item for item, count in Counter(ids).items() if count > 1]
            errors.append(f"Identifiants dupliqués dans le fichier : {duplicates}")

        for family, members in sorted(families.items(), key=lambda item: str(item[0])):
            member_languages = Counter(m.get("language") for m in members)
            if len(members) != EXPECTED_PER_FAMILY:
                errors.append(f"Famille '{family}' : {len(members)} messages au lieu de 3.")
            if set(member_languages) != EXPECTED_LANGUAGES or any(
                member_languages.get(lang, 0) != 1 for lang in EXPECTED_LANGUAGES
            ):
                errors.append(
                    f"Famille '{family}' : traductions/langues incorrectes "
                    f"({dict(member_languages)})."
                )

        if errors:
            report.append("ANOMALIES :")
            report.extend(f"- {error}" for error in errors)
            all_errors.extend(errors)
        else:
            report.append("Contrôles structurels du dataset : OK")
        all_rows.extend(
            {**row, "_audit_dataset": expected_category, "_audit_file": path.as_posix()}
            for row in rows if isinstance(row, dict)
        )
        report.append("")

    report.append("=" * 78)
    report.append("CONTROLES GLOBAUX INTER-DATASETS")
    report.append("=" * 78)
    report.append(f"Total messages chargés : {len(all_rows)} (attendu : 450)")
    report.append(f"Répartition catégories : {dict(sorted(Counter(r['_audit_dataset'] for r in all_rows).items()))}")
    report.append(f"Répartition langues : {dict(sorted(Counter(r.get('language') for r in all_rows).items()))}")

    global_ids = [r.get("id") for r in all_rows]
    duplicate_ids = {k: v for k, v in Counter(global_ids).items() if v > 1}
    report.append(f"Identifiants uniques globalement : {len(set(global_ids))}/{len(global_ids)}")
    if duplicate_ids:
        all_errors.append(f"Identifiants dupliqués entre fichiers : {duplicate_ids}")
        report.append(f"ANOMALIE - IDs dupliqués entre fichiers : {duplicate_ids}")
    else:
        report.append("IDs globaux : OK")

    normalized_contents = defaultdict(list)
    exact_contents = defaultdict(list)
    for row in all_rows:
        content = str(row.get("content", "")).strip()
        normalized_contents[normalize(content)].append(row)
        exact_contents[content].append(row)

    exact_dups = {k: v for k, v in exact_contents.items() if k and len(v) > 1}
    normalized_dups = {
        k: v for k, v in normalized_contents.items()
        if k and len(v) > 1
    }
    report.append(f"Contenus exactement dupliqués : {len(exact_dups)} groupes")
    report.append(f"Contenus dupliqués après normalisation : {len(normalized_dups)} groupes")

    if normalized_dups:
        report.append("")
        report.append("DETAIL DES DOUBLONS DE CONTENU (à examiner, pas automatiquement à supprimer) :")
        for normalized, members in sorted(normalized_dups.items()):
            report.append("- " + " | ".join(
                f"{m.get('id')} [{m['_audit_dataset']}/{m.get('language')}]"
                for m in members
            ))

    families_by_category = defaultdict(set)
    family_categories = defaultdict(set)
    for row in all_rows:
        family = row.get("template_family")
        category = row["_audit_dataset"]
        families_by_category[category].add(family)
        family_categories[family].add(category)

    reused_families = {
        family: sorted(categories)
        for family, categories in family_categories.items()
        if len(categories) > 1
    }
    report.append("")
    report.append(f"Noms de familles réutilisés entre catégories : {len(reused_families)}")
    if reused_families:
        for family, categories in sorted(reused_families.items()):
            report.append(f"- {family} : {', '.join(categories)}")
        report.append("Note : à vérifier selon la convention de nommage ; ce n'est pas forcément une erreur.")
    else:
        report.append("Noms de familles distincts entre catégories : OK")

    report.append("")
    report.append("=" * 78)
    report.append("BILAN")
    report.append("=" * 78)
    if len(all_rows) != 450:
        all_errors.append(f"Total global incorrect : {len(all_rows)} au lieu de 450.")
    if len(set(global_ids)) != len(global_ids):
        pass
    if exact_dups:
        all_errors.append(f"{len(exact_dups)} groupe(s) de contenus exactement dupliqués.")
    if len(all_rows) == 450 and not all_errors:
        report.append("STRUCTURE GLOBALE : CONFORME")
        report.append("Aucune anomalie structurelle détectée par les contrôles automatisés.")
        report.append("Une validation sémantique humaine reste nécessaire avant entraînement.")
    else:
        report.append(f"ANOMALIES À EXAMINER : {len(all_errors)}")
        for error in all_errors:
            report.append(f"- {error}")

    output = Path("simulation/audit_global_v15.txt")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(report) + "\n", encoding="utf-8")

    print("Audit global terminé.")
    print("Messages chargés :", len(all_rows))
    print("Anomalies détectées :", len(all_errors))
    print("Rapport créé :", output.as_posix())
    print("Consulte le rapport avant toute décision d'entraînement.")

if __name__ == "__main__":
    main()


import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC


LABELS = [
    "important_professional",
    "personal",
    "promotional",
    "notification",
    "spam",
]

LANGUAGES = ["fr", "en", "ar"]


def load_dataset(path):
    with open(path, encoding="utf-8") as file:
        rows = json.load(file)

    if not isinstance(rows, list) or not rows:
        raise ValueError("Le dataset est vide ou invalide.")

    required = {
        "content",
        "category",
        "language",
        "template_family",
        "template_group",
    }

    for index, row in enumerate(rows):
        missing = required - row.keys()

        if missing:
            raise ValueError(
                f"Exemple {index} : champs manquants {missing}"
            )

        if not str(row["content"]).strip():
            raise ValueError(f"Exemple {index} : contenu vide")

        if row["category"] not in LABELS:
            raise ValueError(
                f"Catégorie inconnue : {row['category']}"
            )

        if row["language"] not in LANGUAGES:
            raise ValueError(
                f"Langue inconnue : {row['language']}"
            )

        if not str(row["template_family"]).strip():
            raise ValueError(
                f"Exemple {index} : template_family vide"
            )

        if not str(row["template_group"]).strip():
            raise ValueError(
                f"Exemple {index} : template_group vide"
            )

    return rows


def stratified_group_split(rows, seed, test_size=0.20):
    """
    Découpage stratifié par familles sémantiques.

    Toutes les variantes et traductions d'une même famille
    sont affectées au même ensemble.

    La sélection est stratifiée par catégorie et garantit
    la présence de chaque langue dans le test.

    Une famille doit appartenir à une seule catégorie.
    Un template_group doit appartenir à une seule famille.
    """

    if not 0 < test_size < 1:
        raise ValueError(
            "test_size doit être compris entre 0 et 1."
        )

    families_by_category = defaultdict(set)
    family_metadata = {}
    group_metadata = {}
    family_languages = defaultdict(set)

    for row in rows:
        family = row["template_family"]
        group = row["template_group"]
        category = row["category"]
        language = row["language"]

        # Une famille ne peut pas changer de catégorie.
        if family in family_metadata:
            if family_metadata[family] != category:
                raise ValueError(
                    f"La famille {family} appartient à "
                    "plusieurs catégories."
                )
        else:
            family_metadata[family] = category

        # Un groupe doit toujours correspondre à la même famille.
        if group in group_metadata:
            if group_metadata[group] != family:
                raise ValueError(
                    f"Le groupe {group} appartient à "
                    "plusieurs familles."
                )
        else:
            group_metadata[group] = family

        families_by_category[category].add(family)
        family_languages[family].add(language)

    rng = random.Random(seed)
    test_families = set()

    for category in LABELS:
        families = sorted(families_by_category[category])

        if len(families) < 2:
            raise ValueError(
                f"Pas assez de familles pour {category} : "
                f"{len(families)}."
            )

        # Chaque langue doit disposer d'au moins deux familles :
        # une pour le test et une pour l'entraînement.
        for language in LANGUAGES:
            available = [
                family for family in families
                if language in family_languages[family]
            ]

            if len(available) < 2:
                raise ValueError(
                    f"Pas assez de familles pour "
                    f"{language}/{category} : {len(available)}."
                )

        # Mélange déterministe pour départager les familles.
        candidates = families.copy()
        rng.shuffle(candidates)

        # Sélection initiale : couvrir toutes les langues.
        selected = []
        uncovered = set(LANGUAGES)

        while uncovered:
            remaining = [
                family for family in candidates
                if family not in selected
                and family_languages[family] & uncovered
            ]

            if not remaining:
                raise ValueError(
                    f"Impossible de couvrir toutes les langues "
                    f"pour la catégorie {category}."
                )

            best = max(
                remaining,
                key=lambda family: len(
                    family_languages[family] & uncovered
                )
            )

            selected.append(best)
            uncovered -= family_languages[best]

        # Compléter jusqu'au nombre de familles souhaité.
        target_count = max(
            len(selected),
            round(len(families) * test_size)
        )

        if target_count >= len(families):
            target_count = len(families) - 1

        remaining = [
            family for family in candidates
            if family not in selected
        ]

        needed = target_count - len(selected)

        if needed > 0:
            selected.extend(
                rng.sample(remaining, needed)
            )

        test_families.update(selected)

    train_indices = []
    test_indices = []

    for index, row in enumerate(rows):
        if row["template_family"] in test_families:
            test_indices.append(index)
        else:
            train_indices.append(index)

    train_families = {
        rows[i]["template_family"]
        for i in train_indices
    }

    test_families_found = {
        rows[i]["template_family"]
        for i in test_indices
    }

    overlap = train_families & test_families_found

    if overlap:
        raise RuntimeError(
            f"Fuite de familles détectée : {sorted(overlap)}"
        )

    # Vérification supplémentaire des groupes.
    train_groups = {
        rows[i]["template_group"]
        for i in train_indices
    }

    test_groups = {
        rows[i]["template_group"]
        for i in test_indices
    }

    group_overlap = train_groups & test_groups

    if group_overlap:
        raise RuntimeError(
            f"Fuite de groupes détectée : "
            f"{sorted(group_overlap)}"
        )

    # Chaque combinaison langue/catégorie doit être présente
    # dans les deux ensembles.
    for language in LANGUAGES:
        for category in LABELS:
            train_count = sum(
                1 for i in train_indices
                if rows[i]["language"] == language
                and rows[i]["category"] == category
            )

            test_count = sum(
                1 for i in test_indices
                if rows[i]["language"] == language
                and rows[i]["category"] == category
            )

            if train_count == 0 or test_count == 0:
                raise ValueError(
                    f"Distribution insuffisante pour "
                    f"{language}/{category} : "
                    f"train={train_count}, test={test_count}"
                )

    return train_indices, test_indices


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        default="simulation/synthetic_messages.json"
    )

    parser.add_argument(
        "--output",
        default="ai/models/classifier.joblib"
    )

    parser.add_argument(
        "--evaluation-dir",
        default="ai/evaluation"
    )

    parser.add_argument("--seed", type=int, default=42)

    args = parser.parse_args()

    rows = load_dataset(args.input)

    train_idx, test_idx = stratified_group_split(
        rows,
        args.seed,
        test_size=0.20
    )

    X_train = [
        rows[i]["content"]
        for i in train_idx
    ]

    y_train = [
        rows[i]["category"]
        for i in train_idx
    ]

    test_rows = [
        rows[i]
        for i in test_idx
    ]

    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=50000,
                sublinear_tf=True,
                strip_accents=None,
            )
        ),
        (
            "svm",
            LinearSVC(
                class_weight="balanced",
                random_state=args.seed,
            )
        )
    ])

    model.fit(X_train, y_train)

    output_path = Path(args.output)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(model, output_path)

    evaluation_dir = Path(args.evaluation_dir)
    evaluation_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    test_path = evaluation_dir / "holdout_test.json"

    with test_path.open("w", encoding="utf-8") as file:
        json.dump(
            test_rows,
            file,
            ensure_ascii=False,
            indent=2
        )

    train_base_groups = {
        rows[i]["template_group"]
        for i in train_idx
    }

    test_base_groups = {
        rows[i]["template_group"]
        for i in test_idx
    }

    train_families = {
        rows[i]["template_family"]
        for i in train_idx
    }

    test_families = {
        rows[i]["template_family"]
        for i in test_idx
    }

    metadata = {
        "model": str(output_path),
        "dataset": args.input,
        "algorithm": "TF-IDF + LinearSVC",
        "random_seed": args.seed,
        "test_size": 0.20,
        "split_strategy": (
            "stratified_global_group_by_template_family"
        ),
        "train_examples": len(train_idx),
        "test_examples": len(test_idx),
        "train_base_groups": len(train_base_groups),
        "test_base_groups": len(test_base_groups),
        "base_group_overlap": len(
            train_base_groups & test_base_groups
        ),
        "train_families": len(train_families),
        "test_families": len(test_families),
        "family_overlap": len(
            train_families & test_families
        ),
        "test_distribution": {
            language: {
                category: sum(
                    1 for row in test_rows
                    if row["language"] == language
                    and row["category"] == category
                )
                for category in LABELS
            }
            for language in LANGUAGES
        },
        "data_type": "synthetic",
        "warning": (
            "Résultats non représentatifs des e-mails réels. "
            "Évaluation sur des familles synthétiques séparées."
        ),
    }

    metadata_path = (
        evaluation_dir / "training_metadata.json"
    )

    with metadata_path.open("w", encoding="utf-8") as file:
        json.dump(
            metadata,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\n===== ENTRAÎNEMENT TERMINÉ =====")
    print(f"Exemples entraînement : {len(train_idx)}")
    print(f"Exemples test : {len(test_idx)}")

    print(
        f"Familles entraînement : {len(train_families)}"
    )
    print(
        f"Familles test : {len(test_families)}"
    )

    print(
        "Chevauchement des familles :",
        metadata["family_overlap"]
    )

    print(
        "Chevauchement des groupes :",
        metadata["base_group_overlap"]
    )

    print("\n===== DISTRIBUTION DU TEST =====")

    for language in LANGUAGES:
        print(f"\n{language.upper()}")

        for category in LABELS:
            count = metadata["test_distribution"][
                language
            ][category]

            print(f"  {category}: {count}")

    print(f"\nModèle sauvegardé : {output_path}")
    print(f"Jeu de test : {test_path}")
    print(f"Métadonnées : {metadata_path}")


if __name__ == "__main__":
    main()

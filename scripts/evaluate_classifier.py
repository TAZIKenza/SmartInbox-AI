
import argparse
import json
from collections import Counter
from pathlib import Path

import joblib
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)


LABELS = [
    "important_professional",
    "personal",
    "promotional",
    "notification",
    "spam",
]


def load_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def get_decision_scores(model, texts):
    """
    LinearSVC retourne des marges de décision, pas des probabilités.
    On conserve donc les scores sans les interpréter comme confiance.
    """
    if hasattr(model, "decision_function"):
        scores = model.decision_function(texts)

        if len(scores.shape) == 1:
            return [
                {"decision_margin": round(float(score), 6)}
                for score in scores
            ]

        return [
            {
                label: round(float(score), 6)
                for label, score in zip(model.classes_, row)
            }
            for row in scores
        ]

    return [None] * len(texts)


def evaluate(model, rows):
    y_true = [row["category"] for row in rows]
    texts = [row["content"] for row in rows]
    y_pred = model.predict(texts)

    decision_scores = get_decision_scores(model, texts)

    results = {
        "examples": len(rows),
        "accuracy": round(
            float(accuracy_score(y_true, y_pred)), 4
        ),
        "f1_macro": round(
            float(f1_score(
                y_true,
                y_pred,
                labels=LABELS,
                average="macro",
                zero_division=0,
            )), 4
        ),
        "classification_report": classification_report(
            y_true,
            y_pred,
            labels=LABELS,
            output_dict=True,
            zero_division=0,
        ),
        "confusion_matrix": confusion_matrix(
            y_true,
            y_pred,
            labels=LABELS,
        ).tolist(),
        "labels": LABELS,
    }

    # Résultats par langue
    language_results = {}

    for language in sorted(
        set(row.get("language", "unknown") for row in rows)
    ):
        indices = [
            i for i, row in enumerate(rows)
            if row.get("language", "unknown") == language
        ]

        true_lang = [y_true[i] for i in indices]
        pred_lang = [y_pred[i] for i in indices]

        language_results[language] = {
            "examples": len(indices),
            "accuracy": round(
                float(accuracy_score(true_lang, pred_lang)), 4
            ),
            "f1_macro": round(
                float(f1_score(
                    true_lang,
                    pred_lang,
                    labels=LABELS,
                    average="macro",
                    zero_division=0,
                )), 4
            ),
            "classification_report": classification_report(
                true_lang,
                pred_lang,
                labels=LABELS,
                output_dict=True,
                zero_division=0,
            ),
        }

    results["by_language"] = language_results

    # Extraction des erreurs individuelles
    errors = []

    for i, (row, true_label, predicted_label) in enumerate(
        zip(rows, y_true, y_pred)
    ):
        if true_label != predicted_label:
            errors.append({
                "index": i,
                "language": row.get("language", "unknown"),
                "content": row["content"],
                "true_category": true_label,
                "predicted_category": predicted_label,
                "decision_scores": decision_scores[i],
                "template_family": row.get("template_family"),
                "template_group": row.get("template_group"),
            })

    # Comptage des erreurs par confusion
    confusion_counts = Counter(
        (error["true_category"], error["predicted_category"])
        for error in errors
    )

    error_summary = [
        {
            "true_category": true_label,
            "predicted_category": predicted_label,
            "count": count,
        }
        for (true_label, predicted_label), count
        in confusion_counts.most_common()
    ]

    results["errors"] = {
        "total": len(errors),
        "by_confusion": error_summary,
    }

    return results, errors


def main():
    parser = argparse.ArgumentParser(
        description="Évaluation du classifieur SmartInbox AI"
    )

    parser.add_argument(
        "--input",
        default="ai/evaluation/holdout_test.json",
    )

    parser.add_argument(
        "--model",
        default="ai/models/classifier.joblib",
    )

    parser.add_argument(
        "--output",
        default="ai/evaluation/evaluation_results.json",
    )

    parser.add_argument(
        "--errors-output",
        default="ai/evaluation/misclassified_examples.json",
    )

    args = parser.parse_args()

    rows = load_json(args.input)
    model = joblib.load(args.model)

    if not rows:
        raise ValueError("Le jeu de test est vide.")

    for row in rows:
        if "content" not in row or "category" not in row:
            raise ValueError(
                "Un exemple ne contient pas content/category."
            )

        if row["category"] not in LABELS:
            raise ValueError(
                f"Catégorie inconnue : {row['category']}"
            )

    results, errors = evaluate(model, rows)

    print("\n========== ÉVALUATION SMARTINBOX AI ==========")
    print(f"Nombre d'exemples : {results['examples']}")
    print(f"Accuracy          : {results['accuracy']:.4f}")
    print(f"F1 macro          : {results['f1_macro']:.4f}")

    print("\n========== RAPPORT PAR CATÉGORIE ==========")

    print(classification_report(
        [row["category"] for row in rows],
        model.predict([row["content"] for row in rows]),
        labels=LABELS,
        target_names=LABELS,
        digits=4,
        zero_division=0,
    ))

    print("\n========== MATRICE DE CONFUSION ==========")

    for index, label in enumerate(LABELS):
        print(f"{index}: {label}")

    for matrix_row in results["confusion_matrix"]:
        print(matrix_row)

    print("\n========== RÉSULTATS PAR LANGUE ==========")

    for language, metrics in results["by_language"].items():
        print(
            f"{language}: "
            f"{metrics['examples']} exemples | "
            f"Accuracy={metrics['accuracy']:.4f} | "
            f"F1 macro={metrics['f1_macro']:.4f}"
        )

    print("\n========== ANALYSE DES ERREURS ==========")
    print(f"Total des erreurs : {len(errors)}")

    for item in results["errors"]["by_confusion"]:
        print(
            f"{item['true_category']} -> "
            f"{item['predicted_category']} : "
            f"{item['count']}"
        )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(results, file, ensure_ascii=False, indent=2)

    errors_path = Path(args.errors_output)
    errors_path.parent.mkdir(parents=True, exist_ok=True)

    with errors_path.open("w", encoding="utf-8") as file:
        json.dump(errors, file, ensure_ascii=False, indent=2)

    print(f"\nRésultats enregistrés : {output_path}")
    print(f"Erreurs enregistrées  : {errors_path}")

    print(
        "\nAttention : évaluation sur un corpus synthétique, "
        "pas une mesure de performance sur des messages réels."
    )


if __name__ == "__main__":
    main()

# Protocole d'évaluation

## Classification
Comparer règles, TF-IDF + LinearSVC et XLM-RoBERTa sur exactement le même jeu indépendant. Rapporter précision, rappel, F1 macro, accuracy et matrice de confusion.

## Urgence et sentiment
Rapporter F1 macro et résultats par langue. Ajouter les cas mixtes et darija dans une analyse séparée.

## Résumé, extraction et réponses
Évaluation humaine à l'aide d'une grille 1–5 : fidélité, complétude, lisibilité, absence d'hallucination. Pour l'extraction, calculer précision/rappel/F1 des tâches et échéances.

## Performance
Mesurer p50/p95, temps par phase et mémoire. Le benchmark Ollama doit être exécuté sur la machine cible. Ne pas inscrire de score avant mesure.

## Limites
Le corpus synthétique peut favoriser les modèles par répétition des gabarits. Le jeu manuel est limité. La performance sur les messages réels, la darija et le code-switching reste à démontrer.

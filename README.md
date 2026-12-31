# SmartInbox AI

Assistant de boîte de réception multilingue (français, anglais, arabe). Il classe des messages, estime leur urgence, les résume, en extrait les tâches et prépare des brouillons de réponse.

Il s'agit d'un prototype académique en environnement simulé : l'application ne lit aucune vraie messagerie et n'envoie aucun message.

## Fonctionnalités

- Inscription et connexion.
- Import de messages CSV ou JSON, messages de démonstration (inspirés de Gmail, WhatsApp et Telegram).
- Classification en cinq catégories : `important_professional`, `personal`, `promotional`, `notification`, `spam`.
- Niveau d'urgence et sentiment.
- Résumé des messages.
- Extraction des tâches et des échéances.
- Brouillons de réponse selon l'intention choisie : accepter, refuser ou demander une précision.
- Historique des analyses.

## Architecture

| Composant | Technologie |
|---|---|
| Interface | React, Vite, Nginx |
| API | FastAPI |
| Base de données | PostgreSQL |
| Modèle de langage local | Ollama, `qwen2.5:1.5b-instruct` |
| Classification | TF-IDF et LinearSVC (modèle V16) |
| Exécution | Docker Compose |

## Choix techniques

Un petit modèle de langage local peut se tromper. Les règles suivantes limitent les erreurs observées pendant les tests.

| Problème observé | Solution |
|---|---|
| Une date est traduite par le modèle et l'échéance est perdue | Les dates françaises sont lues par Python dans le message original |
| Deux actions sont fusionnées en une tâche | Consigne « une action par tâche » ; aucune échéance si la description couvre plusieurs phrases |
| Le résumé d'un message court invente des informations | Jusqu'à 30 mots, le message original est affiché sans appel au modèle |
| Le modèle refuse d'écrire une réponse ou décide à la place de l'utilisateur | L'utilisateur choisit son intention, la réponse est une phrase fixe |
| Une tâche arabe est traduite avec une heure fausse | Le texte original est affiché si la description est traduite ou contient un nombre absent du message |
| Un spam est marqué urgent | L'urgence d'un spam est toujours `low` |

## Démarrage

1. Copier `.env.example` vers `.env` et remplacer les secrets.
2. Mettre `CLASSIFIER_BACKEND=svm` dans `.env` et placer le modèle dans `ai/models/classifier_v16.joblib`. Les modèles ne sont pas versionnés dans Git. Avec `CLASSIFIER_BACKEND=rules`, la classification se fait par mots-clés, sans modèle.
3. Lancer `docker compose up -d --build`. Au premier lancement, le modèle Ollama est téléchargé.
4. Ouvrir `http://localhost`, créer un compte, puis charger la démonstration.

Documentation de l'API : `http://localhost/api/docs`

## Tests

Depuis PowerShell, à la racine du projet :

```powershell
docker compose run --rm --no-deps -v "${PWD}/backend/app:/app/app:ro" -v "${PWD}/backend/tests:/app/tests:ro" -v "${PWD}/ai:/app/ai:ro" backend python -m pytest -q tests
```

Les réponses d'Ollama sont simulées dans les tests automatiques de l'extraction et du résumé.

## Évaluation de la classification

Le modèle V16 obtient 96,67 % d'exactitude sur un jeu de test indépendant mais **synthétique**. Ce score ne mesure pas la performance sur de vrais messages. La confiance n'est pas affichée, car LinearSVC n'est pas calibré.

## Limites connues

- Les échéances sont lues de façon fiable surtout pour les formules françaises simples : jour de la semaine, « demain », « dans N jours, semaines ou mois ».
- Les dates comme « après-demain », « avant vendredi » ou « le 15 janvier » ne sont pas prises en charge, ni les échéances en arabe. Une partie des dates anglaises n'est pas reconnue.
- Le fuseau horaire n'est pas géré : l'heure écrite dans le message est enregistrée telle quelle en UTC.
- L'urgence et le sentiment reposent sur des méthodes simples à base de mots.
- Les résumés de messages longs n'ont pas été évalués et peuvent contenir des inventions.
- Une faute de frappe peut changer le sens compris par le modèle.
- Les réponses proposées sont uniquement en français.
- La darija n'a pas été évaluée.
- Le tableau de bord reste basique.
- Les traitements en arrière-plan ne sont pas durables : après un redémarrage, ils doivent être relancés.
- Restent à traiter avant tout déploiement : protection CSRF, limitation des requêtes, tests avec plusieurs utilisateurs, HTTPS.

## Arborescence

- `backend/` : API, base de données, migrations et tests
- `frontend/` : application React
- `ai/` : classification, urgence, sentiment et consignes
- `simulation/` : corpus synthétique et messages de démonstration
- `scripts/` : entraînement, évaluation et mesure de vitesse
- `docs/` : architecture, sécurité, évaluation et diagrammes
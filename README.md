# SmartInbox AI

Assistant intelligent de boîte de réception multilingue (français, anglais, arabe).
Prototype académique avancé basé sur la spécification technique v2.0.

## Fonctionnalités
- Authentification par cookie JWT et hachage Argon2id.
- Import CSV/JSON, messages de démonstration, boîte de réception et historique.
- Classification 5 catégories (baseline règles ou TF-IDF + LinearSVC), urgence et sentiment.
- Résumé, extraction structurée et brouillons de réponse via Ollama local.
- Traitements de deuxième phase en arrière-plan, tâches et feedback.
- Frontend React/Vite, PostgreSQL, Alembic et Docker Compose.
- Scripts de génération de corpus, entraînement, évaluation et benchmark.

> Important : cette archive est une base de développement avancée, pas une livraison déjà validée en production. Les modèles entraînés et les scores ne sont pas préfabriqués ni inventés.
> Le classifieur TF-IDF/SVM doit être entraîné sur le corpus généré ou des données publiques
> autorisées. XLM-RoBERTa est fourni comme pipeline/notebook de fine-tuning optionnel.
> Les métriques du rapport doivent provenir de vos exécutions réelles.

## Démarrage rapide
1. Copier `.env.example` vers `.env` et adapter les secrets.
2. `docker compose up --build`
3. Ouvrir `http://localhost` puis créer un compte.
4. Charger les messages de démonstration depuis l'interface.

Swagger : `http://localhost/api/docs`

## Développement local
Backend :
```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate
# Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Frontend :
```bash
cd frontend
npm install
npm run dev
```
PostgreSQL et Ollama doivent être disponibles séparément. Pour le développement, renseigner
`DATABASE_URL` et `OLLAMA_BASE_URL` dans `backend/.env` ou les variables d'environnement.

## Corpus et modèles
```bash
python simulation/generate_messages.py --output simulation/synthetic_messages.json --count 1500
python scripts/train_classifier.py --input simulation/synthetic_messages.json
python scripts/evaluate_classifier.py --input simulation/independent_test.json
```
Le générateur marque les familles de gabarits. Pour une évaluation honnête, conserver les familles
du jeu de test manuel hors entraînement et ne pas réutiliser les mêmes familles dans les splits.
Consulter `docs/datasets.md` et `docs/evaluation.md`.

## Sécurité
- Modifier `JWT_SECRET` avant tout déploiement.
- En production, activer HTTPS et `COOKIE_SECURE=true`.
- Le frontend et l'API sont servis sur la même origine via Nginx.
- Les messages ne sont jamais envoyés à un service tiers ; Ollama doit rester local.
- Ne pas committer `.env`, données personnelles ou artefacts de modèles.

## Arborescence
- `backend/` API, ORM, migrations et tests
- `frontend/` application React
- `ai/` moteur IA et entraînement
- `simulation/` corpus synthétique et démonstration
- `scripts/` entraînement, évaluation, benchmark et export
- `docs/` architecture, sécurité, évaluation et livrables

## Limites connues
FastAPI BackgroundTasks n'est pas une file durable. Les travaux interrompus au redémarrage sont
marqués en échec et doivent être relancés manuellement. Le corpus synthétique ne remplace pas
une validation sur des messages réels autorisés. La qualité arabe/darija doit être évaluée séparément.


## État de complétude à connaître
Cette version fournit une base intégrée et extensible. Avant une soutenance, il reste à compléter
et vérifier sur votre environnement : persistance complète des feedbacks, modification/validation
des brouillons, statistiques dashboard détaillées, relance durable des traitements, CSRF/rate
limiting, migration de schéma de production, modèle de sentiment pré-entraîné, fine-tuning XLM-R,
tests d'intégration multi-utilisateurs et exécution complète du parcours Docker. Ces points sont
explicitement listés pour éviter de présenter comme terminées des fonctionnalités non vérifiées.

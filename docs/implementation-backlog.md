# Backlog de finalisation avant soutenance

## P0 – Bloquants fonctionnels
- Ajouter la table Feedback et sa migration ; persister les corrections, notes et commentaires.
- Ajouter PATCH de réponse : modifier `edited_text` et passer à `validated` après action explicite.
- Ajouter endpoint de statistiques dashboard (totaux, non lus, urgents, plateformes, catégories, sentiments).
- Déclencher réellement l'enrichissement LLM après import/demo et fournir une relance d'analyse.
- Ajouter les contrôles de propriété sur toutes les ressources, y compris tâches et brouillons.
- Tester le démarrage complet via Docker Compose sur une machine propre.

## P1 – Qualité IA
- Remplacer la baseline lexicale de sentiment par un modèle multilingue retenu après benchmark.
- Construire le split 70/15/15 par `template_family` sans fuite de gabarits.
- Constituer un jeu de test manuel indépendant et rapporter les scores réellement observés.
- Ajouter notebook et script de fine-tuning XLM-R sur Colab ; sauvegarder tokenizer, modèle et configuration.
- Ajouter extraction avec validation stricte des types, dates et catégories de tâches.

## P2 – Sécurité et exploitation
- Vérification Origin/CSRF sur toutes les mutations.
- Rate limiting login/register/génération, idéalement au reverse proxy.
- Limites de débit et taille pour chaque route d'import.
- Suppression complète du compte et données associées ; export anonymisé avec consentement.
- Tests d'isolation entre deux comptes, expiration cookie, prompt injection et audit dépendances.

## P3 – Livrables
- Générer les diagrammes UML finaux depuis le schéma effectivement implémenté.
- Captures d'écran du produit réel, vidéo de démonstration, rapport avec métriques réelles.
- Compléter la documentation API, guide d'installation Windows et procédure de dépannage Ollama.

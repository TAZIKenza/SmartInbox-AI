# Sécurité – checklist de livraison

- [ ] Remplacer `JWT_SECRET`, activer HTTPS et `COOKIE_SECURE=true`.
- [ ] Ajouter une vérification stricte de l'en-tête Origin sur toutes les mutations (CSRF).
- [ ] Ajouter rate limiting distribué ou Nginx pour login, inscription et génération.
- [ ] Vérifier systématiquement le propriétaire de chaque ressource avant lecture/modification/suppression.
- [ ] Ne jamais journaliser le contenu des messages, cookies ou secrets.
- [ ] Limiter taille, type et nombre de lignes importées.
- [ ] Garder `.env` hors Git.
- [ ] Auditer les dépendances Python et npm avant livraison.
- [ ] Tester l'isolation entre deux comptes.

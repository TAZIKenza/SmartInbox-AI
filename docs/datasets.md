# Données et licences

Le générateur `simulation/generate_messages.py` crée des exemples synthétiques annotés (catégorie, langue, urgence, sentiment, famille de gabarit). Il sert à valider le pipeline et à entraîner une baseline pédagogique, pas à prouver une performance réelle.

Pour les datasets externes :
- Vérifier la licence, la provenance et les conditions de redistribution.
- Documenter le nombre d'exemples, les langues, les classes et les biais.
- Anonymiser les données et ne jamais intégrer des messages personnels sans autorisation.
- Conserver un jeu de test manuel indépendant, jamais utilisé pour l'entraînement.

Datasets publics candidats à examiner : corpus spam e-mail, sentiment multilingue et corpus de classification de messages. Les noms et licences exacts doivent être consignés après vérification par le binôme.

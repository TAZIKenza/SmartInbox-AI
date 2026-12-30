# Séquence d'analyse

```mermaid
sequenceDiagram
 participant U as Utilisateur
 participant API as FastAPI
 participant DB as PostgreSQL
 participant ML as Moteur ML
 participant LLM as Ollama
 U->>API: POST /analysis/{message_id}
 API->>DB: Vérifier propriétaire et charger message
 API->>ML: Classification + urgence
 ML-->>API: Résultats synchrones
 API->>DB: Enregistrer core_done
 API-->>U: Statut core_done
 API->>LLM: Résumé et extraction en arrière-plan
 LLM-->>API: Résultats structurés
 API->>DB: Enregistrer tâches et completed
 U->>API: GET /analysis/{message_id}
 API-->>U: Dernier statut et résultats
```

# Architecture technique

```mermaid
flowchart TD
 Browser --> Nginx
 Nginx --> React
 Nginx --> FastAPI
 FastAPI --> PostgreSQL
 FastAPI --> AI[smartinbox_ai in-process]
 AI --> ML[TF-IDF/SVM ou règles baseline]
 AI --> Ollama
```

Le moteur IA est une bibliothèque Python importée par FastAPI. Ollama est le seul service d'inférence externe au processus backend.

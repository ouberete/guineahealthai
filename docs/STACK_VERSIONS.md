# Versions du stack

Dernière mise à jour : 14 décembre 2026. Les versions Python sont épinglées dans `backend/requirements.txt`.

## Backend

| Composant | Version configurée | Rôle |
|---|---:|---|
| Python | 3.14 | Runtime |
| Django | 6.1.4 | Framework |
| Django REST Framework | 3.18.3 | API |
| django-cors-headers | 4.9.0 | CORS |
| Psycopg | 3.3.10 | Driver PostgreSQL |
| pgvector Python | 0.5.1 | Intégration vectorielle |
| python-decouple | 3.8 | Configuration et variables d'environnement |
| HTTPX | 0.29.0 | API Ollama |
| pypdf | 7.3.1 | Extraction PDF |

## Infrastructure locale

| Composant | Image / version locale | Décision |
|---|---|---|
| PostgreSQL + pgvector | `pgvector/pgvector:pg18` | Réutiliser l'image déjà téléchargée |
| pgAdmin | `dpage/pgadmin4:latest` présent localement | Outil d'administration facultatif, hors démarrage par défaut |
| Redis | `redis:7-alpine` présent localement | Ne pas démarrer avant d'avoir un besoin de cache ou de tâches asynchrones |
| Ollama | Installé sur macOS | Garder hors Docker sur le Mac de développement |

Le tag `pg18` identifie la famille PostgreSQL 18 ; il ne garantit pas à lui seul une version précise de l'extension pgvector. Vérifier celle-ci dans le conteneur avec `SELECT extversion FROM pg_extension WHERE extname = 'vector';`.

## Modèles Ollama déjà présents

- `bge-m3:latest` : embeddings RAG.
- `medgemma2:e4b` : modèle candidat de génération, expérimental.
- `qwen3.5:4b` : tâches générales/reformulation, sans rôle d'autorité médicale.

Les autres modèles installés ne sont pas nécessaires au premier pipeline. Avec 16 Go de mémoire unifiée, éviter de charger plusieurs grands modèles simultanément.

## Frontend prévu

Angular sera initialisé séparément. La version Angular, Node.js et TypeScript sera figée ensemble selon la matrice de compatibilité officielle au moment de l'installation.

## Politique

Ne pas utiliser automatiquement les tags `latest` en production. Avant toute montée de version : vérifier compatibilité, notes de version, sécurité, migrations et tests CI. Le stack n'est considéré validé qu'après exécution effective des tests.

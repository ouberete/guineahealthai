# Guinea Health AI

Assistant numérique d'information, de prévention et d'orientation en santé pour le grand public en Guinée.

> **Avertissement :** prototype logiciel. Il ne fournit pas de diagnostic, ne prescrit pas de traitement et ne remplace pas un professionnel de santé. Aucun lancement public sans validation clinique, juridique/réglementaire et sécurité adaptée au contexte guinéen.

## Stack

Versions vérifiées le 14 décembre 2026 : Python 3.14, Django 6.1.4, Django REST Framework 3.18.3, PostgreSQL 19, pgvector 1.0.0, Psycopg 3.3.10, Ollama 0.40.22. Les dépendances Python directes sont épinglées dans `backend/requirements.txt`.

Le frontend Angular n'est pas encore initialisé. La matrice des versions et les décisions techniques sont décrites dans [Stack versions](docs/STACK_VERSIONS.md).

## Fonctionnalités en place

- Socle Django REST Framework et PostgreSQL/pgvector.
- Gestion des sources avec statut de validation.
- API publique limitée aux métadonnées des sources approuvées.
- Découpage des documents en passages.
- Embeddings via Ollama et BGE-M3.
- Indexation vectorielle et recherche par similarité.
- Génération RAG candidate avec MedGemma 2 E4B, non validée cliniquement.

## Démarrage local

Prérequis : Docker avec Compose et Ollama installé sur macOS.

1. Copier `.env.example` vers `.env`.
2. Installer les modèles configurés dans Ollama.
3. Lancer : `docker compose up --build`.
4. Vérifier : `http://localhost:8000/api/health/`.
5. Après création de sources approuvées et ajout de leur texte, indexer : `docker compose exec backend python manage.py index_approved_sources`.

Ollama reste installé sur l'hôte macOS ; depuis le conteneur, l'URL de développement est `http://host.docker.internal:11434`.

## Documentation

- [Périmètre produit](docs/PRODUCT_SCOPE.md)
- [Architecture technique](docs/TECHNICAL_ARCHITECTURE.md)
- [Versions du stack](docs/STACK_VERSIONS.md)
- [Feuille de route](docs/ROADMAP.md)
- [Sécurité](SECURITY.md)

## État

Prototype en construction. Le frontend, l'authentification/les rôles médicaux, l'audit complet, l'ingestion documentaire sécurisée, les tests de bout en bout et l'évaluation clinique restent à réaliser. Les migrations et tests ne sont pas déclarés validés tant qu'ils n'ont pas été exécutés dans la CI.

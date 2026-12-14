# Guinea Health AI

Assistant numérique d'information, de prévention et d'orientation en santé pour le grand public en Guinée.

> **Avertissement :** prototype logiciel. Il ne fournit pas de diagnostic, ne prescrit pas de traitement et ne remplace pas un professionnel de santé. Aucun lancement public sans validation clinique, juridique/réglementaire et sécurité adaptée au contexte guinéen.

## Stack

Environnement local vérifié le 14 décembre 2026 : Python 3.14, Django 6.1.4, Django REST Framework 3.18.3, PostgreSQL 18.6, extension pgvector 0.8.7, Psycopg 3.3.10, intégration Python pgvector 0.5.1 et Ollama 0.40.22. L'image Docker utilise le tag `pgvector/pgvector:pg18` ; les versions réellement embarquées doivent être revérifiées après mise à jour de l'image. Les dépendances Python directes sont épinglées dans `backend/requirements.txt`.

Le frontend Angular n'est pas encore initialisé. La matrice des versions et les décisions techniques sont décrites dans [Stack versions](docs/STACK_VERSIONS.md).

## Fonctionnalités en place

- Socle Django REST Framework et PostgreSQL/pgvector.
- Gestion des sources avec workflow initial de revue et permission de validation médicale.
- Import contrôlé de PDF en brouillon, extraction textuelle, conservation du fichier original et empreinte SHA-256.
- Journal applicatif des transitions de statut.
- API publique limitée aux métadonnées des sources approuvées.
- API expérimentale `POST /api/ask/` avec limitation de fréquence et refus si les sources sont insuffisantes.
- Découpage des documents en passages.
- Embeddings via Ollama et BGE-M3.
- Indexation vectorielle et recherche par similarité.
- Génération RAG candidate avec MedGemma 2 E4B, non validée cliniquement.

## Démarrage local

Prérequis : Docker avec Compose et Ollama installé sur macOS.

1. Copier `.env.example` vers `.env` et définir des secrets locaux uniques.
2. Installer les modèles configurés dans Ollama.
3. Lancer : `docker-compose up --build`.
4. Vérifier : `http://localhost:8008/api/health/`.
5. Placer les PDF à importer dans `./imports/`, puis utiliser `import_source_pdf` (voir `docs/SOURCE_GOVERNANCE.md`). Les documents arrivent en brouillon.
6. Gérer les documents dans Django Admin. Seuls les documents approuvés et contenant du texte peuvent être indexés.
7. Indexer : `docker-compose exec backend python manage.py index_approved_sources`.

Ollama reste installé sur l'hôte macOS ; depuis le conteneur, l'URL de développement est `http://host.docker.internal:11434`. Les ports PostgreSQL et Django sont liés à `127.0.0.1` en local.

## Gouvernance des sources

Voir [Gouvernance des sources médicales](docs/SOURCE_GOVERNANCE.md) pour le cycle de revue, la configuration du groupe « Validateurs médicaux » et les limites connues. L'approbation technique ne remplace jamais une validation clinique qualifiée.

## Documentation

- [Périmètre produit](docs/PRODUCT_SCOPE.md)
- [Architecture technique](docs/TECHNICAL_ARCHITECTURE.md)
- [Versions du stack](docs/STACK_VERSIONS.md)
- [Feuille de route](docs/ROADMAP.md)
- [Sécurité](SECURITY.md)

## État

Prototype en construction. L'import PDF automatisé, le versionnement documentaire complet, le frontend, l'audit de sécurité centralisé, les tests de bout en bout et l'évaluation clinique restent à réaliser. La CI doit être exécutée sur les derniers changements avant de considérer cette évolution comme validée. Aucun pilote public sans validation clinique, juridique/réglementaire et sécurité.

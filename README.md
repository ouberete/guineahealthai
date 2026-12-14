# Guinea Health AI

Assistant numérique d'information, de prévention et d'orientation en santé pour le grand public en Guinée.

> **Avertissement :** ce projet est un prototype logiciel. Il ne fournit pas de diagnostic, ne prescrit pas de traitement et ne remplace pas un professionnel de santé. Aucun lancement public ne doit avoir lieu sans validation clinique, juridique/réglementaire et sécurité adaptée au contexte guinéen.

## Objectifs du MVP
- Réponses d'information générale en français, fondées sur des sources documentaires approuvées.
- Affichage des références et de leurs dates de révision.
- Orientation prudente vers une prise en charge professionnelle lorsque nécessaire.
- Gestion contrôlée du corpus documentaire.

## Architecture cible
- Frontend : Angular.
- Backend : Django + Django REST Framework.
- Base de données : PostgreSQL + pgvector.
- Modèles locaux en développement : Ollama.
- RAG : recherche dans les documents approuvés, puis génération d'une réponse sourcée.

## Démarrage (socle API et base)
Prérequis : Docker Desktop ou Docker Engine avec Docker Compose.

1. Copier `.env.example` vers `.env`.
2. Lancer : `docker compose up --build`.
3. Vérifier : `http://localhost:8000/api/health/`.

Le frontend Angular et l'intégration RAG seront ajoutés dans les phases suivantes. Ollama reste installé sur l'hôte macOS ; depuis un conteneur, utiliser `http://host.docker.internal:11434` en développement.

## Documentation
- [Périmètre produit et garde-fous](docs/PRODUCT_SCOPE.md)
- [Architecture technique](docs/TECHNICAL_ARCHITECTURE.md)
- [Feuille de route](docs/ROADMAP.md)
- [Sécurité](SECURITY.md)

## État du projet
Prototype en construction. Les tests, migrations et configurations doivent être vérifiés dans un environnement de développement avant toute utilisation réelle.

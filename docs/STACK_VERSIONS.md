# Versions du stack

Dernière vérification : **14 décembre 2026**.

Le dépôt utilise des versions exactes pour les dépendances Python directes afin de rendre les installations reproductibles. Les versions transitives doivent être figées dans un fichier de lock après résolution et tests CI.

## Stack actuellement configuré

| Composant | Version configurée | Rôle |
|---|---:|---|
| Python | 3.14 | Runtime backend |
| Django | 6.1.4 | Framework backend |
| Django REST Framework | 3.18.3 | API REST |
| django-cors-headers | 4.9.0 | CORS |
| Psycopg | 3.3.10 | Driver PostgreSQL |
| pgvector (client Python) | 0.5.1 | Types et opérations vectorielles Django |
| PostgreSQL | 19 | Base de données |
| pgvector (extension serveur) | 1.0.0 | Recherche vectorielle SQL |
| httpx | 0.29.0 | Appels HTTP vers Ollama |
| pypdf | 7.3.1 | Extraction de texte PDF |
| Ollama | 0.40.22 | Runtime local de modèles, à mettre à jour sur la machine hôte |

## Frontend prévu

Le frontend Angular n'est pas encore présent dans le dépôt. La cible de démarrage est Angular 22.x, avec une version Node.js compatible indiquée par la matrice officielle Angular au moment de l'initialisation. TypeScript doit respecter la plage de compatibilité de la version Angular retenue. Les versions exactes seront inscrites dans `package.json` et le lockfile au moment de créer l'application.

## Modèles locaux prévus

Les modèles sont gérés par Ollama et ne sont pas des dépendances Python :

- Embeddings : `bge-m3:latest` (dimension vectorielle à confirmer par un test du modèle installé avant migration définitive).
- Génération candidate : `medgemma2:e4b`.
- Le modèle de génération reste un composant expérimental. Il ne constitue ni une source médicale ni un dispositif médical validé.

## Choix d'architecture

Le pipeline RAG est construit directement avec l'API Ollama, Django, httpx et pgvector. LangChain et LlamaIndex ne sont pas ajoutés par défaut : ils ne sont pas nécessaires pour le premier pipeline contrôlé et augmenteraient le nombre de dépendances. Ils pourront être évalués si une fonctionnalité précise le justifie.

## Politique de mise à jour

1. Vérifier la version stable et sa compatibilité Python/Django/PostgreSQL.
2. Lire les notes de version et avis de sécurité.
3. Mettre à jour les versions exactes.
4. Exécuter les tests, migrations et contrôles CI.
5. Mettre à jour ce document et le lockfile.
6. Ne jamais utiliser automatiquement `latest` pour les images de production.

Les versions les plus récentes ne sont pas automatiquement les plus sûres pour un déploiement médical. Toute mise à jour doit être testée avant intégration.

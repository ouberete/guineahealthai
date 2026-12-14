# Architecture technique — MVP

## Vue d'ensemble

```text
Navigateur
   |
   v
Angular (à créer)
   |
   v
Django REST Framework
   |                    |
   v                    v
PostgreSQL + pgvector   Ollama (sur le Mac en développement)
   |
   v
Sources approuvées -> chunks -> embeddings -> recherche vectorielle
```

## Composants

### Frontend
Angular est prévu pour l'interface conversationnelle, l'affichage des références et les écrans d'administration. Le frontend ne contient aucun secret et ne communique jamais directement avec PostgreSQL ou Ollama.

### Backend
Django REST Framework porte les règles métier, l'authentification, les contrôles d'accès, la gestion du corpus, l'orchestration RAG et les journaux d'audit.

### Données
PostgreSQL conserve les comptes et métadonnées documentaires. pgvector stocke les embeddings des passages documentaires. Le modèle `SourceChunk` lie chaque passage à sa source d'origine.

### Modèles
Ollama est utilisé en développement local. Sur macOS, un conteneur rejoint le service Ollama de l'hôte via `http://host.docker.internal:11434`. Les modèles configurés sont `bge-m3:latest` pour les embeddings et `medgemma2:e4b` comme modèle de génération candidat.

## Flux RAG actuellement amorcé

1. Seuls les documents au statut `approved` peuvent être indexés.
2. Le texte d'un document est découpé en passages avec chevauchement.
3. Ollama calcule les embeddings BGE-M3 via `/api/embed`.
4. Les vecteurs sont conservés dans PostgreSQL/pgvector.
5. Une question est vectorisée et les passages les plus proches sont recherchés par distance cosinus.
6. Les passages et les métadonnées de provenance sont transmis au modèle de génération.
7. La réponse est retournée avec les références documentaires.

Commande d'indexation interne :
`python manage.py index_approved_sources`

Le pipeline est un socle expérimental : les tests, la migration, la dimension réelle du modèle, la qualité de récupération et la qualité des réponses doivent être vérifiés localement avant utilisation. L'endpoint conversationnel public n'est pas encore exposé.

## Sécurité médicale

Le modèle n'est pas une source médicale. Il doit uniquement reformuler les informations documentaires approuvées. Une absence de source pertinente doit conduire à une réponse d'insuffisance documentaire. Les garde-fous génératifs ne remplacent pas les validations cliniques, la revue humaine ni les contrôles de sécurité.

## Environnements

- Local : Docker Compose pour PostgreSQL et l'API ; Ollama installé sur le Mac.
- CI : tests automatisés, contrôles statiques et vérification des migrations.
- Production : configuration séparée, secrets injectés par l'environnement, HTTPS, sauvegardes, supervision et contrôle d'accès renforcé.

## Décisions à confirmer avant production

- hébergement et stratégie de sauvegarde ;
- stockage des documents originaux ;
- politique de conservation des conversations ;
- fournisseur d'identité et matrice des rôles ;
- modèle d'embedding et modèle de génération après évaluation ;
- stratégie de recherche hybride et re-ranking après constitution du corpus.

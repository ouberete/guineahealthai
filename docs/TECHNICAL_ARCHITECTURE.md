# Architecture technique — MVP

## Vue d'ensemble

```text
Navigateur
   |
   v
Angular (interface web)
   |
   v
Django REST Framework (API)
   |                    |
   v                    v
PostgreSQL + pgvector   Ollama (service local de modèles)
   |
   v
Corpus documentaire approuvé
```

## Composants

### Frontend
Angular fournit l'interface conversationnelle, l'affichage des références et les écrans d'administration autorisés. Le frontend ne contient aucun secret et ne communique pas directement avec PostgreSQL ou Ollama.

### Backend
Django REST Framework porte les règles métier, l'authentification, les contrôles d'accès, la gestion du corpus, l'orchestration RAG et les journaux d'audit.

### Données
PostgreSQL conserve les comptes, les métadonnées documentaires, les conversations si leur conservation est activée, et les traces nécessaires au fonctionnement. pgvector stocke les embeddings associés aux passages documentaires.

### Modèles
Ollama est utilisé en développement local pour expérimenter les modèles. Sur macOS, un conteneur peut joindre le service Ollama de l'hôte via `http://host.docker.internal:11434`. Cette adresse est une configuration de développement, pas une URL de production.

## Flux RAG cible

1. Recevoir la question et appliquer les contrôles de sécurité.
2. Rechercher uniquement dans les passages issus de documents approuvés.
3. Retenir les passages pertinents et leurs métadonnées de provenance.
4. Construire un contexte limité et demander une réponse au modèle.
5. Vérifier la présence de références et les règles de réponse.
6. Retourner la réponse, ses sources et les limites pertinentes.

Le modèle ne doit pas être autorisé à créer de nouvelles sources ni à contourner les règles d'orientation. Une absence de source pertinente doit conduire à le dire explicitement.

## Environnements

- Local : Docker Compose pour PostgreSQL et l'API ; Angular en serveur de développement ; Ollama installé sur le Mac.
- CI : tests automatisés, contrôles statiques et vérification des migrations.
- Production : configuration séparée, secrets injectés par l'environnement, HTTPS, sauvegardes, supervision et contrôle d'accès renforcé.

## Décisions à confirmer avant production

- versions exactes de Python, Django, Angular et PostgreSQL ;
- fournisseur et hébergement de production ;
- stratégie de stockage des documents originaux ;
- politique de conservation des conversations ;
- fournisseur d'identité et matrice des rôles ;
- modèle d'embedding et modèle de génération après évaluation.

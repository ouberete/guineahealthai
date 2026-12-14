# Périmètre produit — Guinea Health AI

## 1. Vision

Guinea Health AI est un assistant d'information, de prévention et d'orientation en santé destiné au grand public en Guinée. Il doit rendre l'information sanitaire compréhensible, accessible et contextualisée, sans se substituer à un professionnel de santé.

## 2. Objectifs du MVP

- Répondre en français à des questions générales de santé à partir d'une base documentaire contrôlée.
- Présenter les sources utilisées et leur date de révision.
- Expliquer les mesures de prévention et les gestes généraux de santé.
- Orienter vers une consultation ou une structure de soins lorsque la situation le justifie.
- Reconnaître les situations potentiellement urgentes et afficher une consigne d'orientation prudente.
- Permettre à l'équipe autorisée de gérer les documents de référence et leur cycle de validation.

## 3. Hors périmètre

Le MVP ne doit pas :
- établir un diagnostic ;
- prescrire un médicament, une posologie ou un traitement personnalisé ;
- interpréter seul des examens médicaux ;
- remplacer une consultation, un service d'urgence ou un professionnel de santé ;
- prétendre qu'une réponse générée par un modèle est une vérité médicale.

## 4. Principes de réponse

1. Privilégier les documents approuvés et traçables.
2. Citer les sources utilisées lorsque cela est possible.
3. Signaler clairement les limites ou l'incertitude.
4. Demander des précisions uniquement lorsqu'elles sont nécessaires à une orientation sûre.
5. En cas de signe d'alerte, recommander sans délai une prise en charge adaptée plutôt que poursuivre une conversation informative.
6. Ne jamais inventer une structure de soins, un numéro d'urgence, une disponibilité ou une recommandation clinique.

Les signes d'alerte, les messages d'urgence et les circuits d'orientation doivent être définis ou validés par des professionnels de santé connaissant le contexte guinéen avant tout pilote public.

## 5. Sources documentaires

Chaque source doit conserver au minimum :
- titre et organisme émetteur ;
- URL ou référence documentaire ;
- type de document et langue ;
- thème ;
- version ou date de publication ;
- date de dernière vérification ;
- statut éditorial : brouillon, en revue, approuvé, rejeté ou archivé ;
- identité du validateur et date de validation.

Seuls les documents approuvés peuvent alimenter les réponses destinées aux utilisateurs. Toute modification importante doit déclencher une nouvelle revue.

## 6. Architecture cible du MVP

- Frontend : Angular.
- API : Django et Django REST Framework.
- Données : PostgreSQL.
- Recherche vectorielle : pgvector.
- Inférence locale en développement : Ollama, accessible depuis les conteneurs via `host.docker.internal` sur macOS.
- Génération augmentée par récupération (RAG) : recherche dans les documents approuvés, puis génération d'une réponse avec références.

Les modèles locaux sont des composants techniques à évaluer, pas des sources médicales. Leur qualité en français, leur robustesse et leur comportement face aux questions sensibles doivent être testés avant utilisation.

## 7. Sécurité et confidentialité

- Collecter le minimum de données personnelles nécessaire.
- Ne pas demander de données identifiantes si elles ne sont pas indispensables.
- Ne pas journaliser inutilement des informations médicales sensibles.
- Séparer les rôles d'administration technique et de validation médicale.
- Protéger les secrets et les données avec des configurations distinctes entre développement et production.
- Prévoir une politique de conservation et de suppression des données avant le pilote.

## 8. Conditions préalables à un pilote public

- Relecture et validation du contenu par des professionnels de santé.
- Validation locale des règles d'urgence et d'orientation.
- Revue juridique et réglementaire en Guinée.
- Tests de sécurité et de confidentialité.
- Évaluation documentée des modèles et des réponses en français.
- Procédure de signalement et de correction des réponses problématiques.

## 9. Déploiement progressif

1. Socle technique et gestion des sources.
2. Import contrôlé d'un petit corpus documentaire.
3. Recherche RAG et réponses sourcées en environnement interne.
4. Évaluation avec des professionnels de santé.
5. Pilote fermé avec suivi des incidents.
6. Extension progressive après validation.

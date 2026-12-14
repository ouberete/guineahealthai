# Feuille de route

## Phase 0 — Cadrage
- [x] Définir la vision, le périmètre et les limites médicales.
- [x] Décrire l'architecture cible.
- [ ] Valider le périmètre avec un professionnel de santé.
- [ ] Définir les règles locales d'urgence et d'orientation.

## Phase 1 — Socle technique
- [ ] Initialiser Django REST Framework.
- [ ] Initialiser Angular.
- [ ] Configurer PostgreSQL et pgvector.
- [ ] Ajouter les contrôles de santé des services.
- [ ] Mettre en place les tests et la CI.

## Phase 2 — Gouvernance documentaire
- [x] Modèle initial de source documentaire.
- [x] Workflow initial de revue et d'approbation dans Django Admin.
- [x] Permission distincte pour approuver/rejeter les sources médicales.
- [x] Journal applicatif des transitions de statut.
- [ ] Versionnement documentaire complet et import contrôlé (PDF, extraction, provenance et droits).
- [ ] Suppression/invalidation automatique des embeddings à l'archivage.

## Phase 3 — Recherche et assistant
- [ ] Génération et stockage des embeddings.
- [ ] Recherche hybride et classement.
- [ ] Réponses avec références.
- [ ] Refus explicite si les sources sont insuffisantes.
- [ ] Tests adversariaux et évaluation en français.

## Phase 4 — Pilote fermé
- [ ] Revue clinique des contenus et scénarios.
- [ ] Revue juridique et réglementaire en Guinée.
- [ ] Revue sécurité et confidentialité.
- [ ] Formation des testeurs et mécanisme de signalement.
- [ ] Mesure de qualité et suivi des incidents.

Aucune phase de pilote public ne doit être engagée avant validation clinique, juridique et sécurité.

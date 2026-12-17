# Chaîne technique d’ingestion documentaire

## Objectif

La chaîne sépare la réception du fichier, son traitement technique, la revue de la source et la vectorisation. Un document importé reste en brouillon. Le worker ne l'approuve jamais et ne crée aucun embedding.

## Pipeline actuel

1. **Réception** : l'API vérifie les métadonnées, la taille (25 Mio maximum), la signature PDF et l'empreinte SHA-256.
2. **Mise en file** : le PDF original et les métadonnées sont enregistrés, puis un job PostgreSQL est créé. L'API répond immédiatement avec HTTP 202.
3. **Extraction asynchrone** : le worker lit le PDF, refuse les documents chiffrés, contrôle le nombre de pages (500 maximum) et extrait le texte page par page.
4. **Validation technique** : un minimum de 200 caractères extraits est requis. Un PDF scanné est signalé comme non pris en charge tant que l'OCR n'est pas intégré.
5. **Découpage** : les chunks sont créés avec `split_text_with_pages` (environ 1 200 caractères, chevauchement de 180 caractères, sans franchir les limites de page). Les chunks restent sans embedding.
6. **Revue** : l'équipe peut ensuite soumettre la source au circuit de revue. Le worker ne modifie jamais le statut de la source.
7. **Vectorisation** : la commande `index_approved_sources` ne traite que les sources `approved`, appelle Ollama (BGE-M3, 1 024 dimensions) et remplace les chunks par leurs versions vectorisées dans une transaction.

## Worker et exploitation

Le worker utilise une file en base PostgreSQL et verrouille les jobs avec `select_for_update(skip_locked=True)`, afin que plusieurs processus ne prennent pas le même job.

Démarrage avec Docker Compose :

```bash
docker compose up -d --build
docker compose logs -f document-worker
```

Traiter au plus un job puis quitter :

```bash
docker compose exec backend python manage.py process_document_jobs --once
```

Le worker tourne en continu et interroge la file toutes les deux secondes. Les états exposés sont `queued`, `running`, `succeeded` et `failed`. Les étapes sont `extracting`, `chunking` et `completed`. Chaque exécution conserve le nombre de tentatives, les dates et un message d'erreur. Une relance manuelle crée un nouveau job afin de préserver l'historique des échecs.

## API de gestion

Toutes les routes sont protégées par `IsAdminUser` :

- `GET /api/manage/documents/` : liste des documents et dernier état de traitement.
- `POST /api/manage/documents/upload/` : reçoit le PDF et les métadonnées, enregistre le job et répond HTTP 202.
- `POST /api/manage/documents/<source_id>/retry/` : remet en file un document en brouillon dont le dernier traitement a échoué. Un traitement déjà actif empêche une seconde mise en file.

L'interface affiche l'étape, les erreurs et l'action de relance. L'actualisation de la liste permet de consulter l'état courant.

## Indexation vectorielle

Après revue et approbation explicites, lancer :

```bash
docker compose exec backend python manage.py index_approved_sources --batch-size 8
```

L'indexation reste séparée du worker d'extraction. Aucun contenu n'est vectorisé avant approbation.

## Limites restantes

- **OCR absent** : les PDF image/scannés ne sont pas traités.
- **Formats** : seul le PDF est pris en charge.
- **Reprise après arrêt brutal** : un job laissé en état `running` par l'arrêt forcé du conteneur n'est pas encore récupéré automatiquement. Une politique de bail/expiration sera ajoutée avant une exploitation multi-instance durable.
- **Déduplication concurrente** : le contrôle SHA-256 est applicatif. Une contrainte unique en base et une stratégie de conflit transactionnel restent à ajouter pour éliminer les courses entre imports simultanés.
- **Progression** : les étapes sont suivies, mais pas de pourcentage fiable (la durée d'extraction dépend du PDF).
- **Vectorisation** : la commande d'indexation est encore déclenchée manuellement ; son exécution depuis l'interface viendra après sécurisation du worker et de la politique de revue.

## Tests

```bash
docker compose exec backend python manage.py check
docker compose exec backend python manage.py test core.test_documents_api core.test_document_processing core.test_document_indexing
docker compose exec backend python manage.py test core
```

Frontend :

```bash
cd frontend
npm run build
npm test -- --watch=false
```

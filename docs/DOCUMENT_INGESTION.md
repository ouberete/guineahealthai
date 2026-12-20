# Chaîne technique d’ingestion documentaire

## Objectif

La chaîne sépare la réception du fichier, son traitement technique, la revue de la source et la vectorisation. Un document importé reste en brouillon. Le worker d'extraction ne l'approuve jamais et ne crée aucun embedding.

## Pipeline

1. **Réception** : l'API vérifie les métadonnées, la taille (25 Mio maximum), la signature PDF et l'empreinte SHA-256.
2. **Mise en file** : le PDF original et les métadonnées sont enregistrés, puis un job PostgreSQL est créé. L'API répond immédiatement avec HTTP 202.
3. **Extraction asynchrone** : le worker lit le PDF, refuse les documents chiffrés, contrôle le nombre de pages (500 maximum) et extrait le texte page par page.
4. **Validation technique** : un minimum de 200 caractères extraits est requis. Un PDF scanné est signalé comme non pris en charge tant que l'OCR n'est pas intégré.
5. **Découpage** : les chunks sont créés avec `split_text_with_pages` (environ 1 200 caractères, chevauchement de 180 caractères, sans franchir les limites de page). Les chunks restent sans embedding.
6. **Revue** : l'équipe peut ensuite soumettre la source au circuit de revue. Le worker ne modifie jamais le statut de la source.
7. **Vectorisation** : une tâche distincte est créée uniquement pour une source approuvée. Ollama (BGE-M3, 1 024 dimensions) génère les embeddings par lots.

## Workers et exploitation

Les workers utilisent des files en base PostgreSQL et verrouillent les tâches avec `select_for_update(skip_locked=True)`, afin que plusieurs processus ne prennent pas la même tâche. Chaque exécution reçoit un identifiant de bail unique ; les mises à jour et l'activation finale sont refusées si le worker a perdu ce bail. Les workers renouvellent le bail pendant l'extraction et après chaque lot d'embeddings. Une tâche `running` sans heartbeat depuis 30 minutes est considérée comme abandonnée : elle est remise en file si son budget de trois tentatives n'est pas épuisé, sinon elle passe en `failed`. Les vecteurs temporaires d'une vectorisation abandonnée sont supprimés, sans toucher aux embeddings actifs.

Démarrage avec Docker Compose :

```bash
docker compose up -d --build
docker compose logs -f document-worker vectorization-worker
```

Traiter au plus un job d'extraction puis quitter :

```bash
docker compose exec backend python manage.py process_document_jobs --once
```

Traiter au plus un job de vectorisation puis quitter :

```bash
docker compose exec backend python manage.py process_vectorization_jobs --once
```

Les états des tâches sont `queued`, `running`, `succeeded` et `failed`. Une relance crée une nouvelle tâche afin de conserver l'historique.

## API de gestion

Toutes les routes sont protégées par `IsAdminUser` :

- `GET /api/manage/documents/` : liste des documents, états d'extraction et de vectorisation, nombre de chunks avec embedding.
- `POST /api/manage/documents/upload/` : reçoit le PDF et les métadonnées, enregistre le job d'extraction et répond HTTP 202.
- `POST /api/manage/documents/<source_id>/retry/` : remet en file un document en brouillon dont le traitement d'extraction a échoué.
- `POST /api/manage/documents/<source_id>/vectorize/` : met en file la vectorisation d'une source approuvée. Accepte facultativement `batch_size` entre 1 et 64.
- `GET /api/manage/vectorization/<job_id>/` : retourne le suivi détaillé d'une tâche de vectorisation.

L'interface permet de lancer une vectorisation pour une source approuvée, d'afficher son modèle, son état, sa progression, ses erreurs et le nombre de chunks réellement vectorisés. L'inventaire se réactualise automatiquement toutes les 2,5 secondes tant qu'un traitement d'extraction ou de vectorisation est actif.

## Cohérence et remplacement des vecteurs

Les nouveaux embeddings sont d'abord stockés dans une table temporaire liée à la tâche. Les embeddings actifs de `SourceChunk` ne sont remplacés qu'après les contrôles finaux :

- la source est toujours approuvée ;
- le nombre et les identifiants des chunks n'ont pas changé ;
- l'empreinte SHA-256 du contenu de chaque chunk correspond toujours à celle utilisée pour calculer son embedding ;
- un embedding de 1 024 dimensions existe pour chaque chunk attendu ;
- aucune entrée temporaire ne manque ou ne se répète.

Le remplacement de tous les vecteurs et le passage de la tâche à `succeeded` se font dans une même transaction. En cas d'erreur Ollama ou d'incohérence, les embeddings actifs précédents sont conservés et les vecteurs temporaires de la tentative sont supprimés. Une nouvelle tentative crée une tâche distincte.

Le modèle d'embedding est enregistré au moment de la mise en file et transmis explicitement à Ollama lors du traitement. Chaque chunk actif conserve également le nom du modèle qui a produit son vecteur ; la recherche RAG ne compare que les vecteurs du modèle configuré. La migration attribue aux anciens vecteurs le modèle historique du projet, `bge-m3:latest`.

## Limites restantes

- **OCR absent** : les PDF image/scannés ne sont pas traités.
- **Formats** : seul le PDF est pris en charge.
- **Fenêtre de heartbeat** : la récupération utilise un seuil de 30 minutes. Une opération externe bloquée plus longtemps peut être reprise par un autre worker ; le bail clôturé empêche toutefois l'ancien worker d'écrire ou d'activer ses résultats. Adapter ce seuil si les appels d'embedding deviennent exceptionnellement longs.
- **Déduplication** : le SHA-256 est contrôlé à l'import et protégé par une contrainte unique partielle en base (les documents créés manuellement sans empreinte restent autorisés). Deux imports simultanés du même PDF ne peuvent donc pas créer deux sources.
- **Modèle actif historique** : les vecteurs créés avant le suivi des tâches ne portent pas de métadonnée de modèle par chunk. La configuration d'embedding doit donc rester stable tant que ces anciens vecteurs ne sont pas réindexés.
- **Suivi** : l'interface interroge périodiquement l'inventaire pendant les traitements actifs. Un canal temps réel (SSE/WebSocket) n'est pas nécessaire à ce stade.

## Tests

Backend :

```bash
docker compose exec backend python manage.py check
docker compose exec backend python manage.py makemigrations --check --dry-run
docker compose exec backend python manage.py test core
```

Frontend :

```bash
cd frontend
npm test -- --watch=false
npm run build
```

# Chaîne technique d’ingestion documentaire

## Objectif

Cette chaîne prépare les documents de référence pour le moteur RAG. Elle sépare les opérations techniques de traitement et l'approbation du contenu médical. Un document importé n'est jamais approuvé automatiquement et l'indexation vectorielle ne traite que les sources dont le statut est `approved`.

## Étapes actuelles

1. **Réception du PDF** : fichier limité à 25 Mio, signature PDF contrôlée, chiffrement refusé, maximum 500 pages.
2. **Extraction** : extraction du texte page par page avec conservation de marqueurs `[Page N]`. Un minimum de 200 caractères est exigé.
3. **Déduplication** : empreinte SHA-256 du fichier original.
4. **Stockage** : conservation du PDF original et du texte extrait dans une source créée en statut `draft`.
5. **Découpage** : `split_text_with_pages` produit des chunks de 1 200 caractères environ, avec chevauchement de 180 caractères, sans franchir les limites de page.
6. **Vectorisation** : le traitement `index_approved_sources` envoie les chunks à Ollama avec le modèle d'embedding configuré (BGE-M3, 1 024 dimensions).
7. **Stockage vectoriel** : chunks, index et plages de pages sont conservés dans PostgreSQL avec pgvector.

## API de gestion

Les routes de gestion sont protégées par `IsAdminUser` : un compte authentifié avec le droit Django `is_staff` est requis. Les permissions serveur restent la protection principale ; le garde Angular sert uniquement à l'expérience de navigation.

- `GET /api/manage/documents/` : liste les documents et leurs statuts, le nombre de pages, le nombre de chunks et la présence du texte extrait. Le contenu intégral et le chemin du fichier ne sont jamais renvoyés.
- `POST /api/manage/documents/upload/` : reçoit un formulaire multipart avec `file`, `title`, `organization`, `document_type`, `language` et les métadonnées facultatives.

Une importation réussie retourne un document en `draft`. Elle n'approuve pas la source et ne crée aucun embedding.

## Commandes techniques existantes

Import CLI, utile pour les opérations hors interface :

```bash
docker compose exec backend python manage.py import_source_pdf \
  --file /imports/document.pdf \
  --title "Titre du document" \
  --organization "Organisme émetteur" \
  --language fr
```

Indexation des sources déjà approuvées :

```bash
docker compose exec backend python manage.py index_approved_sources --batch-size 8
```

L'indexation est volontairement séparée de l'importation. Une source doit passer par le circuit de revue prévu avant de devenir éligible à la recherche RAG.

## Limites techniques connues

- **OCR non implémenté** : un PDF image/scanné ou dont le texte extrait est insuffisant est refusé avec un message explicite. Il n'est pas silencieusement indexé.
- **Traitement synchrone** : l'importation et l'extraction sont exécutées dans la requête HTTP. Une file de tâches asynchrone sera nécessaire pour des lots importants et un suivi détaillé des étapes.
- **Formats** : seul le PDF est actuellement pris en charge.
- **Suivi** : l'interface présente le statut de revue et les indicateurs d'extraction/indexation disponibles. Un journal d'exécution détaillé par document (étapes, durée, erreurs, tentatives) reste à construire.
- **Déduplication** : la comparaison SHA-256 empêche les imports identiques via le flux applicatif. Une contrainte unique en base sera à ajouter si plusieurs workers d'import concurrents sont introduits.

## Tests à exécuter

Backend :

```bash
docker compose exec backend python manage.py test core.test_documents_api
docker compose exec backend python manage.py test core
docker compose exec backend python manage.py check
```

Frontend :

```bash
cd frontend
npm run build
npm test -- --watch=false
```

Les tests d'import doivent couvrir au minimum les permissions, les fichiers invalides, les doublons, les erreurs d'extraction et la conservation du statut brouillon. Les tests de l'indexeur doivent vérifier le dimensionnement des embeddings, le découpage par page, l'isolation transactionnelle et le refus d'indexer les sources non approuvées.

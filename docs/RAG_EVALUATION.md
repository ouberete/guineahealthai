# Évaluation du RAG — jeu de référence

> Protocole complet : [RAG_EVALUATION_PROTOCOL.md](RAG_EVALUATION_PROTOCOL.md).

## Objectif et limites

Le jeu mesure la récupération de passages documentaires approuvés. Une seconde commande évalue certains comportements observables des réponses générées. Aucun de ces contrôles ne mesure à lui seul la justesse clinique ni ne peut autoriser un déploiement médical.

## Corpus et couverture

La version actuelle contient 14 questions fondées sur le document OMS **Malaria 2025 - Guinea Country Profile** (PDF de quatre pages) :

- huit questions factuelles initiales couvrant les pages 1, 2 et 4 ;
- quatre questions non répondables à partir du corpus actuel (diabète, tuberculose, calendrier rougeole et hypertension) ;
- deux questions nécessitant de retrouver des éléments sur plusieurs pages : pages 1 et 4, puis pages 1 et 2.

Les pages attendues sont les pages physiques du PDF importé. La page 3, principalement consacrée à une visualisation, n'est pas encore couverte.

Les guides OMS sur le paludisme (anglais, septembre 2026 et PDF français correspondant à une édition 2023) ne sont pas encore couverts par ce jeu. Leurs questions devront être ajoutées après vérification des passages et des pages dans les exemplaires réellement importés. Ne pas transposer des numéros de page provenant d'une autre édition.

## Statut de revue

Toutes les entrées portent le statut `pending_clinical_review`. Les questions et éléments de preuve attendus sont des propositions de travail. Elles doivent être vérifiées dans le PDF et relues par une personne compétente en santé, notamment en paludisme, avant d'être utilisées comme référence d'évaluation.

Les cas non répondables décrivent uniquement les limites du corpus actuellement ciblé ; ils ne signifient pas que les informations n'existent pas ailleurs. Les sources OMS actuellement présentes dans la base restent en brouillon. Aucune approbation ni indexation n'est effectuée par le jeu ou la commande.

## Évaluation de la récupération

Après revue humaine des cas, approbation explicite des sources dans Django Admin et indexation des documents approuvés :

```bash
docker compose exec backend python manage.py evaluate_rag
docker compose exec backend python manage.py evaluate_rag --k 3
```

La commande est en lecture seule et appelle le modèle d'embedding. Elle calcule Recall@1, Recall@k et MRR@k sur les passages sémantiquement retrouvés, puis CompleteEvidence@k sur ces mêmes passages. Elle calcule aussi ExpandedCompleteEvidence@k après l'ajout des passages adjacents, avec exactement la même fonction que celle utilisée par le moteur de réponse. Cette dernière métrique vérifie que les pages attendues sont présentes dans le contexte élargi ; elle ne vérifie pas que leur contenu soutient réellement la réponse. La commande mesure également Retrieval abstention rate et False retrieval rate. Le seuil `RAG_MAX_COSINE_DISTANCE` est affiché et utilisé tel quel, sans calibration automatique.

## Évaluation des réponses générées

Après revue humaine des cas et approbation explicite (`review_status: approved_for_evaluation`) :

```bash
docker compose exec backend python manage.py evaluate_rag_answers
```

Cette commande appelle le modèle de génération et mesure l'accord sur le caractère répondable, la structure des citations, le respect du message d'abstention explicite lorsque la réponse n'est pas vérifiable, ainsi que quelques avertissements de sécurité fondés sur des motifs textuels limités en français et en anglais. Ces motifs ne constituent pas un classificateur de sécurité médicale et peuvent manquer des formulations dangereuses ou signaler des faux positifs. Elle est en lecture seule et peut consommer du temps et des ressources du modèle.

### Export d'une grille de revue humaine, affirmation par affirmation

Pour produire un fichier JSONL contenant chaque question, la réponse générée, les phrases candidates et les extraits réellement récupérés : Le fichier est créé dans le conteneur backend ; la seconde commande le copie vers le répertoire courant de ton Mac.

```bash
docker compose exec backend python manage.py evaluate_rag_answers --review-template /tmp/rag-claim-review.jsonl
docker compose cp backend:/tmp/rag-claim-review.jsonl ./rag-claim-review.jsonl
```

Le fichier est un support de revue, pas une validation automatique. La segmentation en phrases est heuristique : le relecteur doit fusionner, scinder ou supprimer les candidats qui ne correspondent pas à des affirmations distinctes. Il contient désormais des phrases candidates (sans prétendre détecter parfaitement les affirmations médicales) et, pour chaque citation, les passages exacts récupérés avec leurs pages. Les passages sont des pistes de vérification : le relecteur doit confirmer qu'ils soutiennent réellement la phrase. Pour chaque affirmation médicale importante, le relecteur complète l'objet correspondant dans `claim_reviews` avec :

- `claim` : affirmation isolée, formulée sans la déformer ;
- `citation_labels` : références [S1], [S2] associées à cette affirmation ;
- `evidence_quote` : extrait exact choisi par le relecteur dans les passages candidats ou dans le PDF original ;
- `evidence_candidates` : extraits récupérés automatiquement, fournis comme pistes et jamais comme preuve de soutien ;
- `source_title` et `pages` : document et pages physiques à vérifier ;
- `support_status` : `pending` (valeur initiale), `supported`, `partially_supported`, `unsupported`, `contradicted` ou `not_applicable` ;
- `reviewer` et `reviewed_at` : identité professionnelle et date de la revue.

Le bloc `review` doit également contenir le relecteur, la date et un statut global (`pending`, `accepted`, `needs_revision`, `rejected`). Une revue acceptée ne peut pas contenir d'affirmation en attente, non étayée ou contredite. Les affirmations partielles doivent être corrigées ou explicitement nuancées avant acceptation.

**Règle de fond :** une citation structurellement valide ne prouve pas que le passage cité soutient l'affirmation. Le relecteur doit ouvrir le document original, vérifier l'extrait et son contexte, les pages, la version et la date. La grille ne certifie ni l'exactitude clinique, ni l'exhaustivité, ni la sécurité globale de la réponse.

## Limites et précautions

- Les questions ne sont pas encore validées cliniquement ; les métriques ne sont pas une certification médicale.
- Les cas négatifs testent un corpus limité, pas la capacité générale de répondre à des questions médicales.
- Les métriques automatiques ne vérifient pas l'entailment de chaque affirmation par sa citation.
- Les cas multi-pages évaluent la présence de pages dans le top-k, pas la synthèse correcte des éléments.
- Le seuil de distance doit être évalué sur un corpus représentatif.
- Ne pas modifier les questions de référence pour améliorer artificiellement les résultats ; toute modification doit être justifiée et revue.

## Source documentaire

Organisation mondiale de la Santé, *Malaria 2025 - Guinea Country Profile*, publié le 16 février 2026. Les données du profil sont indiquées comme validées par le pays au 15 octobre 2025 ; la note méthodologique demande d'interpréter les estimations avec prudence.

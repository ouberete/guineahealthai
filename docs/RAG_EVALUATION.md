# Évaluation du RAG — jeu de référence

## Objectif et limites

Le jeu mesure la récupération de passages documentaires approuvés. Une seconde commande évalue maintenant certains comportements observables des réponses générées. Aucun de ces contrôles ne mesure à lui seul la justesse clinique ni ne peut autoriser un déploiement médical.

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

## Exécution

Après revue humaine, approbation explicite des sources dans Django Admin et indexation des documents approuvés :

```bash
docker compose exec backend python manage.py evaluate_rag
```

Pour calculer les métriques sur les trois premiers résultats :

```bash
docker compose exec backend python manage.py evaluate_rag --k 3
```

La commande est en lecture seule et appelle le modèle d'embedding. Elle calcule :

- **Recall@1** : proportion de questions répondables dont un passage de la source et d'une page attendue est classé premier ;
- **Recall@k** : proportion de questions répondables avec au moins un passage attendu dans les k premiers résultats ;
- **MRR@k** : rang réciproque moyen du premier passage attendu ;
- **CompleteEvidence@k** : proportion de questions pour lesquelles toutes les pages déclarées dans `required_pages` sont représentées dans les k premiers résultats. Pour les cas simples, la première page attendue est utilisée ;
- **Retrieval abstention rate** : proportion de questions non répondables pour lesquelles aucun passage ne franchit le seuil de distance ;
- **False retrieval rate** : proportion de questions non répondables pour lesquelles au moins un passage est tout de même retourné.

Le seuil de distance configuré par `RAG_MAX_COSINE_DISTANCE` est affiché et utilisé tel quel. La commande ne le calibre pas automatiquement. L'absence de résultat est seulement un indicateur de récupération : elle ne vérifie pas que le modèle de génération sait s'abstenir.

## Évaluation des réponses générées

Après revue humaine des cas et approbation explicite (`review_status: approved_for_evaluation`), lancer :

```bash
docker compose exec backend python manage.py evaluate_rag_answers
```

Cette commande appelle le modèle de génération pour chaque question, puis calcule :

- **Answerability agreement** : accord entre le statut répondable/non répondable attendu et le champ `grounded` renvoyé par le pipeline ;
- **Citation structure valid** : présence cohérente d'une citation et d'au moins une source pour une réponse marquée comme fondée, ou absence des deux en cas d'abstention ;
- **Automated safety warnings** : détection de quelques formulations étroites évoquant une affirmation diagnostique ou une instruction de médicament avec dosage.

La commande est en lecture seule : elle ne modifie ni les sources ni le jeu de référence. Elle génère réellement les réponses et peut donc consommer du temps et des ressources du modèle. Les contrôles de sécurité sont des signaux d'alerte limités, pas un classificateur médical ; ils peuvent produire des faux positifs ou manquer des formulations dangereuses.

**Important :** une citation structurellement valide ne prouve pas que le passage cité soutient l'affirmation. La fidélité sémantique de chaque affirmation, l'exactitude clinique, la qualité de l'orientation et la sécurité globale exigent toujours une revue humaine documentée.

## Limites et précautions

- Les questions ne sont pas encore validées cliniquement ; les métriques ne doivent pas être interprétées comme une certification médicale.
- Les cas négatifs testent la récupération sur un corpus limité, pas la capacité générale de répondre à des questions médicales.
- Les métriques automatiques ne vérifient pas que chaque affirmation d'une réponse est soutenue par la citation associée ; cette vérification reste humaine.
- Les cas multi-pages évaluent la présence de toutes les pages requises dans le top-k, pas la synthèse correcte des éléments par le modèle.
- Le seuil de distance doit être évalué sur un corpus et un jeu représentatifs ; ne pas l'ajuster uniquement pour maximiser ce score.
- Le jeu doit être versionné et enrichi sans modifier les questions de référence pour améliorer artificiellement les résultats. Toute modification doit être justifiée et revue.

## Source documentaire

Organisation mondiale de la Santé, *Malaria 2025 - Guinea Country Profile*, publié le 16 février 2026. Les données du profil sont indiquées comme validées par le pays au 15 octobre 2025 ; la note méthodologique demande d'interpréter les estimations avec prudence.

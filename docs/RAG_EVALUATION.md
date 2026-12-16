# Évaluation du RAG — jeu de référence initial

## Objectif

Ce jeu mesure uniquement la capacité du moteur à retrouver le bon document et les bonnes pages. Il ne mesure pas la justesse clinique d'une réponse générée et ne doit pas servir à autoriser un déploiement médical.

## Corpus couvert

La première version contient huit questions bilingues fondées sur le document OMS **Malaria 2025 - Guinea Country Profile** (PDF de quatre pages conservé dans le corpus du projet). Les pages attendues correspondent aux pages physiques du PDF :

- page 1 : profil épidémiologique, espèces, population et cas rapportés/estimés ;
- page 2 : politiques et interventions, diagnostic, moustiquaires et résistance aux insecticides ;
- page 4 : date de validation des données et notes méthodologiques.

La page 3 est principalement consacrée à la visualisation et n'est pas encore couverte par une question dédiée.

Les guides OMS sur le paludisme (anglais, septembre 2026 et français, édition PDF 2023) ne sont pas encore dans ce jeu : leurs questions devront être ajoutées après vérification des passages et des pages dans les exemplaires réellement importés. Ne pas transposer des numéros de page provenant d'une autre édition.

## Statut des questions

Chaque entrée JSONL possède `review_status: pending_clinical_review`. Les questions et les éléments de preuve attendus sont des propositions de travail à faire valider par un professionnel compétent en paludisme et par une personne qui contrôle le PDF importé. Les données nationales sont présentées comme dans le profil OMS ; ne pas confondre les cas confirmés rapportés avec les estimations modélisées.

Aucune question ne fournit une recommandation de traitement individuel. Le jeu initial évalue la recherche documentaire factuelle.

## Exécution

Après revue humaine, approbation explicite de la source dans Django Admin et indexation des documents approuvés :

```bash
docker compose exec backend python manage.py evaluate_rag
```

Pour calculer les métriques sur les trois premiers résultats :

```bash
docker compose exec backend python manage.py evaluate_rag --k 3
```

La commande est en lecture seule : elle appelle le modèle d'embedding, lit les chunks de sources approuvées et calcule :

- **Recall@1** : proportion de questions pour lesquelles le premier passage récupéré correspond à la source et à une page attendue ;
- **Recall@k** : proportion de questions pour lesquelles au moins un des k premiers passages correspond ;
- **MRR@k** : rang réciproque moyen du premier passage pertinent.

Le seuil de distance configuré par `RAG_MAX_COSINE_DISTANCE` est affiché et utilisé tel quel. Cette commande ne le calibre pas automatiquement.

## Limites de cette première version

- Les trois documents OMS du corpus sont encore en brouillon : le jeu ne peut donc pas produire de résultats de pertinence tant qu'aucune source n'est approuvée et indexée.
- Le jeu ne contient pour l'instant que des questions répondables à partir du profil pays ; les cas non répondables et les tests d'abstention seront ajoutés dans une étape distincte.
- Les questions et leurs pages attendues ne sont pas encore validées cliniquement.
- Les métriques évaluent la récupération d'un passage, pas l'exactitude de la réponse générée, la qualité des citations, ni la sécurité médicale.
- Le jeu doit être versionné et enrichi sans modifier les questions de référence pour améliorer artificiellement les scores. Toute modification doit être justifiée et revue.

## Source documentaire

Organisation mondiale de la Santé, *Malaria 2025 - Guinea Country Profile*, publié le 16 février 2026. Les données du profil sont indiquées comme validées par le pays au 15 octobre 2025 ; la note méthodologique demande d'interpréter les estimations avec prudence.

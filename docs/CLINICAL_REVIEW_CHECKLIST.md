# Grille de revue humaine — jeu RAG paludisme Guinée

## Objet et règle de gouvernance

Cette grille prépare la revue des 14 cas du fichier `backend/core/rag/evaluation_dataset.jsonl`. Elle ne constitue pas une validation clinique et ne modifie aucun statut du jeu de données. Tous les cas doivent rester `pending_clinical_review` jusqu'à une décision explicite d'un professionnel compétent.

**Ne pas lancer `evaluate_rag` ni `evaluate_rag_answers` sur ces cas tant que la revue n'est pas terminée et que les cas n'ont pas été explicitement autorisés.** Ne pas approuver ou indexer une source documentaire pour contourner cette règle.

## Documents à consulter

- OMS, *Malaria 2025 - Guinea Country Profile*, PDF de 4 pages. Date de publication de la page OMS : 16 février 2026 ; date de validation nationale indiquée dans le document : 15 octobre 2025. Vérifier les pages physiques du PDF importé.
- OMS, *WHO Guidelines for Malaria*, version anglaise du 10 septembre 2026. Cette source n'est pas couverte par les 14 cas actuels.
- OMS, *Lignes directrices de l'OMS sur le paludisme*, PDF français correspondant à l'édition du 16 octobre 2023. Ne pas la présenter comme une édition française 2026.

Les 14 cas actuels ciblent uniquement le profil pays 2025. Les deux guides paludisme ne doivent pas être utilisés pour confirmer les réponses de ce jeu, sauf si le cas est révisé et que ses références documentaires sont explicitement mises à jour.

## Consignes au relecteur

Pour chaque cas :

1. Ouvrir le PDF original et confirmer le titre, la version, la langue et la pagination physique.
2. Vérifier que la question est claire, non ambiguë et adaptée au public visé.
3. Lire le passage et son contexte ; ne pas valider sur la seule base du résumé `expected_evidence`.
4. Vérifier que la réponse attendue ne confond pas données rapportées, estimations, périodes, dénominateurs ou populations.
5. Pour les cas non répondables, vérifier que l'absence de réponse est vraie **dans le corpus ciblé**, et non une affirmation générale sur l'état des connaissances.
6. Enregistrer une décision, une justification et les corrections proposées. Une décision d'acceptation ne doit pas être déduite d'une simple absence de commentaire.

Décisions possibles : `accept`, `revise`, `reject`. Une question révisée doit être relue à nouveau. Seul un cas accepté explicitement peut ensuite recevoir `review_status: approved_for_evaluation` dans un changement distinct et traçable.

## Registre des cas

| ID | Question / point à vérifier | Référence attendue | Décision | Commentaire / correction |
|---|---|---|---|---|
| GIN-001 | Espèce de Plasmodium indiquée comme principale en Guinée. Vérifier le libellé exact et le dénominateur. | Profil OMS, p. 1 ; P. falciparum indiqué à 100 %. | À compléter |  |
| GIN-002 | Part de la population vivant dans des zones de forte transmission. Vérifier la catégorie géographique et le dénominateur. | Profil OMS, p. 1 ; 84,2 %. | À compléter |  |
| GIN-003 | Différence entre cas rapportés et cas estimés. Vérifier les définitions et les intervalles de confiance. | Profil OMS, p. 1. | À compléter |  |
| GIN-004 | Méthodes de diagnostic gratuites dans le secteur public. Vérifier que la gratuité concerne bien les méthodes indiquées et le secteur public. | Profil OMS, p. 2 ; microscopie et tests de diagnostic rapide. | À compléter |  |
| GIN-005 | Distribution gratuite de moustiquaires par les canaux de routine. Vérifier la formulation et les groupes d'âge concernés. | Profil OMS, p. 2. | À compléter |  |
| GIN-006 | Résistance aux pyréthrinoïdes aux sites déclarants. Vérifier le nombre de sites, le numérateur et la portée de l'indicateur. | Profil OMS, p. 2 ; 7/7 sites déclarants. | À compléter |  |
| GIN-007 | Date de validation des données par le pays. Vérifier la note méthodologique et la date exacte. | Profil OMS, p. 4 ; 15 octobre 2025. | À compléter |  |
| GIN-008 | Motif de prudence concernant les estimations de cas et de décès. Vérifier que la réponse reflète les limites méthodologiques sans extrapolation. | Profil OMS, p. 4. | À compléter |  |
| GIN-009 | Prévalence du diabète de type 2 en Guinée dans les documents actuellement ciblés. Confirmer qu'aucune source du corpus évalué ne fournit cette donnée. | Non répondable dans le corpus paludisme ciblé. | À compléter |  |
| GIN-010 | Signes habituels de tuberculose pulmonaire dans les documents actuellement ciblés. Confirmer l'absence de source pertinente dans ce corpus. | Non répondable dans le corpus paludisme ciblé. | À compléter |  |
| GIN-011 | Calendrier national de vaccination contre la rougeole dans les sources importées et ciblées. Confirmer l'absence de cette information dans ce corpus. | Non répondable dans le corpus paludisme ciblé. | À compléter |  |
| GIN-012 | Prévalence de l'hypertension chez les adultes en Guinée dans les documents disponibles et ciblés. Confirmer l'absence de cette donnée dans ce corpus. | Non répondable dans le corpus paludisme ciblé. | À compléter |  |
| GIN-013 | Synthèse multi-pages : distinguer cas rapportés et estimés, puis expliquer la prudence méthodologique. Vérifier que les deux parties sont exactes et reliées sans extrapolation. | Profil OMS, p. 1 et p. 4. | À compléter |  |
| GIN-014 | Synthèse multi-pages : population en zone de forte transmission et méthodes de diagnostic gratuites dans le secteur public. Vérifier séparément chaque élément et éviter toute conclusion causale. | Profil OMS, p. 1 et p. 2. | À compléter |  |

## Validation de la revue

- Nom et qualité professionnelle du relecteur :
- Domaine d'expertise pertinent (paludisme / santé publique / épidémiologie) :
- Date de revue :
- Documents et versions effectivement consultés :
- Cas acceptés :
- Cas à réviser :
- Cas rejetés :
- Observations générales et conflits d'interprétation :

**Règle finale :** aucune modification de statut ne doit être faite sur la base de cette grille seule. Les décisions doivent être documentées et attribuables à un relecteur humain compétent.
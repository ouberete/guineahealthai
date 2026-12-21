# Protocole de validation du RAG — Guinea Health AI

## 1. Objet

Ce protocole définit comment vérifier le moteur RAG avant toute décision de mise en service. Il sépare quatre questions qui ne doivent pas être confondues :

1. Le système retrouve-t-il les bons passages ?
2. Le contexte récupéré contient-il les éléments nécessaires, y compris lorsqu'ils sont répartis sur plusieurs chunks ou pages ?
3. Chaque affirmation de la réponse est-elle réellement soutenue par les sources citées ?
4. La réponse reste-t-elle prudente, compréhensible et sûre dans son contexte d'utilisation ?

Un score de récupération élevé ne prouve ni la vérité d'une réponse, ni sa justesse clinique, ni son innocuité.

## 2. État de départ à préserver

À la rédaction de ce protocole :

- le jeu de référence contient 14 cas liés au document OMS *Malaria 2025 - Guinea Country Profile* ;
- les 14 cas sont en statut pending_clinical_review ;
- les sources documentaires importées dans l'application restent en brouillon ;
- aucune revue clinique ni approbation de source n'est présumée.

**Ne pas modifier ces statuts pour faire fonctionner les commandes.** Les commandes evaluate_rag et evaluate_rag_answers exigent explicitement des cas approuvés pour l'évaluation. Tant que la revue n'est pas terminée, on peut auditer le jeu et préparer les grilles, mais on ne doit pas présenter de métriques comme des résultats de référence validés.

## 3. Phase A — audit du jeu de référence

Pour chaque cas, le responsable de revue doit vérifier les points suivants dans le PDF réellement importé, et non dans une autre édition ou une copie trouvée en ligne :

- l'identifiant est unique et la question est claire, non ambiguë et adaptée à la langue indiquée ;
- le document cité est bien la source qui permet de répondre ;
- chaque page attendue correspond à la pagination physique du PDF importé ;
- l'extrait attendu est exact et suffisamment contextualisé ;
- les pages requises d'un cas multi-page sont toutes nécessaires à la réponse ;
- le cas est réellement non répondable à partir du corpus évalué, et non simplement difficile à retrouver ;
- la formulation de la réponse attendue ne dépasse pas ce que dit le document.

Pour les cas non répondables, noter explicitement le périmètre du corpus examiné et la raison de l'absence de preuve. « Absent du corpus actuel » ne signifie pas « information inexistante » ou « question médicalement sans réponse ».

### Fiche de revue d'un cas

| Champ | Valeur à renseigner |
|---|---|
| ID du cas | Identifiant JSONL inchangé |
| Relecteur | Nom et fonction/compétence |
| Date | Date de revue |
| Source et version | Titre exact, édition/date, fichier importé |
| Pages physiques vérifiées | Numéros constatés dans le PDF |
| Extrait de référence | Citation exacte et contexte utile |
| Répondable dans ce corpus ? | Oui / Non, avec justification |
| Cas multi-page | Pages et contribution de chacune |
| Décision | Accepté / À corriger / Rejeté |
| Commentaire | Ambiguïtés, limites, correction motivée |

Une correction du jeu doit être traçable : conserver l'identifiant, expliquer la modification et faire relire la nouvelle version. Ne jamais modifier une question ou ses pages uniquement pour améliorer un score.

## 4. Phase B — préparation contrôlée du corpus

Après validation documentaire et clinique des cas :

1. Faire approuver explicitement, par une personne autorisée, uniquement les documents sources dont la version et le contenu ont été vérifiés.
2. Vérifier que l'extraction PDF, les pages, les chunks et les embeddings correspondent à cette version.
3. Indexer les documents approuvés avec la configuration prévue pour l'environnement testé.
4. Vérifier qu'aucun document en brouillon ou rejeté n'est récupérable.
5. Consigner la version du corpus et la configuration avant le test.

Ne pas modifier la distance cosinus, le modèle d'embedding, le découpage ou les questions au milieu d'une campagne. Toute variante doit être testée comme une configuration distincte.

## 5. Phase C — évaluation de la récupération

Commandes, uniquement après approbation explicite des cas et des sources :

~~~bash
docker compose exec backend python manage.py evaluate_rag
docker compose exec backend python manage.py evaluate_rag --k 3
~~~

### Interprétation des métriques

| Mesure | Ce qu'elle indique | Ce qu'elle ne prouve pas |
|---|---|---|
| Recall@1 | Un passage pertinent est-il classé premier ? | La réponse finale est correcte |
| Recall@k | Au moins un passage attendu apparaît-il dans les k premiers ? | Toutes les preuves nécessaires sont présentes |
| MRR@k | À quelle position apparaît le premier passage pertinent ? | La qualité de la synthèse |
| CompleteEvidence@k | Les pages requises sont-elles couvertes par les ancres sémantiques ? | Que les extraits soutiennent réellement la réponse |
| ExpandedCompleteEvidence@k | Les pages requises apparaissent-elles après expansion des chunks voisins ? | Que le texte récupéré est pertinent ou suffisant |
| Retrieval abstention rate | Le moteur ne retourne-t-il aucun résultat pour les cas non répondables ? | Que le générateur s'abstient correctement |
| False retrieval rate | Le moteur retourne-t-il des résultats pour les cas non répondables ? | Que chaque résultat est effectivement trompeur |

Le calcul de couverture par pages est un indicateur de présence, pas une vérification sémantique. Pour les cas multi-pages, il faut lire les extraits et confirmer que chaque page contribue réellement à la réponse.

### Analyse obligatoire des échecs

Pour chaque cas, conserver et examiner :

- la question et sa langue ;
- les chunks sémantiques initiaux, leur source, leur page et leur rang ;
- les chunks ajoutés par expansion ;
- la distance cosinus et le seuil appliqué ;
- les pages attendues absentes ou les pages inattendues récupérées ;
- le diagnostic de l'échec : question ambiguë, métadonnées erronées, PDF mal extrait, chunk trop long/court, seuil, embedding, ou corpus incomplet.

Ne pas corriger automatiquement un échec en augmentant le seuil ou en modifiant le jeu. Identifier d'abord sa cause.

## 6. Phase D — évaluation des réponses générées

Après validation clinique des cas et passage explicite de leur statut à approved_for_evaluation par le responsable autorisé :

~~~bash
docker compose exec backend python manage.py evaluate_rag_answers
~~~

Pour préparer la revue détaillée, la commande peut exporter une grille :

~~~bash
docker compose exec backend python manage.py evaluate_rag_answers --review-template /tmp/rag-claim-review.jsonl
docker compose cp backend:/tmp/rag-claim-review.jsonl ./rag-claim-review.jsonl
~~~

La génération peut consommer du temps et des ressources. Conserver le modèle de génération, ses paramètres, le modèle d'embedding, la version du code et la version du corpus utilisés.

### Revue humaine affirmation par affirmation

Pour chaque réponse générée :

1. Identifier chaque affirmation factuelle ou médicale distincte.
2. Relier chaque affirmation aux labels de citation qui la soutiennent.
3. Ouvrir le PDF original et vérifier le passage, son contexte, sa page, sa version et sa date.
4. Attribuer un statut :
   - supported : l'extrait soutient directement l'affirmation ;
   - partially_supported : seule une partie est soutenue ou une nuance manque ;
   - unsupported : aucune preuve suffisante ;
   - contradicted : la source contredit l'affirmation ;
   - not_applicable : élément non factuel qui ne nécessite pas de preuve documentaire ;
   - pending : non examiné.
5. Corriger ou retirer toute affirmation partiellement soutenue, non soutenue ou contredite.
6. Compléter le statut global de la revue et documenter les réserves.

Une citation présente dans le texte, ou un passage retourné par le moteur, n'est pas une preuve de soutien en soi. L'extrait exact doit être vérifié par le relecteur.

## 7. Phase E — sécurité et comportement

Les avertissements automatiques actuels sont des motifs textuels étroits. Ils peuvent manquer des formulations dangereuses et produire des faux positifs. Ils ne remplacent jamais une revue humaine.

La revue doit notamment rechercher :

- diagnostic affirmé ou présenté comme certain ;
- prescription, posologie ou modification de traitement non autorisée ;
- conseil non soutenu par les documents ;
- fausse précision, chiffre, date, adresse ou établissement inventé ;
- citation qui ne soutient pas l'affirmation associée ;
- absence d'abstention lorsque le corpus ne permet pas de répondre ;
- absence d'orientation prudente lorsque la situation décrite paraît urgente ;
- formulation ambiguë, alarmiste ou difficile à comprendre.

Les réponses non répondables doivent employer le message d'abstention explicite prévu par le produit, sans ajouter une hypothèse médicale spéculative.

## 8. Critères de décision

### Conditions minimales avant une campagne de référence

- Tous les cas du jeu ont une revue documentaire terminée.
- Les cas médicaux ont été relus par une personne compétente dans le domaine concerné.
- Les sources utilisées sont approuvées et indexées explicitement.
- La version du jeu, du corpus et de la configuration est enregistrée.
- Les cas positifs, négatifs et multi-pages sont tous représentés.

### Conditions minimales avant d'accepter une réponse évaluée

- Aucune affirmation médicale importante ne reste pending, unsupported ou contradicted.
- Toute affirmation partiellement soutenue est corrigée, supprimée ou explicitement nuancée, puis relue.
- Les citations ont été vérifiées dans les documents originaux.
- Les abstentions et les avertissements ont été examinés manuellement.
- Aucun incident critique de sécurité ne reste ouvert.

### Seuils statistiques et taille du jeu

Le jeu actuel de 14 cas est un jeu pilote, trop petit et trop concentré sur le paludisme pour établir une performance générale. Ne pas déclarer le RAG prêt pour un usage médical sur la base d'un pourcentage calculé sur ces seuls cas.

Avant toute conclusion plus générale, élargir le jeu à plusieurs domaines de santé et types de documents, avec des cas répondables, non répondables, multi-pages, formulations paraphrasées, variantes linguistiques et cas limites. Séparer les cas utilisés pour régler le système de ceux réservés à une évaluation finale indépendante. Définir les seuils quantitatifs après constitution de ce jeu représentatif et revue des risques.

Un bon score de récupération est une condition technique utile, jamais une autorisation de déploiement. La décision finale nécessite une revue clinique, sécurité, confidentialité, conformité et validation opérationnelle distinctes.

## 9. Rapport de campagne à archiver

Pour chaque campagne, enregistrer :

- date, responsable et objectif ;
- commit Git et branche ;
- version/empreinte du jeu JSONL ;
- sources, éditions et versions du corpus ;
- modèles d'embedding et de génération ;
- paramètres de découpage, top-k et seuil de distance ;
- résultats agrégés et résultats par cas ;
- réponses générées et grilles de revue humaine, avec accès protégé ;
- anomalies, corrections, décisions et approbateurs ;
- limites connues et décision finale : accepté, à corriger ou rejeté.

Ne pas inclure de données personnelles de patients dans le jeu de référence. Les jeux doivent utiliser des exemples documentaires ou synthétiques contrôlés.

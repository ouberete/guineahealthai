# Gouvernance des sources médicales

## Objectif et règle de sécurité

Les documents sont des références documentaires, pas des vérités automatiquement fiables. Aucun document ne doit alimenter les réponses de Guinea Health AI avant une revue humaine et une approbation explicite. Le modèle génératif ne valide jamais une source.

Le prototype ne doit pas être ouvert au public sur la seule base de ce workflow technique. La validation clinique, juridique/réglementaire et sécurité reste obligatoire avant tout pilote.

## Cycle de vie

1. **Brouillon** : document créé et contenu préparé. Il n'est pas visible dans l'API publique et n'est pas indexé.
2. **En revue** : un membre de l'équipe soumet le document. La revue doit vérifier l'organisme émetteur, l'URL ou la référence, la version, la date, la langue, le contexte d'application et l'actualité des recommandations. L'action d'approbation refuse les documents sans organisme émetteur ou sans contenu.
3. **Approuvé** : un compte disposant de la permission Django `core.can_approve_medical_sources` approuve le document. Le validateur et la date sont enregistrés. Seuls les documents approuvés sont exposés dans les métadonnées publiques et indexés.
4. **Rejeté** : le document n'est pas utilisé. Il peut être corrigé puis soumis de nouveau.
5. **Archivé** : le document est retiré du corpus actif. L'archivage est préférable à la suppression afin de préserver l'historique.

Le contenu d'un document approuvé est en lecture seule dans l'administration. Pour changer substantiellement un document approuvé, créer une nouvelle version comme nouveau document, puis la soumettre au cycle de revue. Archiver l'ancienne version après décision du validateur.

## Rôles Django

- **Équipe éditoriale** : compte staff avec les permissions de consultation/modification nécessaires pour préparer les brouillons et les soumettre en revue. Elle ne reçoit pas la permission d'approbation.
- **Validateur médical** : compte staff auquel la permission `Peut approuver ou rejeter les sources médicales` est attribuée, idéalement via un groupe Django dédié nommé « Validateurs médicaux ».
- **Administration technique** : gère l'application et les comptes. Ne pas utiliser un compte superutilisateur pour les opérations quotidiennes de revue. Django accorde par défaut toutes les permissions aux superutilisateurs ; ce compte doit donc être protégé et réservé à l'administration exceptionnelle.

Après migration, créer le groupe dans Django Admin > Authentification et autorisations > Groupes, puis lui attribuer la permission personnalisée de l'application Core. Ajouter uniquement les professionnels autorisés à ce groupe. Le statut du compte ou le titre de « staff » ne suffit pas à donner la permission de validation.

## Traçabilité

Chaque transition effectuée par les actions de l'administration crée un événement non modifiable dans `SourceReviewEvent`, avec :
- source concernée ;
- acteur (conservé comme référence si le compte existe encore) ;
- action et statut avant/après ;
- notes de revue disponibles au moment de la transition ;
- date/heure.

La suppression des sources et des événements est désactivée dans l'administration. Les événements constituent une piste d'audit applicative, mais ne remplacent pas un journal d'audit de sécurité centralisé et protégé contre les administrateurs système.

## Import PDF (prototype)

La commande `import_source_pdf` accepte un chemin local accessible depuis le conteneur backend. Elle vérifie la signature PDF, la taille (25 Mio maximum), le nombre de pages (500 maximum), le chiffrement et la possibilité d'extraire au moins 200 caractères. Elle calcule un SHA-256, conserve le PDF original sous `MEDIA_ROOT/medical_sources/`, enregistre le texte avec des marqueurs de page et crée une source au statut **brouillon**. Un même fichier (SHA-256 identique) ne peut pas être importé deux fois.

Exemple depuis le dossier du projet, après avoir placé le fichier dans `./imports/guide.pdf` sur l'hôte (ce dossier est monté en lecture seule dans le conteneur) sur l'hôte (ce dossier est monté en lecture seule dans le conteneur) :

```bash
docker-compose exec backend python manage.py import_source_pdf \
  --file /imports/guide.pdf \
  --title "Guide de prévention" \
  --organization "Organisation éditrice" \
  --url "https://exemple.org/guide" \
  --topic "Prévention" \
  --language fr \
  --document-version "2026"
```

Le dossier local `./imports/` est monté dans le conteneur sous `/imports` en lecture seule. Ne pas ajouter les PDF médicaux au dépôt Git.

**Limites :** l'OCR n'est pas activé ; les PDF scannés ou protégés sont refusés. L'extraction doit être relue visuellement page par page avant soumission. Le fichier original et le dossier `media/` doivent être sauvegardés et protégés en production ; aucun endpoint public d'upload n'est exposé.

## Import et indexation

Le contenu doit provenir d'une source légitime et traçable. Conserver la référence originale, l'organisme, le titre, la langue, la version et la date de publication. Vérifier les droits de reproduction et les conditions d'utilisation avant d'importer un document complet.

Procédure prototype :
1. Créer un document en brouillon dans Django Admin.
2. Renseigner les métadonnées et le texte extrait, en vérifiant l'exactitude de l'extraction.
3. Soumettre en revue.
4. Faire contrôler le document par un validateur médical habilité.
5. Approuver uniquement si les métadonnées, la qualité et l'actualité du document sont satisfaisantes.
6. Lancer `python manage.py index_approved_sources` après approbation.
7. Contrôler les chunks et tester des questions dont les réponses sont explicitement présentes dans les passages.

La commande d'indexation ne doit traiter que les documents approuvés avec un contenu non vide. L'action d'archivage supprime les passages vectorisés de la source afin qu'ils ne puissent plus être récupérés.


## Pertinence de la recherche documentaire

La recherche vectorielle applique un plafond de distance cosinus via `RAG_MAX_COSINE_DISTANCE` (valeur initiale prototype : `0.55`). Une distance plus faible indique un rapprochement vectoriel plus fort. Les passages au-delà du plafond sont exclus ; si aucun passage ne reste, l'assistant doit s'abstenir de répondre.

Cette valeur est un garde-fou technique provisoire, pas un seuil validé pour des décisions de santé. Elle doit être calibrée sur un jeu de questions représentatif, avec des passages pertinents et hors sujet vérifiés par des personnes compétentes, avant tout pilote. Le contrôle des identifiants de citation confirme seulement que les références existent dans le contexte fourni ; il ne prouve pas que chaque affirmation est correctement étayée.

## Limites connues avant pilote

- L'import PDF est disponible par commande de gestion ; l'OCR, l'extraction par lots et la validation automatique des métadonnées ne sont pas activés.
- L'action d'archivage de l'administration supprime les passages vectorisés associés à la source ; ce comportement doit rester couvert par les tests.
- Le journal d'événements est applicatif et ne constitue pas un audit inviolable.
- Les rôles doivent être configurés et testés dans chaque environnement.
- La revue doit être effectuée par des professionnels de santé compétents pour le contexte guinéen.
- Une procédure de gestion des versions, de révision périodique, de retrait urgent et de correction doit être définie.

Ne pas importer de données de patients réels dans le corpus de développement.

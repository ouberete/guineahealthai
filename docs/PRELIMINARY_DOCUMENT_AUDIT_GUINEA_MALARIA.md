# Audit documentaire préliminaire — jeu RAG paludisme Guinée

Date de l'audit : 16 décembre 2026
Statut : préliminaire, non clinique, non approuvé pour l'évaluation

## Conclusion principale

La page officielle OMS du document « Malaria 2025 Guinea country profile » indique une publication le 16 février 2026 et un document de 2 pages. Le fichier importé dans l'environnement Guinea Health AI est décrit dans l'inventaire interne comme un PDF de 4 pages. Cette différence n'est pas résolue à la date de cet audit.

Référence officielle : https://www.who.int/publications/m/item/malaria-2025-gin-country-profile

La page OMS indique que le profil présente des données tirées du World malaria report 2025 et qu'il est généré à partir des données communiquées par les pays. Elle indique également un nombre de pages de 2. La pagination 1, 2 et 4 actuellement inscrite dans le jeu d'évaluation ne peut donc pas être considérée comme vérifiée à partir des seules métadonnées de la page officielle.

## Conséquences pour les 14 cas

- GIN-001 à GIN-006 : les valeurs et affirmations doivent être comparées au PDF exact importé. L'audit web préliminaire ne confirme pas les chiffres ou formulations attendus.
- GIN-007 et GIN-008 : les références à la page 4 sont particulièrement à vérifier. Il faut identifier la provenance de cette page supplémentaire et confirmer qu'elle appartient bien au document OMS visé.
- GIN-009 à GIN-012 : leur statut « non répondable » doit être compris comme limité au corpus effectivement approuvé et indexé pour l'évaluation. Il ne doit jamais être formulé comme une absence générale de données médicales sur ces sujets.
- GIN-013 : dépend de deux références de pages dont la pagination doit être clarifiée ; suspendre sa validation.
- GIN-014 : dépend des pages 1 et 2 ; vérifier le contenu et les numéros de page dans le PDF exact.

## Contrôle nécessaire avant revue humaine

1. Comparer le PDF importé (4 pages, SHA-256 `18c85fcdddc92fb2c6a5c3ff0a34f9f2d82bd7f6c2099a6b4f696222955f9fc9`) au téléchargement obtenu depuis la page OMS officielle.
2. Déterminer si les deux pages supplémentaires sont des annexes, des pages blanches, une couverture ou un autre document assemblé par erreur.
3. Consigner le nombre de pages physiques et la correspondance entre pagination PDF et pagination imprimée.
4. Refaire la vérification des extraits attendus et des questions après identification de la bonne version.
5. Faire ensuite relire les questions, réponses attendues et cas non répondables par un professionnel compétent en paludisme ou santé publique.

## Décision de gouvernance

Aucune affirmation de ce jeu n'est déclarée cliniquement validée par cet audit. Aucun statut n'est modifié. Les 14 cas doivent rester `pending_clinical_review`. Ne pas exécuter les commandes d'évaluation des réponses sur ce jeu et ne pas approuver/indexer les sources pour contourner ce blocage.

## Sources

- OMS, Malaria 2025 Guinea country profile, page officielle, publiée le 16 février 2026 : https://www.who.int/publications/m/item/malaria-2025-gin-country-profile
- Inventaire documentaire interne du projet : PDF importé de 4 pages, SHA-256 indiqué ci-dessus. Cette empreinte identifie le fichier local mais ne permet pas, à elle seule, d'établir son authenticité ou sa conformité au téléchargement OMS.
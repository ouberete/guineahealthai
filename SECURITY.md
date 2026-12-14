# Politique de sécurité

## Signalement
Ne publiez pas de vulnérabilité exploitable dans une issue publique. Contactez les mainteneurs par un canal privé.

## Principes
- Ne jamais committer de secrets, clés API, mots de passe ou données de santé réelles.
- Utiliser des variables d'environnement et des secrets distincts par environnement.
- Limiter les permissions au strict nécessaire.
- Protéger les endpoints d'administration et les opérations de validation.
- Éviter de stocker des données médicales identifiantes dans les logs.
- Maintenir les dépendances et images de conteneurs à jour.
- Sauvegarder les données et tester régulièrement la restauration.

## Données de santé
Utiliser exclusivement des données fictives ou dûment autorisées dans les environnements de développement et de test. La politique de conservation, de suppression et d'accès doit être définie avant tout pilote.

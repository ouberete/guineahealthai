# Parcours de compte — Guinea Health AI

## Interfaces disponibles

| Route | Écran | Accès |
|---|---|---|
| `/` | Page d'accueil publique | Public |
| `/assistant` | Assistant santé conversationnel | Public |
| `/inscription` | Création de compte | Public |
| `/connexion` | Connexion | Public |
| `/profil` | Consultation et modification du profil | Compte connecté |
| `/profil/mot-de-passe` | Changement du mot de passe | Compte connecté |

Les échanges de l'assistant restent en mémoire dans l'onglet et ne sont pas enregistrés automatiquement dans le compte. La connexion ne signifie donc pas que l'historique médical est conservé.

## API de compte

- `GET /api/auth/csrf/` : initialise le cookie CSRF.
- `POST /api/auth/register/` : crée un compte et ouvre une session.
- `POST /api/auth/login/` : ouvre une session.
- `POST /api/auth/logout/` : ferme la session.
- `GET /api/auth/me/` : retourne le profil connecté.
- `PATCH /api/auth/me/` : met à jour le prénom, le nom et l'adresse e-mail.
- `POST /api/auth/password/` : vérifie le mot de passe actuel et change le mot de passe.

## Sécurité actuellement prévue

- Authentification Django par session, sans jeton stocké dans le navigateur.
- Protection CSRF sur l'inscription, la connexion et les opérations authentifiées.
- Cookies de session HttpOnly et SameSite=Lax.
- Cookies Secure activés par défaut lorsque `DEBUG=False` ; variables `SESSION_COOKIE_SECURE` et `CSRF_COOKIE_SECURE` configurables.
- Limitation des tentatives de connexion à 10 par heure et des créations de compte à 5 par heure, par IP selon le mécanisme de throttling DRF.
- Validation Django des mots de passe : longueur minimale de 10 caractères, mots de passe courants et numériques refusés.
- Les routes de profil sont protégées par un guard Angular et les API vérifient l'authentification côté serveur.

## Limites connues avant pilote

- Pas encore de vérification d'adresse e-mail.
- Pas encore de procédure de réinitialisation du mot de passe oublié.
- Pas de suppression autonome du compte ni de gestion de consentement complète.
- Pas de persistance de l'historique de santé : cette absence est volontaire dans cette version.
- Les cookies Secure et la configuration des domaines doivent être vérifiés sur le vrai environnement HTTPS avant déploiement.

Les fonctions de compte ne constituent pas une certification de sécurité. Un audit de sécurité et une politique de confidentialité/conservation restent nécessaires avant un pilote public.
# Parcours de compte — Guinea Health AI

## Interfaces disponibles

| Route | Écran | Accès |
|---|---|---|
| `/` | Page d'accueil publique | Public |
| `/assistant` | Assistant santé conversationnel | Public |
| `/inscription` | Création de compte avec confirmation e-mail | Public |
| `/email/verification` | Confirmation de l'adresse e-mail | Lien reçu par e-mail |
| `/connexion` | Connexion | Public |
| `/profil` | Consultation et modification du profil | Compte connecté |
| `/profil/mot-de-passe` | Changement du mot de passe | Compte connecté |

Les échanges de l'assistant restent en mémoire dans l'onglet et ne sont pas enregistrés automatiquement dans le compte. La connexion ne signifie donc pas que l'historique médical est conservé.

## API de compte

- `GET /api/auth/csrf/` : initialise le cookie CSRF.
- `POST /api/auth/register/` : crée un compte en attente de confirmation et envoie un lien e-mail.
- `POST /api/auth/email/verify/` : confirme l'adresse et active le compte.
- `POST /api/auth/email/resend/` : renvoie le lien de confirmation avec une réponse non révélatrice.
- `POST /api/auth/login/` : ouvre une session.
- `POST /api/auth/logout/` : ferme la session.
- `GET /api/auth/me/` : retourne le profil connecté.
- `PATCH /api/auth/me/` : met à jour le prénom, le nom et l'adresse e-mail.
- `POST /api/auth/password/` : vérifie le mot de passe actuel et change le mot de passe.
- `POST /api/auth/password/reset/` : demande un lien de réinitialisation sans révéler si l'adresse existe.
- `POST /api/auth/password/reset/confirm/` : vérifie le lien temporaire et définit un nouveau mot de passe.

## Sécurité actuellement prévue

- Authentification Django par session, sans jeton stocké dans le navigateur.
- Protection CSRF sur l'inscription, la connexion, la vérification d'adresse et les opérations de compte.
- Les nouveaux comptes ne peuvent pas ouvrir de session avant la confirmation de l'adresse e-mail.
- Les liens de confirmation et de réinitialisation utilisent des signatures distinctes, sont signés par Django et expirent selon `PASSWORD_RESET_TIMEOUT`.
- Cookies de session HttpOnly et SameSite=Lax.
- Cookies Secure activés par défaut lorsque `DEBUG=False` ; variables `SESSION_COOKIE_SECURE` et `CSRF_COOKIE_SECURE` configurables.
- Limitation des tentatives de connexion à 10 par heure, des créations de compte à 5 par heure et des demandes de réinitialisation/renvoi de confirmation à 5 par heure, par IP selon le mécanisme de throttling DRF.
- Validation Django des mots de passe : longueur minimale de 10 caractères, mots de passe courants et numériques refusés.
- Les routes de profil sont protégées par un guard Angular et les API vérifient l'authentification côté serveur.

## Limites connues avant pilote

- Pas de suppression autonome du compte ni de gestion de consentement complète.
- Pas de persistance de l'historique de santé : cette absence est volontaire dans cette version.
- Les cookies Secure et la configuration des domaines doivent être vérifiés sur le vrai environnement HTTPS avant déploiement.

## Configuration e-mail

Le backend utilise le service d'e-mail Django. En local, si `EMAIL_HOST` est vide, les messages sont écrits dans la console du conteneur. Pour l'envoi réel, définir `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` ou `EMAIL_USE_SSL`, `DEFAULT_FROM_EMAIL` et `SITE_URL` dans l'environnement du déploiement. Ne jamais versionner les identifiants SMTP. `SITE_URL` doit être l'URL publique du frontend pour que les liens reçus par e-mail pointent vers le bon domaine.

Les fonctions de compte ne constituent pas une certification de sécurité. Un audit de sécurité et une politique de confidentialité/conservation restent nécessaires avant un pilote public.
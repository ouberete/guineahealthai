import { Routes } from '@angular/router';
import { App } from './app';
import { AuthPage } from './auth-page';
import { PasswordResetPage } from './password-reset-page';
import { EmailVerificationPage } from './email-verification-page';
import { HomePage } from './home-page';
import { PasswordPage } from './password-page';
import { ProfilePage } from './profile-page';
import { SourceLibraryPage } from './source-library-page';
import { DocumentManagementPage } from './document-management-page';
import { adminGuard } from './admin.guard';
import { authGuard } from './auth.guard';

export const routes: Routes = [
  { path: '', component: HomePage, title: 'Guinea Health AI — Accueil' },
  { path: 'assistant', component: App, canActivate: [authGuard], data: { next: '/assistant' }, title: 'Assistant santé — Guinea Health AI' },
  { path: 'sources', component: SourceLibraryPage, canActivate: [adminGuard], data: { next: '/sources' }, title: 'Sources de référence — Guinea Health AI' },
  { path: 'gestion/documents', component: DocumentManagementPage, canActivate: [adminGuard], title: 'Gestion documentaire — Guinea Health AI' },
  { path: 'connexion', component: AuthPage, data: { mode: 'login' }, title: 'Connexion — Guinea Health AI' },
  { path: 'inscription', component: AuthPage, data: { mode: 'register' }, title: 'Créer un compte — Guinea Health AI' },
  { path: 'email/verification', component: EmailVerificationPage, title: 'Confirmer mon adresse — Guinea Health AI' },
  { path: 'mot-de-passe/oublie', component: PasswordResetPage, title: 'Mot de passe oublié — Guinea Health AI' },
  { path: 'mot-de-passe/reinitialiser', component: PasswordResetPage, title: 'Réinitialiser le mot de passe — Guinea Health AI' },
  { path: 'profil', component: ProfilePage, canActivate: [authGuard], title: 'Mon profil — Guinea Health AI' },
  { path: 'profil/mot-de-passe', component: PasswordPage, canActivate: [authGuard], title: 'Sécurité du compte — Guinea Health AI' },
  { path: '**', redirectTo: '' },
];

import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-password-reset-page',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './password-reset-page.html',
  styleUrl: './auth-page.scss',
})
export class PasswordResetPage {
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  readonly isConfirm = this.route.snapshot.routeConfig?.path === 'mot-de-passe/reinitialiser';
  readonly email = signal('');
  readonly password = signal('');
  readonly confirmation = signal('');
  readonly error = signal('');
  readonly success = signal('');
  readonly busy = signal(false);

  submit(): void {
    if (this.busy()) return;
    this.error.set('');
    this.success.set('');
    if (this.isConfirm && this.password() !== this.confirmation()) {
      this.error.set('Les deux mots de passe ne correspondent pas.');
      return;
    }

    this.busy.set(true);
    const request = this.isConfirm
      ? this.auth.confirmPasswordReset({
          uid: this.route.snapshot.queryParamMap.get('uid') ?? '',
          token: this.route.snapshot.queryParamMap.get('token') ?? '',
          new_password: this.password(),
        })
      : this.auth.requestPasswordReset(this.email().trim());

    request.subscribe({
      next: (response) => {
        this.busy.set(false);
        this.success.set(response.detail);
        if (this.isConfirm) {
          this.password.set('');
          this.confirmation.set('');
        }
      },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        const detail = err.error?.detail;
        const fields = err.error && typeof err.error === 'object'
          ? Object.values(err.error).flat().filter((value) => typeof value === 'string')
          : [];
        this.error.set(
          (typeof detail === 'string' ? detail : fields[0] as string) ||
          'Une erreur est survenue. Réessayez dans quelques instants.',
        );
      },
    });
  }
}

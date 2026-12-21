import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-auth-page',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './auth-page.html',
  styleUrl: './auth-page.scss',
})
export class AuthPage {
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  readonly mode = this.route.snapshot.data['mode'] as 'login' | 'register';
  readonly firstName = signal('');
  readonly lastName = signal('');
  readonly email = signal('');
  readonly password = signal('');
  readonly error = signal('');
  readonly success = signal('');
  readonly busy = signal(false);
  readonly resendBusy = signal(false);

  get isRegister(): boolean { return this.mode === 'register'; }

  submit(): void {
    if (this.busy()) return;
    this.error.set('');
    this.success.set('');
    this.busy.set(true);

    if (this.isRegister) {
      this.auth.register({
        first_name: this.firstName().trim(),
        last_name: this.lastName().trim(),
        email: this.email().trim(),
        password: this.password(),
      }).subscribe({
        next: (response) => {
          this.busy.set(false);
          this.success.set(response.detail);
          this.password.set('');
        },
        error: (err: HttpErrorResponse) => this.handleSubmitError(err),
      });
      return;
    }

    this.auth.login({
      email: this.email().trim(),
      password: this.password(),
    }).subscribe({
      next: () => {
        this.busy.set(false);
        const next = this.route.snapshot.queryParamMap.get('next');
        this.router.navigateByUrl(next === '/profil' ? next : '/assistant');
      },
      error: (err: HttpErrorResponse) => this.handleSubmitError(err),
    });
  }

  private handleSubmitError(err: HttpErrorResponse): void {
    this.busy.set(false);
    const detail = err.error?.detail;
    const fields = err.error && typeof err.error === 'object'
      ? Object.values(err.error).flat().filter((value) => typeof value === 'string')
      : [];
    this.error.set(
      (typeof detail === 'string' ? detail : fields[0] as string) ||
      'Une erreur est survenue. Vérifiez les informations saisies puis réessayez.',
    );
  }

  resendVerification(): void {
    if (this.resendBusy() || !this.email().trim()) return;
    this.error.set('');
    this.resendBusy.set(true);
    this.auth.resendVerificationEmail(this.email().trim()).subscribe({
      next: (response) => {
        this.resendBusy.set(false);
        this.success.set(response.detail);
      },
      error: () => {
        this.resendBusy.set(false);
        this.error.set('Le renvoi du message a échoué. Réessayez dans quelques instants.');
      },
    });
  }
}

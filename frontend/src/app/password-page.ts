import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-password-page',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './password-page.html',
  styleUrl: './profile-page.scss',
})
export class PasswordPage {
  private readonly auth = inject(AuthService);
  readonly currentPassword = signal('');
  readonly newPassword = signal('');
  readonly confirmation = signal('');
  readonly message = signal('');
  readonly error = signal('');
  readonly busy = signal(false);

  submit(): void {
    if (this.busy()) return;
    this.message.set('');
    this.error.set('');
    if (this.newPassword() !== this.confirmation()) {
      this.error.set('Les deux nouveaux mots de passe ne correspondent pas.');
      return;
    }
    this.busy.set(true);
    this.auth.changePassword({
      current_password: this.currentPassword(),
      new_password: this.newPassword(),
    }).subscribe({
      next: (response) => {
        this.busy.set(false);
        this.message.set(response.detail);
        this.currentPassword.set('');
        this.newPassword.set('');
        this.confirmation.set('');
      },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        const detail = err.error?.new_password?.[0] || err.error?.current_password?.[0] || err.error?.detail;
        this.error.set(detail || 'Le changement de mot de passe a échoué. Réessayez.');
      },
    });
  }
}

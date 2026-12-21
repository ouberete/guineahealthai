import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-profile-page',
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './profile-page.html',
  styleUrl: './profile-page.scss',
})
export class ProfilePage {
  readonly auth = inject(AuthService);
  readonly firstName = signal('');
  readonly lastName = signal('');
  readonly email = signal('');
  readonly message = signal('');
  readonly error = signal('');
  readonly busy = signal(false);

  constructor() {
    const current = this.auth.user();
    if (current) {
      this.firstName.set(current.first_name);
      this.lastName.set(current.last_name);
      this.email.set(current.email);
    } else {
      this.auth.refresh().subscribe((user) => this.fillProfile(user));
    }
  }

  private fillProfile(user: import('./auth.service').Account | null): void {
    if (!user) return;
    this.firstName.set(user.first_name);
    this.lastName.set(user.last_name);
    this.email.set(user.email);
  }

  save(): void {
    if (this.busy()) return;
    this.busy.set(true);
    this.message.set('');
    this.error.set('');
    this.auth.updateProfile({
      first_name: this.firstName().trim(),
      last_name: this.lastName().trim(),
      email: this.email().trim(),
    }).subscribe({
      next: () => { this.busy.set(false); this.message.set('Vos informations ont été mises à jour.'); },
      error: (err: HttpErrorResponse) => {
        this.busy.set(false);
        this.error.set(err.error?.email?.[0] || 'La mise à jour n’a pas abouti. Vérifiez les informations saisies.');
      },
    });
  }

  logout(): void {
    this.auth.logout().subscribe(() => window.location.assign('/'));
  }
}

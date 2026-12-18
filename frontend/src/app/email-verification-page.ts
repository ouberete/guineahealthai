import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AuthService } from './auth.service';

@Component({
  selector: 'app-email-verification-page',
  imports: [RouterLink],
  templateUrl: './email-verification-page.html',
  styleUrl: './auth-page.scss',
})
export class EmailVerificationPage implements OnInit {
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);
  readonly busy = signal(true);
  readonly success = signal('');
  readonly error = signal('');

  ngOnInit(): void {
    const uid = this.route.snapshot.queryParamMap.get('uid') ?? '';
    const token = this.route.snapshot.queryParamMap.get('token') ?? '';
    if (!uid || !token) {
      this.busy.set(false);
      this.error.set('Le lien de confirmation est incomplet.');
      return;
    }
    this.auth.verifyEmail({ uid, token }).subscribe({
      next: (response) => {
        this.busy.set(false);
        this.success.set(response.detail);
      },
      error: (err) => {
        this.busy.set(false);
        this.error.set(
          err.error?.detail ?? 'Ce lien de confirmation est invalide ou a expiré.',
        );
      },
    });
  }
}

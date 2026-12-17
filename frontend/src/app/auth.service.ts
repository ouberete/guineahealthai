import { HttpClient } from '@angular/common/http';
import { inject, Injectable, signal } from '@angular/core';
import { Observable, catchError, map, of, switchMap, tap } from 'rxjs';

export type Account = {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  date_joined: string;
  is_staff: boolean;
};

type AccountResponse = { user: Account };

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  readonly user = signal<Account | null>(null);
  readonly loading = signal(false);

  refresh(): Observable<Account | null> {
    this.loading.set(true);
    return this.http.get<{ csrfToken: string }>('/api/auth/csrf/').pipe(
      switchMap(() => this.http.get<AccountResponse>('/api/auth/me/')),
      map((response) => response.user),
      catchError(() => of(null)),
      tap((user) => this.user.set(user)),
      tap(() => this.loading.set(false)),
    );
  }

  register(data: { first_name: string; last_name: string; email: string; password: string }) {
    return this.withCsrf(() =>
      this.http.post<{ detail: string }>('/api/auth/register/', data),
    );
  }

  login(data: { email: string; password: string }) {
    return this.withCsrf(() =>
      this.http.post<AccountResponse>('/api/auth/login/', data).pipe(
        tap((response) => this.user.set(response.user)),
      ),
    );
  }

  logout() {
    return this.withCsrf(() =>
      this.http.post<void>('/api/auth/logout/', {}).pipe(
        tap(() => this.user.set(null)),
      ),
    );
  }

  updateProfile(data: Partial<Pick<Account, 'first_name' | 'last_name' | 'email'>>) {
    return this.http.patch<AccountResponse>('/api/auth/me/', data).pipe(
      tap((response) => this.user.set(response.user)),
    );
  }

  verifyEmail(data: { uid: string; token: string }) {
    return this.withCsrf(() =>
      this.http.post<{ detail: string }>('/api/auth/email/verify/', data),
    );
  }

  resendVerificationEmail(email: string) {
    return this.withCsrf(() =>
      this.http.post<{ detail: string }>('/api/auth/email/resend/', { email }),
    );
  }

  requestPasswordReset(email: string) {
    return this.withCsrf(() =>
      this.http.post<{ detail: string }>('/api/auth/password/reset/', { email }),
    );
  }

  confirmPasswordReset(data: { uid: string; token: string; new_password: string }) {
    return this.withCsrf(() =>
      this.http.post<{ detail: string }>('/api/auth/password/reset/confirm/', data),
    );
  }

  changePassword(data: { current_password: string; new_password: string }) {
    return this.http.post<{ detail: string }>('/api/auth/password/', data);
  }

  private withCsrf<T>(request: () => Observable<T>): Observable<T> {
    return this.http.get<{ csrfToken: string }>('/api/auth/csrf/').pipe(
      switchMap(() => request()),
    );
  }
}

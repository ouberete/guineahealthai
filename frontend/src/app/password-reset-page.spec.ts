import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { of, throwError } from 'rxjs';
import { PasswordResetPage } from './password-reset-page';
import { AuthService } from './auth.service';

describe('PasswordResetPage', () => {
  let auth: {
    requestPasswordReset: ReturnType<typeof vi.fn>;
    confirmPasswordReset: ReturnType<typeof vi.fn>;
  };

  async function setup(path: string, params: Record<string, string> = {}) {
    auth = {
      requestPasswordReset: vi.fn(),
      confirmPasswordReset: vi.fn(),
    };
    await TestBed.configureTestingModule({
      imports: [PasswordResetPage],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: auth },
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: {
              routeConfig: { path },
              queryParamMap: { get: (key: string) => params[key] ?? null },
            },
          },
        },
      ],
    }).compileComponents();
    return TestBed.createComponent(PasswordResetPage).componentInstance;
  }

  it('requests a reset link with a trimmed email address', async () => {
    const page = await setup('mot-de-passe/oublie');
    auth.requestPasswordReset.mockReturnValue(of({ detail: 'Si le compte existe, un e-mail sera envoyé.' }));
    page.email.set(' user@example.com ');

    page.submit();

    expect(auth.requestPasswordReset).toHaveBeenCalledWith('user@example.com');
    expect(page.success()).toContain('e-mail');
    expect(page.busy()).toBe(false);
  });

  it('rejects mismatched passwords without calling the API', async () => {
    const page = await setup('mot-de-passe/reinitialiser', { uid: 'abc', token: 'valid' });
    page.password.set('new-password-123');
    page.confirmation.set('different-password');

    page.submit();

    expect(auth.confirmPasswordReset).not.toHaveBeenCalled();
    expect(page.error()).toContain('ne correspondent pas');
    expect(page.busy()).toBe(false);
  });

  it('confirms the reset and clears password fields on success', async () => {
    const page = await setup('mot-de-passe/reinitialiser', { uid: 'abc', token: 'valid' });
    auth.confirmPasswordReset.mockReturnValue(of({ detail: 'Mot de passe réinitialisé.' }));
    page.password.set('new-password-123');
    page.confirmation.set('new-password-123');

    page.submit();

    expect(auth.confirmPasswordReset).toHaveBeenCalledWith({
      uid: 'abc',
      token: 'valid',
      new_password: 'new-password-123',
    });
    expect(page.success()).toBe('Mot de passe réinitialisé.');
    expect(page.password()).toBe('');
    expect(page.confirmation()).toBe('');
    expect(page.busy()).toBe(false);
  });

  it('shows an API error and releases the busy state', async () => {
    const page = await setup('mot-de-passe/oublie');
    auth.requestPasswordReset.mockReturnValue(throwError(() => ({ error: { detail: 'Une erreur est survenue.' } })));
    page.email.set('user@example.com');

    page.submit();

    expect(page.error()).toBe('Une erreur est survenue.');
    expect(page.busy()).toBe(false);
  });
});

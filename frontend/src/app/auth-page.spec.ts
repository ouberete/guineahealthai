import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { ActivatedRoute, Router } from '@angular/router';
import { of, throwError } from 'rxjs';
import { AuthPage } from './auth-page';
import { AuthService } from './auth.service';

describe('AuthPage', () => {
  let auth: {
    register: ReturnType<typeof vi.fn>;
    login: ReturnType<typeof vi.fn>;
    resendVerificationEmail: ReturnType<typeof vi.fn>;
  };
  let router: { navigateByUrl: ReturnType<typeof vi.fn> };

  async function setup(mode: 'login' | 'register', next: string | null = null) {
    auth = {
      register: vi.fn(),
      login: vi.fn(),
      resendVerificationEmail: vi.fn(),
    };
    router = { navigateByUrl: vi.fn() };

    await TestBed.configureTestingModule({
      imports: [AuthPage],
      providers: [
        { provide: AuthService, useValue: auth },
        { provide: Router, useValue: router },
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: {
              data: { mode },
              queryParamMap: { get: (key: string) => key === 'next' ? next : null },
            },
          },
        },
      ],
    }).compileComponents();

    return TestBed.createComponent(AuthPage).componentInstance;
  }

  it('registers with trimmed identity fields and clears the password after success', async () => {
    const page = await setup('register');
    auth.register.mockReturnValue(of({ detail: 'Un e-mail de confirmation a été envoyé.' }));
    page.firstName.set('  Aïssatou ');
    page.lastName.set(' Diallo  ');
    page.email.set('  aissatou@example.com ');
    page.password.set('mot-de-passe-solide');

    page.submit();

    expect(auth.register).toHaveBeenCalledWith({
      first_name: 'Aïssatou',
      last_name: 'Diallo',
      email: 'aissatou@example.com',
      password: 'mot-de-passe-solide',
    });
    expect(page.success()).toContain('confirmation');
    expect(page.password()).toBe('');
    expect(page.busy()).toBe(false);
  });

  it('shows the registration error and releases the busy state', async () => {
    const page = await setup('register');
    auth.register.mockReturnValue(throwError(() => ({
      error: { detail: 'Cette adresse e-mail est déjà utilisée.' },
    })));
    page.email.set('user@example.com');
    page.password.set('mot-de-passe-solide');

    page.submit();

    expect(page.error()).toContain('déjà utilisée');
    expect(page.busy()).toBe(false);
  });

  it('redirects a successful login to the requested profile only', async () => {
    const page = await setup('login', '/profil');
    auth.login.mockReturnValue(of({ user: { id: 1 } }));
    page.email.set('user@example.com');
    page.password.set('secret');

    page.submit();

    expect(auth.login).toHaveBeenCalledWith({ email: 'user@example.com', password: 'secret' });
    expect(router.navigateByUrl).toHaveBeenCalledWith('/profil');
    expect(page.busy()).toBe(false);
  });

  it('sends the verification email again for the entered address', async () => {
    const page = await setup('register');
    auth.resendVerificationEmail.mockReturnValue(of({ detail: 'Un nouvel e-mail a été envoyé.' }));
    page.email.set(' user@example.com ');

    page.resendVerification();

    expect(auth.resendVerificationEmail).toHaveBeenCalledWith('user@example.com');
    expect(page.success()).toContain('nouvel e-mail');
    expect(page.resendBusy()).toBe(false);
  });
});

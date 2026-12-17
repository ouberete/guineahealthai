import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { of, throwError } from 'rxjs';
import { EmailVerificationPage } from './email-verification-page';
import { AuthService } from './auth.service';

describe('EmailVerificationPage', () => {
  let auth: { verifyEmail: ReturnType<typeof vi.fn> };

  async function setup(params: Record<string, string>) {
    auth = { verifyEmail: vi.fn() };
    await TestBed.configureTestingModule({
      imports: [EmailVerificationPage],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: auth },
        {
          provide: ActivatedRoute,
          useValue: {
            snapshot: {
              queryParamMap: { get: (key: string) => params[key] ?? null },
            },
          },
        },
      ],
    }).compileComponents();
    return TestBed.createComponent(EmailVerificationPage).componentInstance;
  }

  it('verifies the address using the uid and token from the link', async () => {
    auth = { verifyEmail: vi.fn().mockReturnValue(of({ detail: 'Adresse confirmée.' })) };
    const page = await setup({ uid: 'abc', token: 'valid-token' });
    page.ngOnInit();

    expect(auth.verifyEmail).toHaveBeenCalledWith({ uid: 'abc', token: 'valid-token' });
    expect(page.success()).toBe('Adresse confirmée.');
    expect(page.busy()).toBe(false);
  });

  it('rejects an incomplete confirmation link without calling the API', async () => {
    const page = await setup({ uid: 'abc' });
    page.ngOnInit();

    expect(auth.verifyEmail).not.toHaveBeenCalled();
    expect(page.error()).toContain('incomplet');
    expect(page.busy()).toBe(false);
  });

  it('displays an expired or invalid link error', async () => {
    const page = await setup({ uid: 'abc', token: 'expired-token' });
    auth.verifyEmail.mockReturnValue(throwError(() => ({ error: { detail: 'Ce lien a expiré.' } })));
    page.ngOnInit();

    expect(page.error()).toBe('Ce lien a expiré.');
    expect(page.busy()).toBe(false);
  });
});

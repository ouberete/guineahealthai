import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { PasswordPage } from './password-page';
import { AuthService } from './auth.service';

describe('PasswordPage', () => {
  let auth: { changePassword: ReturnType<typeof vi.fn> };

  async function setup() {
    auth = { changePassword: vi.fn() };
    await TestBed.configureTestingModule({
      imports: [PasswordPage],
      providers: [provideRouter([]), { provide: AuthService, useValue: auth }],
    }).compileComponents();
    return TestBed.createComponent(PasswordPage).componentInstance;
  }

  it('rejects mismatched confirmation without calling the API', async () => {
    const page = await setup();
    page.currentPassword.set('old-password');
    page.newPassword.set('new-password-123');
    page.confirmation.set('different-password');

    page.submit();

    expect(auth.changePassword).not.toHaveBeenCalled();
    expect(page.error()).toContain('ne correspondent pas');
    expect(page.busy()).toBe(false);
  });

  it('changes the password and clears all password fields on success', async () => {
    const page = await setup();
    auth.changePassword.mockReturnValue(of({ detail: 'Mot de passe modifié.' }));
    page.currentPassword.set('old-password');
    page.newPassword.set('new-password-123');
    page.confirmation.set('new-password-123');

    page.submit();

    expect(auth.changePassword).toHaveBeenCalledWith({
      current_password: 'old-password',
      new_password: 'new-password-123',
    });
    expect(page.message()).toBe('Mot de passe modifié.');
    expect(page.currentPassword()).toBe('');
    expect(page.newPassword()).toBe('');
    expect(page.confirmation()).toBe('');
    expect(page.busy()).toBe(false);
  });

  it('displays an API error and releases the busy state', async () => {
    const page = await setup();
    auth.changePassword.mockReturnValue(throwError(() => ({
      error: { current_password: ['Le mot de passe actuel est incorrect.'] },
    })));
    page.currentPassword.set('wrong-password');
    page.newPassword.set('new-password-123');
    page.confirmation.set('new-password-123');

    page.submit();

    expect(page.error()).toBe('Le mot de passe actuel est incorrect.');
    expect(page.busy()).toBe(false);
  });
});

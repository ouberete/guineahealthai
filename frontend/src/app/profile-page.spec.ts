import { TestBed } from '@angular/core/testing';
import { signal } from '@angular/core';
import { vi } from 'vitest';
import { provideRouter } from '@angular/router';
import { of, throwError } from 'rxjs';
import { ProfilePage } from './profile-page';
import { AuthService, Account } from './auth.service';

describe('ProfilePage', () => {
  const account: Account = {
    id: 1,
    email: 'user@example.com',
    first_name: 'Aïssatou',
    last_name: 'Diallo',
    date_joined: '2026-01-01T00:00:00Z',
    is_staff: false,
  };
  let auth: {
    user: ReturnType<typeof signal<Account | null>>;
    refresh: ReturnType<typeof vi.fn>;
    updateProfile: ReturnType<typeof vi.fn>;
    logout: ReturnType<typeof vi.fn>;
  };

  async function setup() {
    auth = {
      user: signal<Account | null>(account),
      refresh: vi.fn(),
      updateProfile: vi.fn(),
      logout: vi.fn(),
    };
    await TestBed.configureTestingModule({
      imports: [ProfilePage],
      providers: [provideRouter([]), { provide: AuthService, useValue: auth }],
    }).compileComponents();
    return TestBed.createComponent(ProfilePage).componentInstance;
  }

  it('loads the authenticated user information', async () => {
    const page = await setup();
    expect(page.firstName()).toBe('Aïssatou');
    expect(page.lastName()).toBe('Diallo');
    expect(page.email()).toBe('user@example.com');
  });

  it('saves trimmed profile fields and displays confirmation', async () => {
    const page = await setup();
    auth.updateProfile.mockReturnValue(of({ user: account }));
    page.firstName.set('  Aïssatou ');
    page.lastName.set(' Diallo  ');

    page.save();

    expect(auth.updateProfile).toHaveBeenCalledWith({
      first_name: 'Aïssatou',
      last_name: 'Diallo',
      email: 'user@example.com',
    });
    expect(page.message()).toContain('mises à jour');
    expect(page.busy()).toBe(false);
  });

  it('displays an update error and releases the busy state', async () => {
    const page = await setup();
    auth.updateProfile.mockReturnValue(throwError(() => ({
      error: { email: ['Adresse e-mail invalide.'] },
    })));

    page.save();

    expect(page.error()).toBe('Adresse e-mail invalide.');
    expect(page.busy()).toBe(false);
  });
});

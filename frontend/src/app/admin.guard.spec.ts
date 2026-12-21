import { UrlTree, ActivatedRouteSnapshot, Router, RouterStateSnapshot } from '@angular/router';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { firstValueFrom, Observable, of } from 'rxjs';
import { AuthService } from './auth.service';
import { adminGuard } from './admin.guard';

describe('adminGuard', () => {
  const route = { data: { next: '/sources' } } as unknown as ActivatedRouteSnapshot;
  const state = {} as RouterStateSnapshot;

  async function resolve(user: unknown) {
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { refresh: () => of(user) } },
      ],
    });
    const result = TestBed.runInInjectionContext(() => adminGuard(route, state));
    return firstValueFrom(result as Observable<boolean | UrlTree>);
  }

  it('allows staff accounts to open the protected catalogue', async () => {
    expect(await resolve({ id: 1, is_staff: true })).toBe(true);
  });

  it('redirects regular authenticated accounts away from the catalogue', async () => {
    const result = await resolve({ id: 2, is_staff: false });
    expect(result instanceof UrlTree).toBe(true);
    expect(TestBed.inject(Router).serializeUrl(result as UrlTree)).toBe('/');
  });

  it('redirects anonymous visitors to login and preserves the destination', async () => {
    const result = await resolve(null);
    expect(result instanceof UrlTree).toBe(true);
    expect(TestBed.inject(Router).serializeUrl(result as UrlTree)).toContain('/connexion?next=%2Fsources');
  });
});

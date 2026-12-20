import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';
import { AuthService } from './auth.service';

export const authGuard: CanActivateFn = (route) => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.refresh().pipe(
    map((user) => user ? true : router.createUrlTree(['/connexion'], {
      queryParams: { next: route.data['next'] ?? '/profil' },
    })),
  );
};

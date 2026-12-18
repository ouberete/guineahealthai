import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map } from 'rxjs';
import { AuthService } from './auth.service';

export const adminGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.refresh().pipe(
    map((user) => {
      if (!user) return router.createUrlTree(['/connexion'], {
        queryParams: { next: '/gestion/documents' },
      });
      return user.is_staff ? true : router.createUrlTree(['/']);
    }),
  );
};

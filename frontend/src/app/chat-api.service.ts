import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

export type Source = {
  id: string;
  title: string;
  organization?: string;
  url?: string | null;
  version?: string | null;
  reviewed_at?: string | null;
};

export type AskResponse = {
  answer: string;
  sources: Source[];
  grounded: boolean;
};

@Injectable({
  providedIn: 'root',
})
export class ChatApiService {
  private readonly http = inject(HttpClient);

  ask(question: string) {
    return this.http.post<AskResponse>('/api/ask/', { question });
  }
}

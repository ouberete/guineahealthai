import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

export type ApprovedSource = {
  id: string;
  title: string;
  organization: string;
  url: string | null;
  document_type: 'guideline' | 'publication' | 'patient_info' | 'other';
  language: string;
  topic: string;
  summary: string;
  version: string;
  published_at: string | null;
  reviewed_at: string | null;
};

@Injectable({ providedIn: 'root' })
export class SourceLibraryService {
  private readonly http = inject(HttpClient);

  list() {
    return this.http.get<ApprovedSource[]>('/api/sources/');
  }
}

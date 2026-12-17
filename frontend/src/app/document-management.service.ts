import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

export type ProcessingState = {\n  status: 'queued' | 'running' | 'succeeded' | 'failed';\n  step: string;\n  attempts: number;\n  error_message: string;\n  started_at?: string | null;\n  finished_at?: string | null;\n};\n\nexport type ManagedSource = {
  id: string;
  title: string;
  organization: string;
  url: string;
  document_type: string;
  language: string;
  topic: string;
  version: string;
  published_at: string | null;
  status: 'draft' | 'in_review' | 'approved' | 'rejected' | 'archived';
  page_count: number | null;
  chunk_count: number;
  has_extracted_text: boolean;
  has_original_file: boolean;\n  processing?: ProcessingState | null;
  created_at: string;
  updated_at: string;
};

export type UploadDocument = {
  file: File;
  title: string;
  organization: string;
  url?: string;
  document_type: string;
  language: string;
  topic?: string;
  version?: string;
  published_at?: string;
};

@Injectable({ providedIn: 'root' })
export class DocumentManagementService {
  private readonly http = inject(HttpClient);

  list() {
    return this.http.get<ManagedSource[]>('/api/manage/documents/');
  }

  retry(sourceId: string) {\n    return this.http.post<{ detail: string; processing: ProcessingState }>(\n      `/api/manage/documents/${sourceId}/retry/`, {},\n    );\n  }\n\n  upload(document: UploadDocument) {
    const body = new FormData();
    body.append('file', document.file);
    body.append('title', document.title);
    body.append('organization', document.organization);
    body.append('document_type', document.document_type);
    body.append('language', document.language);
    if (document.url) body.append('url', document.url);
    if (document.topic) body.append('topic', document.topic);
    if (document.version) body.append('version', document.version);
    if (document.published_at) body.append('published_at', document.published_at);
    return this.http.post<{ detail: string; source: ManagedSource }>(
      '/api/manage/documents/upload/',
      body,
    );
  }
}

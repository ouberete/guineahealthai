import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';

export type ProcessingState = {
  status: 'queued' | 'running' | 'succeeded' | 'failed';
  step: string;
  attempts: number;
  max_attempts: number;
  error_message: string;
  warnings: string[];
  started_at?: string | null;
  finished_at?: string | null;
};

export type VectorizationState = {
  id: number;
  status: 'queued' | 'running' | 'succeeded' | 'failed';
  model_name: string;
  embedding_dimensions: number;
  batch_size: number;
  total_chunks: number;
  processed_chunks: number;
  attempts: number;
  max_attempts: number;
  error_message: string;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
};

export type ManagedSource = {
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
  vectorized_chunk_count: number;
  vectorization?: VectorizationState | null;
  has_extracted_text: boolean;
  has_original_file: boolean;
  processing?: ProcessingState | null;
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

  vectorize(sourceId: string, batchSize = 8) {
    return this.http.post<{ detail: string; job: VectorizationState }>(
      `/api/manage/documents/${sourceId}/vectorize/`,
      { batch_size: batchSize },
    );
  }

  retry(sourceId: string) {
    return this.http.post<{ detail: string; processing: ProcessingState }>(
      `/api/manage/documents/${sourceId}/retry/`,
      {},
    );
  }

  upload(document: UploadDocument) {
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

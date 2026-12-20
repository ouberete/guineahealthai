import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { interval } from 'rxjs';
import { DocumentManagementService, ManagedSource } from './document-management.service';

@Component({
  selector: 'app-document-management-page',
  imports: [DatePipe, FormsModule, RouterLink],
  templateUrl: './document-management-page.html',
  styleUrl: './document-management-page.scss',
})
export class DocumentManagementPage {
  private readonly documents = inject(DocumentManagementService);
  private readonly destroyRef = inject(DestroyRef);

  protected readonly items = signal<ManagedSource[]>([]);
  protected readonly loading = signal(true);
  protected readonly loadingError = signal('');
  protected readonly uploadError = signal('');
  protected readonly successMessage = signal('');
  protected readonly uploading = signal(false);
  protected readonly selectedFile = signal<File | null>(null);
  protected readonly activeFilter = signal('all');
  protected readonly vectorizingIds = signal<string[]>([]);
  protected readonly vectorizationMessage = signal('');
  protected readonly vectorizationError = signal('');

  protected title = '';
  protected organization = '';
  protected url = '';
  protected documentType = 'guideline';
  protected language = 'fr';
  protected topic = '';
  protected version = '';
  protected publishedAt = '';

  protected readonly filters = [
    { value: 'all', label: 'Tous' },
    { value: 'draft', label: 'Brouillons' },
    { value: 'in_review', label: 'En revue' },
    { value: 'approved', label: 'Approuvés' },
    { value: 'rejected', label: 'Rejetés' },
    { value: 'archived', label: 'Archivés' },
  ];

  constructor() {
    this.load();
    interval(2500).pipe(takeUntilDestroyed(this.destroyRef)).subscribe(() => {
      const hasActiveJob = this.items().some((item) =>
        item.processing?.status === 'queued' ||
        item.processing?.status === 'running' ||
        item.vectorization?.status === 'queued' ||
        item.vectorization?.status === 'running',
      );
      if (hasActiveJob && !this.loading()) this.load(false);
    });
  }

  protected get processingCount(): number {
    return this.items().filter((item) =>
      item.processing?.status === 'queued' || item.processing?.status === 'running',
    ).length;
  }

  protected get approvedCount(): number {
    return this.items().filter((item) => item.status === 'approved').length;
  }

  protected get visibleItems(): ManagedSource[] {
    const filter = this.activeFilter();
    return filter === 'all' ? this.items() : this.items().filter((item) => item.status === filter);
  }

  protected load(showLoading = true): void {
    if (showLoading) this.loading.set(true);
    this.loadingError.set('');
    this.documents.list().subscribe({
      next: (items) => this.items.set(items),
      error: (error: HttpErrorResponse) => {
        this.loadingError.set(error.status === 403
          ? 'Votre compte ne dispose pas des droits nécessaires pour gérer les documents.'
          : error.status === 401
            ? 'Connectez-vous avec un compte administrateur pour accéder à cet espace.'
            : 'Le service documentaire est indisponible. Réessayez dans quelques instants.');
        this.loading.set(false);
      },
      complete: () => this.loading.set(false),
    });
  }

  protected onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0] ?? null;
    this.selectedFile.set(file);
    this.uploadError.set('');
    this.successMessage.set('');
    if (file && file.size > 25 * 1024 * 1024) {
      this.uploadError.set('Le fichier dépasse la limite autorisée de 25 Mio.');
      this.selectedFile.set(null);
      input.value = '';
    }
  }

  protected submitUpload(event: Event): void {
    event.preventDefault();
    const file = this.selectedFile();
    if (!file || !this.title.trim() || !this.organization.trim() || this.uploading()) return;

    this.uploading.set(true);
    this.uploadError.set('');
    this.successMessage.set('');
    this.documents.upload({
      file,
      title: this.title.trim(),
      organization: this.organization.trim(),
      url: this.url.trim(),
      document_type: this.documentType,
      language: this.language.trim(),
      topic: this.topic.trim(),
      version: this.version.trim(),
      published_at: this.publishedAt,
    }).subscribe({
      next: (response) => {
        this.successMessage.set(response.detail);
        this.title = '';
        this.organization = '';
        this.url = '';
        this.topic = '';
        this.version = '';
        this.publishedAt = '';
        this.selectedFile.set(null);
        this.items.update((items) => [response.source, ...items]);
      },
      error: (error: HttpErrorResponse) => {
        const detail = error.error?.detail;
        const fileError = error.error?.file?.[0];
        this.uploadError.set(fileError || detail || 'Le document n’a pas pu être importé.');
        this.uploading.set(false);
      },
      complete: () => this.uploading.set(false),
    });
  }


  protected retryProcessing(item: ManagedSource): void {
    if (item.processing?.status === 'queued' || item.processing?.status === 'running') return;
    this.documents.retry(item.id).subscribe({
      next: (response) => {
        this.successMessage.set(response.detail);
        this.load();
      },
      error: (error: HttpErrorResponse) => {
        this.uploadError.set(error.error?.detail || 'La relance du traitement a échoué.');
      },
    });
  }

  protected startVectorization(item: ManagedSource): void {
    if (item.status !== 'approved' || item.chunk_count < 1 || this.isVectorizing(item)) return;
    if (item.vectorization?.status === 'queued' || item.vectorization?.status === 'running') return;
    this.vectorizingIds.update((ids) => [...ids, item.id]);
    this.vectorizationError.set('');
    this.vectorizationMessage.set('');
    this.documents.vectorize(item.id).subscribe({
      next: (response) => {
        this.vectorizationMessage.set(response.detail);
        this.load();
      },
      error: (error: HttpErrorResponse) => {
        this.vectorizationError.set(error.error?.detail || 'La vectorisation n’a pas pu être mise en file.');
        this.vectorizingIds.update((ids) => ids.filter((id) => id !== item.id));
      },
      complete: () => {
        this.vectorizingIds.update((ids) => ids.filter((id) => id !== item.id));
      },
    });
  }

  protected isVectorizing(item: ManagedSource): boolean {
    return this.vectorizingIds().includes(item.id);
  }

  protected vectorizationLabel(item: ManagedSource): string {
    const state = item.vectorization;
    if (item.chunk_count < 1) return 'En attente des chunks';
    if (!state) return item.vectorized_chunk_count > 0 ? 'Indexation partielle' : 'Non vectorisé';
    if (state.status === 'queued') return 'En attente de vectorisation';
    if (state.status === 'running') return `Vectorisation · ${state.processed_chunks}/${state.total_chunks}`;
    if (state.status === 'failed') return 'Échec de vectorisation';
    return 'Vectorisation terminée';
  }



  protected processingLabel(item: ManagedSource): string {
    const state = item.processing;
    if (!state) return item.has_extracted_text ? 'Extraction terminée' : 'En attente de traitement';
    if (state.status === 'queued') return 'En attente';
    if (state.status === 'running') {
      return ({
        extracting: 'Extraction du texte',
        chunking: 'Découpage en chunks',
      } as Record<string, string>)[state.step] ?? 'Traitement en cours';
    }
    if (state.status === 'failed') return 'Échec du traitement';
    return 'Extraction et découpage terminés';
  }

  protected statusLabel(status: ManagedSource['status']): string {
    return ({
      draft: 'Brouillon',
      in_review: 'En revue',
      approved: 'Approuvé',
      rejected: 'Rejeté',
      archived: 'Archivé',
    })[status];
  }

  protected typeLabel(type: string): string {
    return ({
      guideline: 'Recommandation',
      publication: 'Publication',
      patient_info: 'Information patient',
      other: 'Autre document',
    } as Record<string, string>)[type] ?? type;
  }
}

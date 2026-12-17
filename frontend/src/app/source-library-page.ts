import { Component, computed, inject, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApprovedSource, SourceLibraryService } from './source-library.service';

@Component({
  selector: 'app-source-library-page',
  imports: [DatePipe, RouterLink],
  templateUrl: './source-library-page.html',
  styleUrl: './source-library-page.scss',
})
export class SourceLibraryPage {
  private readonly sourceLibrary = inject(SourceLibraryService);

  protected readonly sources = signal<ApprovedSource[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal(false);
  protected readonly search = signal('');
  protected readonly activeFilter = signal('all');

  protected readonly filters = [
    { value: 'all', label: 'Toutes les sources' },
    { value: 'guideline', label: 'Recommandations' },
    { value: 'publication', label: 'Publications' },
    { value: 'patient_info', label: 'Information patient' },
    { value: 'other', label: 'Autres' },
  ];

  protected readonly visibleSources = computed(() => {
    const query = this.search().trim().toLocaleLowerCase('fr');
    return this.sources().filter((source) => {
      const matchesType = this.activeFilter() === 'all' || source.document_type === this.activeFilter();
      const searchable = [source.title, source.organization, source.topic, source.summary]
        .join(' ')
        .toLocaleLowerCase('fr');
      return matchesType && (!query || searchable.includes(query));
    });
  });

  constructor() {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set(false);
    this.sourceLibrary.list().subscribe({
      next: (sources) => this.sources.set(sources),
      error: () => {
        this.error.set(true);
        this.loading.set(false);
      },
      complete: () => this.loading.set(false),
    });
  }

  protected sourceType(type: ApprovedSource['document_type']): string {
    return {
      guideline: 'Recommandation',
      publication: 'Publication',
      patient_info: 'Information patient',
      other: 'Document de référence',
    }[type];
  }

  protected languageName(language: string): string {
    return ({ fr: 'Français', en: 'Anglais', pt: 'Portugais' } as Record<string, string>)[language] ?? language.toUpperCase();
  }
}

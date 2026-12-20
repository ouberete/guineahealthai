import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { DocumentManagementPage } from './document-management-page';

describe('DocumentManagementPage', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [DocumentManagementPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('loads document inventory and displays technical and review states', () => {
    const fixture = TestBed.createComponent(DocumentManagementPage);
    fixture.detectChanges();

    const request = http.expectOne('/api/manage/documents/');
    expect(request.request.method).toBe('GET');
    request.flush([{
      id: 'source-1',
      title: 'Guide national de prévention',
      organization: 'Organisation de test',
      url: '',
      document_type: 'guideline',
      language: 'fr',
      topic: 'Prévention',
      version: '2026',
      published_at: null,
      status: 'draft',
      page_count: 12,
      chunk_count: 0,
      vectorized_chunk_count: 0,
      has_extracted_text: true,
      has_original_file: true,
      created_at: '2026-12-17T10:00:00Z',
      updated_at: '2026-12-17T10:00:00Z',
    }]);
    fixture.detectChanges();

    const content = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(content).toContain('Guide national de prévention');
    expect(content).toContain('Brouillon');
    expect(content).toContain('Extraction terminée');
    expect(content).toContain('0 segments');
  });

  it('queues vectorization only for an approved document and refreshes its status', () => {
    const fixture = TestBed.createComponent(DocumentManagementPage);
    fixture.detectChanges();
    http.expectOne('/api/manage/documents/').flush([{
      id: 'approved-1',
      title: 'Source approuvée',
      organization: 'OMS',
      url: '',
      document_type: 'guideline',
      language: 'fr',
      topic: '',
      version: '',
      published_at: null,
      status: 'approved',
      page_count: 4,
      chunk_count: 2,
      vectorized_chunk_count: 0,
      has_extracted_text: true,
      has_original_file: true,
      vectorization: null,
      created_at: '2026-12-17T10:00:00Z',
      updated_at: '2026-12-17T10:00:00Z',
    }]);
    fixture.detectChanges();

    const button = (fixture.nativeElement as HTMLElement).querySelector<HTMLButtonElement>('.vectorization-action');
    expect(button).not.toBeNull();
    button!.click();

    const vectorizeRequest = http.expectOne('/api/manage/documents/approved-1/vectorize/');
    expect(vectorizeRequest.request.method).toBe('POST');
    vectorizeRequest.flush({
      detail: 'Vectorisation mise en file.',
      job: {
        id: 7,
        status: 'queued',
        model_name: 'bge-m3:latest',
        embedding_dimensions: 1024,
        batch_size: 8,
        total_chunks: 2,
        processed_chunks: 0,
        error_message: '',
        created_at: '2026-12-17T10:00:00Z',
      },
    });
    const refresh = http.expectOne('/api/manage/documents/');
    refresh.flush([]);
    fixture.detectChanges();
    expect((fixture.nativeElement as HTMLElement).textContent).toContain('Vectorisation mise en file.');
  });

  it('shows a clear permission message when the account is not staff', () => {
    const fixture = TestBed.createComponent(DocumentManagementPage);
    fixture.detectChanges();
    http.expectOne('/api/manage/documents/').flush(
      { detail: 'You do not have permission to perform this action.' },
      { status: 403, statusText: 'Forbidden' },
    );
    fixture.detectChanges();

    expect((fixture.nativeElement as HTMLElement).textContent)
      .toContain('Votre compte ne dispose pas des droits nécessaires');
  });

  it('filters the inventory by review status', () => {
    const fixture = TestBed.createComponent(DocumentManagementPage);
    fixture.detectChanges();
    http.expectOne('/api/manage/documents/').flush([
      { id: '1', title: 'Brouillon', organization: 'OMS', url: '', document_type: 'guideline', language: 'fr', topic: '', version: '', published_at: null, status: 'draft', page_count: 2, chunk_count: 0,
      vectorized_chunk_count: 0, has_extracted_text: true, has_original_file: true, created_at: '2026-12-17T10:00:00Z', updated_at: '2026-12-17T10:00:00Z' },
      { id: '2', title: 'Source approuvée', organization: 'OMS', url: '', document_type: 'publication', language: 'fr', topic: '', version: '', published_at: null, status: 'approved', page_count: 4, chunk_count: 3, vectorized_chunk_count: 3, has_extracted_text: true, has_original_file: true, created_at: '2026-12-17T10:00:00Z', updated_at: '2026-12-17T10:00:00Z' },
    ]);
    fixture.detectChanges();

    const component = fixture.componentInstance as unknown as {
      activeFilter: { set: (value: string) => void };
      visibleItems: { id: string }[];
    };
    component.activeFilter.set('approved');
    expect(component.visibleItems.map((item) => item.id)).toEqual(['2']);
  });
});

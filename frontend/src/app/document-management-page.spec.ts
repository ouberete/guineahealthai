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
    expect(content).toContain('0 chunks');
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
      { id: '1', title: 'Brouillon', organization: 'OMS', url: '', document_type: 'guideline', language: 'fr', topic: '', version: '', published_at: null, status: 'draft', page_count: 2, chunk_count: 0, has_extracted_text: true, has_original_file: true, created_at: '2026-12-17T10:00:00Z', updated_at: '2026-12-17T10:00:00Z' },
      { id: '2', title: 'Source approuvée', organization: 'OMS', url: '', document_type: 'publication', language: 'fr', topic: '', version: '', published_at: null, status: 'approved', page_count: 4, chunk_count: 3, has_extracted_text: true, has_original_file: true, created_at: '2026-12-17T10:00:00Z', updated_at: '2026-12-17T10:00:00Z' },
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

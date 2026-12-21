import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { SourceLibraryPage } from './source-library-page';

describe('SourceLibraryPage', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SourceLibraryPage],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('loads and displays only the approved source catalogue returned by the API', () => {
    const fixture = TestBed.createComponent(SourceLibraryPage);
    fixture.detectChanges();

    const request = http.expectOne('/api/sources/');
    expect(request.request.method).toBe('GET');
    request.flush([{
      id: 'source-1',
      title: 'Profil pays du paludisme — Guinée',
      organization: 'Organisation mondiale de la Santé',
      url: 'https://www.who.int/',
      document_type: 'publication',
      language: 'fr',
      topic: 'Paludisme',
      summary: 'Données de référence sur le paludisme en Guinée.',
      version: '2025',
      published_at: '2025-01-01',
      reviewed_at: '2025-02-01T00:00:00Z',
    }]);
    fixture.detectChanges();

    const content = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(content).toContain('Profil pays du paludisme');
    expect(content).toContain('Organisation mondiale de la Santé');
    expect(content).toContain('Source approuvée');
  });

  it('filters the source list by title and document type', () => {
    const fixture = TestBed.createComponent(SourceLibraryPage);
    fixture.detectChanges();
    http.expectOne('/api/sources/').flush([
      { id: '1', title: 'Guide paludisme', organization: 'OMS', url: null, document_type: 'guideline', language: 'fr', topic: 'Paludisme', summary: '', version: '', published_at: null, reviewed_at: null },
      { id: '2', title: 'Rapport nutrition', organization: 'UNICEF', url: null, document_type: 'publication', language: 'fr', topic: 'Nutrition', summary: '', version: '', published_at: null, reviewed_at: null },
    ]);
    fixture.detectChanges();

    const component = fixture.componentInstance as unknown as {
      search: { set: (value: string) => void };
      activeFilter: { set: (value: string) => void };
      visibleSources: () => { id: string }[];
    };
    component.search.set('paludisme');
    expect(component.visibleSources().map((source) => source.id)).toEqual(['1']);
    component.search.set('');
    component.activeFilter.set('publication');
    expect(component.visibleSources().map((source) => source.id)).toEqual(['2']);
  });

  it('shows a retry state when the source service is unavailable', () => {
    const fixture = TestBed.createComponent(SourceLibraryPage);
    fixture.detectChanges();
    http.expectOne('/api/sources/').flush('Unavailable', { status: 503, statusText: 'Service Unavailable' });
    fixture.detectChanges();

    expect((fixture.nativeElement as HTMLElement).textContent).toContain('Les sources ne sont pas accessibles');
  });
});

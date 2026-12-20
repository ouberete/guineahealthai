import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  afterEach(() => {
    TestBed.inject(HttpTestingController).verify();
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/auth/csrf/').flush({ csrfToken: 'test-token' });
    http.expectOne('/api/auth/me/').flush({ user: null });
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('should display the Guinea Health AI welcome message', async () => {
    const fixture = TestBed.createComponent(App);
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/auth/csrf/').flush({ csrfToken: 'test-token' });
    http.expectOne('/api/auth/me/').flush({ user: null });
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.textContent).toContain('La santé');
    expect(compiled.textContent).toContain('mieux comprise');
    expect(compiled.textContent).toContain('Prototype en développement');
  });

  it('should send the question to the API and display its answer and sources', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance as unknown as {
      draft: { set: (value: string) => void };
      sendMessage: () => void;
      messages: () => Array<{
        role: string;
        content: string;
        sources?: Array<{ id: string; title: string; organization?: string }>;
        grounded?: boolean;
      }>;
    };
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/auth/csrf/').flush({ csrfToken: 'test-token' });
    http.expectOne('/api/auth/me/').flush({ user: { id: 7, email: 'verified@example.com', first_name: 'Test', last_name: 'User', date_joined: '2026-01-01T00:00:00Z', is_staff: false } });

    app.draft.set('Comment prévenir le paludisme ?');
    app.sendMessage();

    expect(app.messages().some((message) => message.role === 'user')).toBeTruthy();

    const request = http.expectOne('/api/ask/');
    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({
      question: 'Comment prévenir le paludisme ?',
    });

    request.flush({
      answer: 'Réponse fondée sur une source approuvée.',
      grounded: true,
      sources: [
        {
          id: 'source-1',
          title: 'Guide de démonstration',
          organization: 'Organisation de démonstration',
          url: null,
          version: '2026',
          reviewed_at: null,
        },
      ],
    });

    const assistantMessages = app.messages().filter((message) => message.role === 'assistant');
    const answer = assistantMessages[assistantMessages.length - 1];

    expect(answer?.content).toContain('Réponse fondée sur une source approuvée.');
    expect(answer?.grounded).toBe(true);
    expect(answer?.sources?.length).toBe(1);
    expect(answer?.sources?.[0]?.title).toBe('Guide de démonstration');
  });

  it('should keep previous conversations available during the session', () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance as unknown as {
      draft: { set: (value: string) => void };
      sendMessage: () => void;
      startNewConversation: () => void;
      selectConversation: (id: number) => void;
      messages: () => Array<{ role: string; content: string }>;
      conversations: () => Array<{ id: number; title: string }>;
    };
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('/api/auth/csrf/').flush({ csrfToken: 'test-token' });
    http.expectOne('/api/auth/me/').flush({ user: { id: 7, email: 'verified@example.com', first_name: 'Test', last_name: 'User', date_joined: '2026-01-01T00:00:00Z', is_staff: false } });

    app.draft.set('Comment prévenir le paludisme ?');
    app.sendMessage();
    const request = http.expectOne('/api/ask/');
    request.flush({ answer: 'Consultez les sources approuvées.', grounded: true, sources: [] });

    const previousId = app.conversations()[0]?.id;
    expect(app.conversations()[0]?.title).toContain('Comment prévenir le paludisme');

    app.startNewConversation();
    expect(app.messages().some((message) => message.role === 'user')).toBe(false);

    app.selectConversation(previousId!);
    expect(app.messages().some((message) => message.content === 'Comment prévenir le paludisme ?')).toBe(true);
    expect(app.messages().some((message) => message.content === 'Consultez les sources approuvées.')).toBe(true);
  });
});

import { TestBed } from '@angular/core/testing';
import { App } from './app';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
    }).compileComponents();
  });

  it('should create the app', () => {
    const fixture = TestBed.createComponent(App);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('should display the Guinea Health AI welcome message', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.textContent).toContain('Votre santé mérite');
    expect(compiled.textContent).toContain('Prototype non médical');
  });

  it('should append a user message and a safe prototype notice', async () => {
    const fixture = TestBed.createComponent(App);
    const app = fixture.componentInstance as unknown as {
      draft: { set: (value: string) => void };
      sendMessage: () => void;
      messages: () => Array<{ role: string; content: string }>;
    };

    app.draft.set('Comment prévenir le paludisme ?');
    app.sendMessage();

    expect(app.messages().some((message) => message.role === 'user')).toBeTruthy();
    expect(app.messages()[app.messages().length - 1]?.content).toContain('pas encore connectée');
  });
});

import { TestBed } from '@angular/core/testing';
import { ChatMessage, ChatMessageData } from './chat-message';

describe('ChatMessage', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ChatMessage],
    }).compileComponents();
  });

  it('should display a user message', () => {
    const fixture = TestBed.createComponent(ChatMessage);
    fixture.componentRef.setInput('message', {
      id: 1,
      role: 'user',
      content: 'Comment prévenir le paludisme ?',
      time: '14:05',
    } satisfies ChatMessageData);
    fixture.detectChanges();

    const content = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(content).toContain('Vous');
    expect(content).toContain('Comment prévenir le paludisme ?');
  });

  it('should display the approved-source status and references', () => {
    const fixture = TestBed.createComponent(ChatMessage);
    fixture.componentRef.setInput('message', {
      id: 2,
      role: 'assistant',
      content: 'Dormir sous une moustiquaire imprégnée.',
      time: '14:06',
      grounded: true,
      sources: [{
        id: 'who-1',
        title: 'Prévention du paludisme',
        organization: 'Organisation mondiale de la Santé',
        url: 'https://www.who.int/',
      }],
    } satisfies ChatMessageData);
    fixture.detectChanges();

    const element = fixture.nativeElement as HTMLElement;
    expect(element.textContent).toContain('Sources approuvées');
    expect(element.textContent).toContain('Prévention du paludisme');
    expect(element.querySelector('a')?.getAttribute('href')).toBe('https://www.who.int/');
  });

  it('should display a warning when an answer is not grounded', () => {
    const fixture = TestBed.createComponent(ChatMessage);
    fixture.componentRef.setInput('message', {
      id: 3,
      role: 'assistant',
      content: 'Réponse à vérifier.',
      time: '14:07',
      grounded: false,
    } satisfies ChatMessageData);
    fixture.detectChanges();

    const content = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(content).toContain('Réponse non étayée');
    expect(content).toContain('ne s’appuie pas sur une source médicale approuvée');
  });
});

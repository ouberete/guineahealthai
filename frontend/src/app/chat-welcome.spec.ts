import { TestBed } from '@angular/core/testing';
import { vi } from 'vitest';
import { ChatWelcome } from './chat-welcome';

describe('ChatWelcome', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ChatWelcome],
    }).compileComponents();
  });

  it('should display the welcome message and suggested topics', () => {
    const fixture = TestBed.createComponent(ChatWelcome);
    fixture.detectChanges();

    const content = (fixture.nativeElement as HTMLElement).textContent ?? '';
    expect(content).toContain('La santé');
    expect(content).toContain('mieux comprise');
    expect(content).toContain('Prévenir le paludisme');
    expect(content).toContain('Préparer une consultation');
  });

  it('should emit the selected suggestion', () => {
    const fixture = TestBed.createComponent(ChatWelcome);
    const component = fixture.componentInstance;
    const selected = vi.fn();
    component.suggestionSelected.subscribe(selected);
    fixture.detectChanges();

    const firstSuggestion = (fixture.nativeElement as HTMLElement).querySelector('button');
    firstSuggestion?.click();

    expect(selected).toHaveBeenCalledOnce();
    expect(selected).toHaveBeenCalledWith('Comment prévenir le paludisme ?');
  });
});

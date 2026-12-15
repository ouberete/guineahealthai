import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Sidebar } from './sidebar';
import { Composer } from './composer';
import { ChatApiService, Source } from './chat-api.service';

type Message = {
  id: number;
  role: 'assistant' | 'user';
  content: string;
  time: string;
  sources?: Source[];
  grounded?: boolean;
};

@Component({
  selector: 'app-root',
  imports: [FormsModule, Sidebar, Composer],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  private readonly chatApi = inject(ChatApiService);
  protected readonly draft = signal('');
  protected readonly isSending = signal(false);
  protected readonly messages = signal<Message[]>([
    {
      id: 1,
      role: 'assistant',
      content:
        'Bonjour ! Je suis Guinea Health AI, votre assistant d’information, de prévention et d’orientation en santé. Comment puis-je vous aider aujourd’hui ?',
      time: this.currentTime(),
    },
  ]);

  protected sendMessage(): void {
    const question = this.draft().trim();
    if (!question || this.isSending()) return;

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: question,
      time: this.currentTime(),
    };

    this.messages.update((items) => [...items, userMessage]);
    this.draft.set('');
    this.isSending.set(true);

    this.chatApi.ask(question).subscribe({
      next: (response) => {
        const safeAnswer = response.grounded
          ? response.answer
          : response.answer ||
            'Les sources approuvées disponibles ne permettent pas de répondre de manière fiable. Adressez-vous à un professionnel de santé.';
        this.messages.update((items) => [
          ...items,
          {
            id: Date.now(),
            role: 'assistant',
            content: safeAnswer,
            time: this.currentTime(),
            sources: response.sources ?? [],
            grounded: response.grounded,
          },
        ]);
      },
      error: () => {
        this.messages.update((items) => [
          ...items,
          {
            id: Date.now(),
            role: 'assistant',
            content:
              'Le service de réponse est momentanément indisponible. Vérifiez que le backend Django fonctionne, puis réessayez. En cas de préoccupation de santé urgente, n’attendez pas la disponibilité de cet outil pour demander une prise en charge.',
            time: this.currentTime(),
            grounded: false,
          },
        ]);
        this.isSending.set(false);
      },
      complete: () => this.isSending.set(false),
    });
  }

  protected useSuggestion(value: string): void {
    this.draft.set(value);
  }

  protected startNewConversation(): void {
    this.messages.set([
      {
        id: Date.now(),
        role: 'assistant',
        content:
          'Bonjour ! Je suis Guinea Health AI, votre assistant d’information, de prévention et d’orientation en santé. Comment puis-je vous aider aujourd’hui ?',
        time: this.currentTime(),
      },
    ]);
    this.draft.set('');
  }

  private currentTime(): string {
    return new Intl.DateTimeFormat('fr-FR', {
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date());
  }
}

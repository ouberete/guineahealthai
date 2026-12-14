import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

type Message = {
  id: number;
  role: 'assistant' | 'user';
  content: string;
  time: string;
};

@Component({
  selector: 'app-root',
  imports: [FormsModule],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  protected readonly draft = signal('');
  protected readonly isPrototype = true;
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
    const content = this.draft().trim();
    if (!content) return;

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content,
      time: this.currentTime(),
    };

    const prototypeReply: Message = {
      id: Date.now() + 1,
      role: 'assistant',
      content:
        'Merci pour votre message. L’interface est en cours de développement et n’est pas encore connectée au service de réponse médicale. Aucune réponse de santé ne sera générée tant que cette connexion et les contrôles de sécurité ne seront pas validés.',
      time: this.currentTime(),
    };

    this.messages.update((items) => [...items, userMessage, prototypeReply]);
    this.draft.set('');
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

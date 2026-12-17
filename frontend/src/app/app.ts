import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AuthService } from './auth.service';
import { Sidebar, ChatHistoryItem } from './sidebar';
import { Composer } from './composer';
import { ChatWelcome } from './chat-welcome';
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
  selector: 'app-chat-page',
  imports: [FormsModule, RouterLink, Sidebar, Composer, ChatWelcome],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  private readonly chatApi = inject(ChatApiService);
  protected readonly auth = inject(AuthService);
  private nextId = Date.now();
  private readonly conversationStore = new Map<number, Message[]>();

  protected readonly draft = signal('');
  protected readonly isSending = signal(false);
  protected readonly activeConversationId = signal(this.createId());
  protected readonly conversations = signal<ChatHistoryItem[]>([]);
  protected readonly messages = signal<Message[]>([this.welcomeMessage()]);

  constructor() {
    this.conversationStore.set(this.activeConversationId(), this.messages());
    this.auth.refresh().subscribe();
  }

  protected logout(): void {
    this.auth.logout().subscribe(() => window.location.assign('/'));
  }

  protected sendMessage(): void {
    const question = this.draft().trim();
    if (!question || this.isSending()) return;

    const conversationId = this.activeConversationId();
    const userMessage: Message = {
      id: this.createId(),
      role: 'user',
      content: question,
      time: this.currentTime(),
    };

    this.messages.update((items) => [...items, userMessage]);
    this.draft.set('');
    this.isSending.set(true);
    this.saveConversation(conversationId);

    this.chatApi.ask(question).subscribe({
      next: (response) => {
        const safeAnswer = response.grounded
          ? response.answer
          : response.answer ||
            'Les sources approuvées disponibles ne permettent pas de répondre de manière fiable. Adressez-vous à un professionnel de santé.';
        this.appendMessage(conversationId, {
          id: this.createId(),
          role: 'assistant',
          content: safeAnswer,
          time: this.currentTime(),
          sources: response.sources ?? [],
          grounded: response.grounded,
        });
      },
      error: () => {
        this.appendMessage(conversationId, {
          id: this.createId(),
          role: 'assistant',
          content:
            'Le service de réponse est momentanément indisponible. Vérifiez que le backend Django fonctionne, puis réessayez. En cas de préoccupation de santé urgente, n’attendez pas la disponibilité de cet outil pour demander une prise en charge.',
          time: this.currentTime(),
          grounded: false,
        });
        this.isSending.set(false);
      },
      complete: () => this.isSending.set(false),
    });
  }

  protected useSuggestion(value: string): void {
    this.draft.set(value);
  }

  protected startNewConversation(): void {
    if (!this.messages().some((message) => message.role === 'user')) return;

    const id = this.createId();
    this.activeConversationId.set(id);
    const welcome = [this.welcomeMessage()];
    this.messages.set(welcome);
    this.conversationStore.set(id, welcome);
    this.draft.set('');
  }

  protected selectConversation(id: number): void {
    if (id === this.activeConversationId()) return;

    this.saveConversation(this.activeConversationId());
    const savedMessages = this.conversationStore.get(id);
    if (!savedMessages) return;

    this.activeConversationId.set(id);
    this.messages.set([...savedMessages]);
    this.draft.set('');
  }

  private appendMessage(conversationId: number, message: Message): void {
    const current = this.conversationStore.get(conversationId) ?? [];
    const updated = [...current, message];
    this.conversationStore.set(conversationId, updated);

    if (this.activeConversationId() === conversationId) {
      this.messages.set(updated);
    }
    this.updateConversationTitle(conversationId, updated);
  }

  private saveConversation(conversationId: number): void {
    const current = this.messages();
    this.conversationStore.set(conversationId, [...current]);
    this.updateConversationTitle(conversationId, current);
  }

  private updateConversationTitle(conversationId: number, messages: Message[]): void {
    const firstQuestion = messages.find((message) => message.role === 'user')?.content;
    if (!firstQuestion) return;

    const title = firstQuestion.replace(/\s+/g, ' ').trim().slice(0, 46);
    this.conversations.update((items) => {
      const withoutCurrent = items.filter((item) => item.id !== conversationId);
      return [{ id: conversationId, title }, ...withoutCurrent];
    });
  }

  private welcomeMessage(): Message {
    return {
      id: this.createId(),
      role: 'assistant',
      content:
        'Bonjour ! Je suis Guinea Health AI, votre assistant d’information, de prévention et d’orientation en santé. Comment puis-je vous aider aujourd’hui ?',
      time: this.currentTime(),
    };
  }

  private createId(): number {
    this.nextId += 1;
    return this.nextId;
  }

  private currentTime(): string {
    return new Intl.DateTimeFormat('fr-FR', {
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date());
  }
}

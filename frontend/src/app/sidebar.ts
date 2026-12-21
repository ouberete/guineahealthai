import { Component, input, output } from '@angular/core';

export interface ChatHistoryItem {
  id: number;
  title: string;
}

@Component({
  selector: 'app-sidebar',
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.scss',
})
export class Sidebar {
  readonly newConversation = output<void>();
  readonly selectConversation = output<number>();
  readonly conversations = input<ChatHistoryItem[]>([]);
  readonly activeConversationId = input<number | null>(null);
}

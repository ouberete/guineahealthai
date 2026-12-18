import { Component, Input } from '@angular/core';
import { Source } from './chat-api.service';

export type ChatMessageData = {
  id: number;
  role: 'assistant' | 'user';
  content: string;
  time: string;
  sources?: Source[];
  grounded?: boolean;
};

@Component({
  selector: 'app-chat-message',
  templateUrl: './chat-message.html',
  styleUrl: './chat-message.scss',
})
export class ChatMessage {
  @Input({ required: true }) message!: ChatMessageData;
}

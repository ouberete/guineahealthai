import { Component, EventEmitter, Output } from '@angular/core';

@Component({
  selector: 'app-chat-welcome',
  templateUrl: './chat-welcome.html',
  styleUrl: './chat-welcome.scss',
})
export class ChatWelcome {
  @Output() readonly suggestionSelected = new EventEmitter<string>();
}

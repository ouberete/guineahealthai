import { Component, input, output } from '@angular/core';

@Component({
  selector: 'app-composer',
  templateUrl: './composer.html',
  styleUrl: './composer.scss',
})
export class Composer {
  readonly draft = input('');
  readonly disabled = input(false);
  readonly draftChange = output<string>();
  readonly submitted = output<void>();

  protected updateDraft(event: Event): void {
    this.draftChange.emit((event.target as HTMLTextAreaElement).value);
  }

  protected submit(): void {
    this.submitted.emit();
  }
}

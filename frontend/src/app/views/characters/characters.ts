import { Component, inject, OnInit, signal } from '@angular/core';
import { NgFor, NgIf, CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api';

@Component({
  imports: [CommonModule, RouterLink],
  selector: 'app-characters',
  templateUrl: './characters.html',
})
export class Characters implements OnInit {
  private api = inject(ApiService);
  characters = signal<any[]>([]);
  error = signal('');
  loading = signal(true);

  ngOnInit() { this.load(); }

  load() {
    this.loading.set(true);
    this.api.get<any>('/characters').subscribe({
      next: d => { this.characters.set(d.characters); this.loading.set(false); },
      error: e => { this.error.set(e.message); this.loading.set(false); },
    });
  }

  mod(score: number): string {
    const m = Math.floor((score - 10) / 2);
    return m >= 0 ? `+${m}` : `${m}`;
  }
}

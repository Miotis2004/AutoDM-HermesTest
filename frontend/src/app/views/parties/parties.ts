import { Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api';

@Component({
  imports: [CommonModule, FormsModule, RouterLink],
  selector: 'app-parties',
  templateUrl: './parties.html',
})
export class Parties implements OnInit {
  private api = inject(ApiService);
  parties = signal<any[]>([]);
  characters = signal<any[]>([]);
  error = signal('');
  loading = signal(true);

  newName = '';
  newDescription = '';
  newMembers = signal<string[]>([]);

  ngOnInit() { this.load(); }

  load() {
    this.loading.set(true);
    this.api.get<any>('/parties').subscribe({
      next: d => { this.parties.set(d.parties); this.loading.set(false); },
      error: e => { this.error.set(e.message); this.loading.set(false); },
    });
    this.api.get<any>('/characters').subscribe({ next: d => this.characters.set(d.characters), error: () => {} });
  }

  create() {
    this.error.set('');
    const body = { name: this.newName, description: this.newDescription, member_ids: this.newMembers() };
    this.api.post<any>('/parties', body).subscribe({
      next: () => { this.newName = ''; this.newDescription = ''; this.newMembers.set([]); this.load(); },
      error: e => this.error.set(e.message),
    });
  }

  toggleMember(id: string) {
    this.newMembers.update(ids => ids.includes(id) ? ids.filter(i => i !== id) : [...ids, id]);
  }
}

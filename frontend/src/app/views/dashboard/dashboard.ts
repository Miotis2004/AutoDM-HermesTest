import { Component, inject, OnInit, signal } from '@angular/core';
import { NgIf } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api';

@Component({
  imports: [NgIf, RouterLink],
  selector: 'app-dashboard',
  templateUrl: './dashboard.html',
})
export class Dashboard implements OnInit {
  private api = inject(ApiService);
  health = signal<any>(null);
  counts = signal<any>({ characters: 0, parties: 0, campaigns: 0, adventures: 0, sessions: 0, content: 0 });
  error = signal('');

  ngOnInit() {
    this.api.get<any>('/health').subscribe({ next: h => this.health.set(h), error: e => this.error.set(e.message) });
    this.api.get<any>('/characters').subscribe({ next: c => this.counts.update(v => ({ ...v, characters: c.characters.length })), error: () => {} });
    this.api.get<any>('/parties').subscribe({ next: p => this.counts.update(v => ({ ...v, parties: p.parties.length })), error: () => {} });
    this.api.get<any>('/campaigns').subscribe({ next: c => this.counts.update(v => ({ ...v, campaigns: c.campaigns.length })), error: () => {} });
    this.api.get<any>('/adventures').subscribe({ next: a => this.counts.update(v => ({ ...v, adventures: a.adventures.length })), error: () => {} });
    this.api.get<any>('/sessions').subscribe({ next: s => this.counts.update(v => ({ ...v, sessions: s.sessions.length })), error: () => {} });
    this.api.get<any>('/content').subscribe({ next: c => this.counts.update(v => ({ ...v, content: c.total })), error: () => {} });
  }
}

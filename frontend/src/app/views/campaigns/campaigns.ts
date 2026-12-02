import { Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api';

@Component({
  imports: [CommonModule, FormsModule, RouterLink],
  selector: 'app-campaigns',
  templateUrl: './campaigns.html',
})
export class Campaigns implements OnInit {
  private api = inject(ApiService);
  campaigns = signal<any[]>([]);
  parties = signal<any[]>([]);
  adventures = signal<any[]>([]);
  error = signal('');
  loading = signal(true);

  newName = '';
  newDescription = '';
  newPartyId = '';

  ngOnInit() { this.load(); }

  load() {
    this.loading.set(true);
    this.api.get<any>('/campaigns').subscribe({ next: d => { this.campaigns.set(d.campaigns); this.loading.set(false); }, error: e => { this.error.set(e.message); this.loading.set(false); } });
    this.api.get<any>('/parties').subscribe({ next: d => this.parties.set(d.parties), error: () => {} });
    this.api.get<any>('/adventures').subscribe({ next: d => this.adventures.set(d.adventures), error: () => {} });
  }

  create() {
    this.error.set('');
    const body = { name: this.newName, description: this.newDescription, party_id: this.newPartyId || null };
    this.api.post<any>('/campaigns', body).subscribe({
      next: () => { this.newName = ''; this.newDescription = ''; this.newPartyId = ''; this.load(); },
      error: e => this.error.set(e.message),
    });
  }

  addAdventure(campaignId: string, adventureId: string) {
    if (!adventureId) return;
    this.api.post<any>(`/campaigns/${campaignId}/adventures`, { adventure_id: adventureId, position: 0 }).subscribe({
      next: () => this.load(),
      error: e => this.error.set(e.message),
    });
  }
}

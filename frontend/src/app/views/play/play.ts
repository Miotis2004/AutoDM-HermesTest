import { Component, inject, OnInit, OnDestroy, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, ActivatedRoute, RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';
import { ApiService } from '../../services/api';

@Component({
  imports: [CommonModule, FormsModule, RouterLink],
  selector: 'app-play',
  templateUrl: './play.html',
})
export class Play implements OnInit, OnDestroy {
  private api = inject(ApiService);
  private route = inject(ActivatedRoute);
  private router = inject(Router);

  campaigns = signal<any[]>([]);
  parties = signal<any[]>([]);
  characters = signal<any[]>([]);
  adventures = signal<any[]>([]);

  newCampaignId = '';
  newPartyId = '';
  newCharacterId = '';
  newAdventureId = '';

  state = signal<any>(null);
  selectedTargetId = signal<string | null>(null);
  sessionId: string | null = null;
  error = signal('');
  loading = signal(false);
  busy = signal(false);

  private subs = new Subscription();

  ngOnInit() {
    this.subs.add(this.route.paramMap.subscribe(p => {
      this.sessionId = p.get('sessionId');
      if (this.sessionId) this.loadState();
      else this.state.set(null);
    }));
    this.api.get<any>('/campaigns').subscribe({ next: d => this.campaigns.set(d.campaigns), error: () => {} });
    this.api.get<any>('/parties').subscribe({ next: d => this.parties.set(d.parties), error: () => {} });
    this.api.get<any>('/characters').subscribe({ next: d => this.characters.set(d.characters), error: () => {} });
    this.api.get<any>('/adventures').subscribe({ next: d => this.adventures.set(d.adventures), error: () => {} });
  }

  ngOnDestroy() { this.subs.unsubscribe(); }

  createSession() {
    this.error.set('');
    this.loading.set(true);
    const campaign = this.campaigns().find(c => c.id === this.newCampaignId);
    const partyId = this.newPartyId || campaign?.party_id;
    const adventureId = this.newAdventureId || this.adventures()[0]?.id;
    if (!campaign || !adventureId || !partyId) {
      this.error.set('Select a campaign, an adventure, and a party (the campaign may provide one).');
      this.loading.set(false);
      return;
    }
    const body = {
      campaign_id: campaign.id,
      adventure_id: adventureId,
      party_id: partyId,
      active_character_id: this.newCharacterId || null,
      seed: 42,
    };
    this.api.post<any>('/sessions', body).subscribe({
      next: s => { this.router.navigate(['/play', s.id]); },
      error: e => { this.error.set(e.message); this.loading.set(false); },
    });
  }

  loadState() {
    if (!this.sessionId) return;
    this.api.get<any>(`/sessions/${this.sessionId}`).subscribe({
      next: d => this.state.set(d),
      error: e => this.error.set(e.message),
    });
  }

  sendCommand(type: string, payload: any = {}) {
    if (!this.sessionId || this.busy()) return;
    this.busy.set(true);
    this.error.set('');
    this.api.post<any>(`/sessions/${this.sessionId}/command`, { type, payload }).subscribe({
      next: d => { this.state.set(d); this.busy.set(false); },
      error: e => { this.error.set(e.message); this.busy.set(false); },
    });
  }

  act(actionId: string) {
    const s = this.state();
    if (s?.mode === 'combat') {
      // combat actions map to engine command types
      const cmd = actionId === 'wait' ? 'end_turn'
        : actionId === 'attack' ? 'attack'
        : actionId === 'move' ? 'move'
        : actionId === 'cast' ? 'cast_spell'
        : actionId === 'end_turn' ? 'end_turn'
        : 'end_turn';
      const payload: any = { action_id: actionId };
      if (cmd === 'attack') {
        if (!this.selectedTargetId()) { this.error.set('Select a target first (click an enemy).'); return; }
        payload.target_id = this.selectedTargetId();
      }
      this.sendCommand(cmd, payload);
      return;
    }
    this.sendCommand('select_action', { action_id: actionId });
  }

  selectTarget(id: string) {
    this.selectedTargetId.set(this.selectedTargetId() === id ? null : id);
  }

  resolvePending() {
    this.sendCommand('roll_pending', {});
  }

  endCombat() {
    this.sendCommand('end_combat', {});
  }

  combatCommand(type: string, payload: any = {}) {
    this.sendCommand(type, payload);
  }
}

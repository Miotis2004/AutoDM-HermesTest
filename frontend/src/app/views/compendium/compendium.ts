import { Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api';

@Component({
  imports: [CommonModule, FormsModule],
  selector: 'app-compendium',
  templateUrl: './compendium.html',
})
export class Compendium implements OnInit {
  private api = inject(ApiService);
  items = signal<any[]>([]);
  total = signal(0);
  kinds = ['', 'race', 'class', 'spell', 'equipment', 'monster', 'background', 'feat', 'condition'];
  kind = '';
  search = '';
  error = signal('');

  ngOnInit() { this.load(); }

  load() {
    let path = '/content?limit=100';
    if (this.kind) path += `&kind=${this.kind}`;
    if (this.search.trim()) path += `&q=${encodeURIComponent(this.search.trim())}`;
    this.api.get<any>(path).subscribe({
      next: d => { this.items.set(d.items); this.total.set(d.total); },
      error: e => this.error.set(e.message),
    });
  }

  apply() { this.load(); }
}

import { Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ApiService } from '../../services/api';

@Component({
  imports: [CommonModule],
  selector: 'app-settings',
  templateUrl: './settings.html',
})
export class Settings implements OnInit {
  private api = inject(ApiService);
  settings = signal<any>(null);
  error = signal('');

  ngOnInit() {
    this.api.get<any>('/settings').subscribe({
      next: d => this.settings.set(d),
      error: e => this.error.set(e.message),
    });
  }
}

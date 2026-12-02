import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { ApiService } from '../../services/api';

const RACES = ['human', 'elf', 'dwarf', 'halfling', 'dragonborn', 'aasimar', 'half_orc', 'tiefling', 'gnome', 'orc'];
const CLASSES = ['fighter', 'wizard', 'cleric', 'rogue', 'bard', 'paladin', 'ranger', 'barbarian', 'monk', 'druid', 'sorcerer', 'warlock', 'artificer', 'hunter', 'champion'];

@Component({
  imports: [CommonModule, FormsModule, RouterLink],
  selector: 'app-character-wizard',
  templateUrl: './character-wizard.html',
})
export class CharacterWizard {
  private api = inject(ApiService);
  private router = inject(Router);

  name = '';
  race = 'human';
  klass = 'fighter';
  level = 1;
  scoring_method = 'standard_array';
  scores: Record<string, number> = { str: 15, dex: 12, con: 14, int: 10, wis: 12, cha: 10 };
  proficiencies: string[] = [];
  error = signal('');
  saving = signal(false);

  races = RACES;
  classes = CLASSES;

  standardArray = [15, 14, 13, 12, 10, 8];

  useStandardArray() {
    const order = ['str', 'dex', 'con', 'int', 'wis', 'cha'];
    order.forEach((k, i) => this.scores[k] = this.standardArray[i]);
  }

  totalCost(): number {
    const table: Record<number, number> = { 8: 0, 9: 1, 10: 2, 11: 3, 12: 4, 13: 5, 14: 7, 15: 9, 16: 10, 17: 12, 18: 14 };
    return Object.values(this.scores).reduce((sum, s) => sum + (table[s] ?? 0), 0);
  }

  save() {
    this.saving.set(true);
    this.error.set('');
    const body = {
      name: this.name,
      race: this.race,
      klass: this.klass,
      level: this.level,
      scores: this.scores,
      scoring_method: this.scoring_method,
      proficiencies: this.proficiencies,
    };
    this.api.post<any>('/characters', body).subscribe({
      next: c => { this.router.navigate(['/characters']); },
      error: e => { this.error.set(e.message); this.saving.set(false); },
    });
  }

  toggleProficiency(p: string) {
    const i = this.proficiencies.indexOf(p);
    if (i >= 0) this.proficiencies.splice(i, 1);
    else this.proficiencies.push(p);
  }
}

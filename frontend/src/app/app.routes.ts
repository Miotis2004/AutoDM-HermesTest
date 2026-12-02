import { Routes } from '@angular/router';
import { Dashboard } from './views/dashboard/dashboard';
import { Characters } from './views/characters/characters';
import { CharacterWizard } from './views/character-wizard/character-wizard';
import { Parties } from './views/parties/parties';
import { Compendium } from './views/compendium/compendium';
import { Campaigns } from './views/campaigns/campaigns';
import { Play } from './views/play/play';
import { Settings } from './views/settings/settings';

export const routes: Routes = [
  { path: '', component: Dashboard },
  { path: 'characters', component: Characters },
  { path: 'characters/new', component: CharacterWizard },
  { path: 'parties', component: Parties },
  { path: 'compendium', component: Compendium },
  { path: 'campaigns', component: Campaigns },
  { path: 'play', component: Play },
  { path: 'play/:sessionId', component: Play },
  { path: 'settings', component: Settings },
  { path: '**', redirectTo: '' }
];

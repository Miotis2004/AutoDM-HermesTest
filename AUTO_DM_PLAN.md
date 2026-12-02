# AutoDM — Automatic Dungeon Master

## 1. Product specification and implementation contract

**Target:** local-first, fully playable, non-AI tabletop RPG application for macOS, with Angular 22 frontend, Python backend, and SQLite persistence. Build and test on Apple Silicon. One human can control a party of characters; multiple people can share the same screen. Networked multiplayer is a future extension, not a prerequisite.

**Rules baseline:** D&D fifth edition, 2014-compatible SRD 5.1 for the first release. This is a design choice because the request does not distinguish 2014 and 2024 rules. Every campaign and content record carries a ruleset identifier; do not silently mix editions. Add SRD 5.2.1 (2024-compatible) as a separate rules profile later. The initial target is the supported SRD rules, not all proprietary published supplements. Homebrew content is supported through validated data.

**Core principle:** AutoDM is a deterministic game master, not a chatbot. It uses authored narration, branching adventure graphs, state predicates, a typed rules engine, and explicit action choices. The DM chat is an event transcript. No LLM, remote inference, API keys, subscriptions, or free-form natural-language interpretation are required. Player agency is provided by contextual actions, target selection, movement, dialogue choices, and generic rules actions. Unsupported improvised actions are explicitly identified rather than falsely resolved.

### Success criteria

- Create a legal character through a detailed wizard, save and reopen it, level it up, equip it, and manage resources.
- Create a party, campaign, and ordered collection of imported or authored adventures.
- Play a complete branching adventure from opening narration to a meaningful ending, including exploration, dialogue, checks, traps, combat, treasure, rest, and advancement.
- Every meaningful dice roll affects the appropriate pending game action; every resulting state change persists and appears in the DM transcript.
- Quit and restart at any decision, pending roll, or combat turn without losing state or duplicating rewards.
- All visible controls work. No placeholder buttons, fake data presented as functionality, unimplemented happy-path claims, or mock backend in the delivered application.

## 2. Technology and architecture

| Layer | Technology / responsibility |
|---|---|
| UI | Angular 22, TypeScript, standalone components, router, reactive forms, signals, HttpClient, CSS responsive layout |
| API | Python 3.12+; FastAPI, Pydantic, Uvicorn; generated OpenAPI contract |
| Persistence | SQLite, SQLAlchemy 2, Alembic migrations; foreign keys, WAL, busy timeout |
| Game engine | Pure Python domain services, typed commands/events, injected random source |
| Adventure format | Versioned JSON, JSON Schema 2020-12 plus semantic validation |
| Tests | pytest, Angular unit tests using supported Angular 22 tooling, Playwright end-to-end tests |
| Distribution | Local startup script; production Angular build served by Python with SPA routing fallback |

Use Node 24 LTS if supported by the selected Angular 22 patch. Verify the official Angular compatibility table, pin an actual available 22.x version and matching TypeScript/CLI versions, commit npm lockfile, and pin Python dependencies. Do not upgrade to Angular 23. Use a Python virtual environment. No Docker, cloud database, external service, or paid dependency is required. Dependency installation may need internet once; gameplay must work offline afterward.

### Repository layout

```text
AutoDM/
  AUTO_DM_PLAN.md
  README.md
  PROGRESS.md
  THIRD_PARTY_NOTICES.md
  frontend/                 # Angular application
    src/app/core/           # API, session, error handling
    src/app/shared/         # reusable controls
    src/app/features/       # characters, library, campaigns, editor, play
  backend/
    autodm/api/             # routers, DTOs, error mapping
    autodm/domain/          # rules, adventure, combat, commands, events
    autodm/services/        # orchestration, content import, save/load
    autodm/db/              # repositories, models, transactions
    migrations/
    tests/
  content/
    rulesets/srd-5.1/       # attributed normalized data
    adventures/            # original sample adventures
    schemas/
  scripts/                 # setup, dev, build, run, test, backup
  e2e/
  data/                    # ignored runtime SQLite and backups
```

Dependency direction: UI -> HTTP API -> application services -> domain and repositories. The domain must not depend on FastAPI, Angular, or SQLAlchemy. Backend is authoritative for rules, availability, dice, hidden information and persistence. Frontend never calculates authoritative damage or advances nodes independently.

## 3. Application navigation and design

Use a professional fantasy tabletop aesthetic: restrained parchment/charcoal palette, readable typography, accessible contrast, consistent iconography, responsive panels, keyboard controls, and no mandatory external images. Provide light/dark themes. Navigation: Dashboard, Characters, Parties, Compendium, Campaigns, Adventure Studio, Play, Settings.

Dashboard displays recent campaigns, resume session, active characters, and quick creation/import. Empty states lead to useful actions. Every editor includes validation, cancel, save, and meaningful error messages. Warn before deleting referenced records; archive where historical integrity requires it.

### Main play workspace

Desktop: three columns with a persistent bottom action region. Left: active party and character sheet tabs (overview, abilities, skills, equipment, spells, features, conditions). Center: DM transcript with speaker, narration, dice results, NPC dialogue, combat events, optional location illustration and revealed map. Right: contextual action interface, encounter tracker, targets and dice tray. Bottom: primary available actions, pending-roll status and session controls. At narrow widths, panels become tabs/drawers without losing pending state.

The transcript distinguishes public and hidden events. Show current location, objective, active character, mode, and combat round/turn. Allow switching controlled characters outside restricted turns. Dice tray supports d4, d6, d8, d10, d12, d20, d100 and expression input, advantage/disadvantage where applicable. A pending check displays the requested dice, bonus, reason and valid actor; hidden DCs remain hidden. Free rolls are logged separately and cannot satisfy unrelated requests. Support automatic rolling as an optional setting. Provide accessible nonanimated roll results.

## 4. Character and party management

### Character creation wizard

Each step supports back/next, saved drafts, inline validation, and review. Choices are filtered by ruleset, level, prerequisites and earlier selections. Changing an earlier choice invalidates dependent selections with an explanation.

1. Identity: name, portrait (optional local file), pronouns, biography, alignment (optional), starting level (default 1), rules profile.
2. Ancestry/race: base and subrace where available, traits, ability adjustments, size, speed, languages, senses and resistances.
3. Class: hit die, saving throw proficiencies, skill choices, equipment options, class features, subclass when eligible, multiclass prerequisites for higher-level creation.
4. Background: skills, tools, languages, equipment, personality traits, ideals, bonds and flaws; resolve overlapping proficiencies according to rules.
5. Ability scores: standard array, 27-point buy, rolled 4d6 drop lowest, or validated manual assignment. Show base and final scores separately. Reject illegal point costs or duplicate array allocations.
6. Proficiencies and features: allocate choices exactly; expertise, tool and weapon proficiency, fighting style and other applicable class options; enforce prerequisites and level gates.
7. Equipment: class/background packages or starting gold where supported, choose alternatives, ammunition, quantities, coins, equipped hands, armor and shield.
8. Magic: select permitted cantrips, known/prepared spells, spellcasting ability, focus/components, slots and special resources; enforce class-specific limits. Noncasters skip irrelevant steps.
9. Review: calculated modifiers, proficiency, AC, HP, initiative, passive perception, attacks, saves, movement, spell DC and spell attack. Explain calculation sources. Validate on backend and create atomically.

### Character lifecycle

Character sheet supports editable biography, inventory stacks, equipment slots, currency denominations, attunement, encumbrance (optional rules), temporary HP, hit dice, exhaustion, conditions, death saves, spell preparation, slots and limited-use abilities. Show derived values and contributing modifiers. Short/long rests and leveling are commands, not direct uncontrolled field edits. Support XP or milestone advancement, levels 1–20, ASI/feats as available in profile, subclass features, and multiclass progression with separate class levels and correct slot calculations. Track character templates separately from runtime campaign state so one campaign cannot corrupt another. Joining a campaign snapshots or explicitly imports character state; exporting advancement back to a roster is explicit.

Parties: named collections of characters, active roster, marching order, party inventory, pooled currency if enabled, member control assignments, recruit/remove outside combat. Preserve departed character history. Solo player can control all PCs. Character death does not delete records; support replacement and authored resurrection where rules allow.

## 5. Compendium and content model

Provide searchable, sortable, filterable collections with detail pages, cross-links, create/edit/clone/import/export for homebrew. Built-in rules content is immutable; copy to edit. All references use stable IDs, never display names. Separate mechanical fields from descriptive text.

| Collection | Required structured information |
|---|---|
| Ancestries/subraces | ability modifiers, traits, size, speed, languages, senses |
| Classes/subclasses | hit dice, progression tables, features, proficiencies, spellcasting progression |
| Backgrounds | skills, tools, language choices, starting gear, features |
| Feats/features | prerequisites, grants, modifiers, uses, recharge, activation |
| Skills/abilities | ability links, descriptions, proficiency rules |
| Weapons | damage dice/type, range, properties, proficiency category, cost/weight |
| Armor/shields | AC formula, Dex cap, strength requirements, stealth, cost/weight |
| Equipment/items | quantity, category, price, weight, charges, consumability, use effects |
| Magic items | rarity, attunement requirements, charges, effects |
| Spells | level, schools, lists, casting time, range, components, duration, concentration, targets, save/attack, scaling, executable effects |
| Monsters | CR, XP, size/type, AC, HP, movement, ability scores, saves, skills, senses, languages, defenses, traits, actions, reactions, legendary actions where applicable |
| NPCs | stat block/template, public description, private motivations, faction, dialogue hooks, disposition, inventory |
| Conditions | effects, duration, stacking, removal rules |
| Hazards/traps | detection, trigger, save, effect, repeat/disarm rules |
| Treasure/loot | weighted tables, currencies, item grants, unique reward keys |
| Other | languages, tools, vehicles/mounts, services, shops, terrain, travel and encounter tables |

Content records include `id`, `ruleset_id`, `kind`, `name`, `source`, `source_version`, `license`, `tags`, `description`, `mechanics`, `revision`. Import validates types, references and effect support. Report counts by category and executable coverage; distinguish reference-only entries from automated entries. Never invent missing official stats or claim unsupported spells work. Reference-only content can be read but must not appear as an executable action until implemented or explicitly mapped to a supported homebrew effect.

Ship a useful attributed SRD corpus, not merely five hardcoded demo entries. Target all SRD categories and legal character paths, with a machine-generated coverage report against the source dataset. For complex mechanics, implement incrementally and list exclusions honestly. Use the official SRD at https://www.dndbeyond.com/srd; retain exact attribution required by the chosen document, CC BY 4.0 license link https://creativecommons.org/licenses/by/4.0/, and indicate modifications. Do not bundle proprietary settings, art or adventures. Record provenance for any additional data source. No scraping protected rulebooks.

## 6. Campaign and adventure management

A campaign is an ordered collection of adventure references (with optional conditional unlocks), party, rules profile, campaign flags, world clock, advancement policy, journal and session history. Create, edit, archive, duplicate, import/export and resume. Pin adventure revisions when play begins. Campaign manager supports reorder, start adventure, completion/failure outcomes, prerequisites, carry-forward flags, rewards, and transition to next unlocked adventure. Do not reset HP/inventory between adventures unless explicitly specified.

An adventure is a portable JSON graph, not a Python script. Nodes represent locations, scenes or encounters, including dialogue, puzzles, traps, combat, shops, travel, rests and endings. Links can branch, converge, loop, or depend on conditions. Nodes contain read-aloud narration and separately protected DM-only data. Each visit can select text variants by state; first-visit effects execute once by default. A campaign can reuse a definition with independent runtime state.

### Adventure schema (illustrative valid shape)

```json
{
  "schema_version": "1.0.0",
  "id": "missing-relic",
  "revision": 1,
  "ruleset_id": "srd-5.1",
  "title": "The Missing Relic",
  "recommended_levels": [1, 2],
  "start_node_id": "gate",
  "initial_flags": {"clue_found": false},
  "nodes": [
    {
      "id": "gate",
      "type": "location",
      "title": "The Old Gate",
      "narration": "Rain falls on a locked iron gate. A narrow path leads around the wall.",
      "actions": [
        {
          "id": "search",
          "label": "Inspect the gate",
          "kind": "check",
          "when": {"op": "eq", "path": "adventure.flags.clue_found", "value": false},
          "check": {"ability": "wis", "skill": "perception", "dc": 12},
          "outcomes": {
            "success": {"text": "You find a concealed latch.", "effects": [{"type": "set_flag", "scope": "adventure", "key": "clue_found", "value": true}]},
            "failure": {"text": "You find no way to open it."}
          },
          "repeat": "once_per_actor"
        },
        {
          "id": "latch",
          "label": "Open the concealed latch",
          "kind": "transition",
          "when": {"op": "eq", "path": "adventure.flags.clue_found", "value": true},
          "target_node_id": "vault"
        },
        {"id": "path", "label": "Follow the path", "kind": "transition", "target_node_id": "vault"}
      ]
    },
    {"id": "vault", "type": "ending", "title": "The Vault", "narration": "The missing relic rests on a stone pedestal.", "ending": {"outcome": "success", "effects": []}, "actions": []}
  ]
}
```

Define formal JSON Schema and Pydantic models for this shape and extensions: metadata, authorship, assets, map coordinates, narration variants, entry/exit effects, NPC placements, encounter definitions, dialogue trees, environmental effects, objectives, timers, reward tables, ending outcomes. IDs unique within scope. References must exist and rules profiles match. Use discriminated unions for actions, predicates and effects. Validate reachable endings, start node, broken links, impossible references, duplicate IDs and accidental dead ends; permit intentional loops with a warning. Never execute arbitrary code from imported JSON. Bound graph size, nesting, assets and automatic transitions.

### Predicates and effects

Allowlisted predicate operations: all, any, not, eq, ne, lt, lte, gt, gte, has_item, has_condition, has_feature, visited, objective_state, encounter_state. Resolve only documented state paths, with defined missing-value semantics. Effects: set/increment flag, journal entry, reveal clue, grant/remove item, grant XP/currency, damage/heal, add/remove condition, change disposition, spawn encounter, advance time, update objective, transition node, complete adventure. Validate effect arguments and apply transactionally. Unique effect keys prevent duplicate treasure and first-visit effects. No eval, shell execution, SQL interpolation, remote URLs or arbitrary filesystem access.

### Adventure Studio

Support JSON import/export, visual node list and graph (click nodes, show edges and start/end), form-based node editor, narration, action and outcome editor, encounter/loot picker, predicate builder, validation report, and playtest with isolated temporary save. JSON source editor is a secondary interface with line-level errors. Version changes create a revision; running campaigns stay pinned. Import preview reports warnings and errors before committing. Export includes referenced homebrew definitions or a dependency manifest.

## 7. Deterministic Dungeon Master engine

Model gameplay as a state machine: `exploration`, `dialogue`, `pending_roll`, `combat`, `rest`, `shopping`, `adventure_complete`, `party_defeated`. Each state has explicit allowed commands and transitions. A pending roll stores the initiating mode and continuation, so it returns to the correct mode after resolution. No background process is needed to keep gameplay alive.

Action generation algorithm:

1. Load session snapshot, pinned definition and active character.
2. Combine authored node actions with context-appropriate generic actions (inspect, move, talk, use item, cast eligible spell, inventory, rest, etc.).
3. Evaluate predicates, actor requirements, resources, targets, turn restrictions and repeat policy.
4. Return only player-visible choices with stable action IDs, labels, input descriptors and availability reasons when appropriate. Never expose secret conditions or hidden branches.
5. On command submission, re-evaluate availability on server using current revision.
6. Resolve immediately or persist a pending choice/roll; append narration and mechanical events; apply effects, update objectives, transition state, and recompute available actions.
7. Commit events, resources, session state and idempotency record atomically; return updated public snapshot.

Use authored narrative templates with allowlisted substitutions (character name, target name, item, roll result); provide generic rule-result templates for combat and checks. Escape untrusted markup. Narration is coherent but bounded by authored data; do not pretend to support unrestricted player dialogue. Dialogue choices can change disposition, reveal information, open trade or initiate combat. Puzzles use finite choices or exact normalized answer matching; no AI judge. NPC behavior uses priority rules and declared tactics. Environment tracks lighting, terrain, visibility, hazards, elapsed time, triggers, weather tags and encounter-specific changes.

### Dice and resolution

Backend dice service supports bounded expressions such as `2d6+3`, validates syntax, records individual results and modifiers, uses injectable seeded RNG for tests and secure OS randomness for normal play. Never accept client-chosen outcomes. A pending roll includes UUID, actor, action, dice spec, modifiers, visibility, continuation and session revision; roll command consumes it exactly once. Advantage/disadvantage roll two d20 and select appropriately; cancel when both apply. Persist result before returning. Rules handle ability checks, contests, saves, attacks, damage, healing, critical hits, proficiency, expertise and passive checks. Natural 1/20 handling depends on roll type and rules profile, not a universal automatic success rule. Hidden rolls and DCs remain server-side. Log explanations of public outcomes.

## 8. Combat and rules engine

### Combat model

Grid-based tactical combat on a square 5-ft grid with optional walls, doors, difficult terrain, line of sight, cover, occupied cells and tokens. Keyboard-accessible coordinate selection as an alternative to mouse. Use a documented diagonal movement rule. For mapless encounters, generate a simple bounded encounter arena with defined spawn positions. Never replace distance with arbitrary labels while claiming precise range enforcement.

Combat initialization creates distinct runtime actors from monster/NPC templates, rolls initiative, applies tie rules, sets round and turn, initializes action/bonus action/reaction/movement budgets, and retains pre-existing conditions. Players select move, attack, cast, dash, disengage, dodge, help, hide, ready, search, use object, or end turn as supported. Include targeting, reach/range, opportunity attacks and reaction prompts. Movement spends movement budget; action economy prevents repeated illegal attacks. Extra Attack is represented by an attack action with multiple strikes, not multiple actions. Reactions reset at the correct time. NPC turns run bounded deterministic action sequences and pause for relevant player reactions.

### Resolution order

Validate actor and target -> spend/reserve resources -> resolve movement/check/attack/save -> resolve damage/healing and defenses -> apply conditions and concentration checks -> process triggers/reactions -> evaluate deaths/victory -> append events and persist. Define ordering explicitly for simultaneous triggers. Allow player choices for optional features instead of auto-spending them silently.

Implement AC calculations, attack modifiers, advantage/disadvantage, critical damage dice, resistance/immunity/vulnerability, temp HP absorption, healing caps, unconsciousness, death saves, stabilization, concentration, condition effects, initiative, movement, cover, spell slots, saving throw effects, limited-use features, recharge rolls, multiattack, rest/recovery, proficiency, XP and level thresholds. Handle grapple/shove, area effects, summons and ongoing effects through typed mechanisms. Legendary actions, lair actions, unusual transformations and complex spells require individual coverage tests before enabling them. Keep a rules coverage matrix with source section, implementation and test ID.

### Effect system

Typed effects include damage, heal, grant temp HP, apply condition, move/push, modify roll, modify AC, resource restoration, summon, area zone, ongoing save and concentration-linked effects. Effects have duration and timing (start/end turn, elapsed minutes, encounter end, rest, concentration); expiration is deterministic. Spell records declare targeting, attack/save, scaling, components and effects; generic interpreter handles common cases, dedicated handlers handle exceptions. Validate range, slots, preparation, components and concentration. Track inventory consumption when required. Never allow description text alone to imply executable behavior.

### NPC/monster tactics

Priority-based behavior with explicit target policies: heal ally under threshold, use recharge/area attack when legal, attack reachable enemy, move toward target, retreat at morale threshold, otherwise dodge/end turn. Stable tie-breaker or recorded RNG. Respect movement, visibility, resources and conditions. Tactics cannot inspect hidden player information beyond permitted mechanical observations. Stop after a finite action budget; detect lack of progress. Expose public narrative, not internal tactical rules. Combat ends on authored objective, surrender, escape, all enemies defeated, or party defeat, and applies rewards once.

## 9. Persistence and database design

Use normalized columns for identity, ownership, references, searchable properties and constraints; JSON columns for versioned mechanical payloads and snapshots. UUIDs or stable textual IDs. UTC timestamps. Enable foreign keys on every connection. Single-writer transaction strategy, optimistic session revisions, migrations and backup/restore.

| Table | Purpose / principal fields |
|---|---|
| rulesets, content_records, content_revisions | rules profile, kind, stable ID, source, revision, mechanics JSON |
| characters, character_drafts, character_classes | identity, choices, level/class, draft state |
| character_inventory, character_spells, character_features | item instances, quantities, prepared/known spells, feature choices |
| parties, party_members | roster, ordering, control assignment |
| campaigns, campaign_adventures | metadata, ordering, unlock conditions, pinned revisions |
| adventures, adventure_revisions | validated original JSON, schema version, hash |
| sessions, session_characters | current node, mode, revision, clock, isolated runtime character state |
| session_flags, node_visits, objectives | scoped flags, visit counters, quest state |
| encounters, combatants, active_effects | round/turn, grid position, HP/resources, duration |
| pending_actions, dice_rolls | action context, continuation, result, visibility, consumed status |
| game_events, command_receipts | ordered append-only events, command UUID, response and revision |
| reward_receipts, settings | unique reward keys, local configuration |

Choose a transactional snapshot-plus-event-log model: snapshots are authoritative for fast resume; ordered events provide auditability and transcript reconstruction. Do not claim full event sourcing unless replay of every event is implemented. Store event schema versions. No cascade deletion of historical events. Session state, RNG result, reward receipt and event sequence commit in one transaction. Reject stale revision with HTTP 409; return current public state for refresh. Idempotency keys return the existing result for identical retry; reject reuse with different payload. Crash before commit must leave no partial action.

Backups use SQLite backup API (not naive copying of a live WAL database), include manifest/version/checksum and local asset files. Restore validates integrity, creates a pre-restore backup, and rejects unsupported future schemas. Test restart, concurrent submissions, duplicate clicks, failed transactions and migration from earlier schema.

## 10. API contract

Prefix `/api/v1`; JSON request/response; OpenAPI generated from typed DTOs. Consistent error envelope `{code, message, details, request_id}`. Pagination/filter/sort on lists. Public play endpoints use explicit projections, never raw ORM records or adventure definitions.

| Method/path | Purpose |
|---|---|
| GET /health | backend/database health, app/rules version |
| GET /rulesets | available profiles and coverage |
| GET/POST /content | list/search and create homebrew |
| GET/PATCH/DELETE /content/{id} | detail, revision, archive |
| POST /content/import | validate/preview/commit content bundle |
| GET/POST /characters | roster/create validated character |
| GET/PATCH /characters/{id} | sheet/biography updates |
| POST /characters/validate | wizard choices and derived preview |
| GET/POST /character-drafts | resume wizard |
| PATCH /character-drafts/{id} | save wizard progress |
| GET/POST /parties | roster management |
| PATCH /parties/{id} | membership and ordering |
| GET/POST /campaigns | list/create |
| GET/PATCH /campaigns/{id} | adventure ordering, configuration |
| GET/POST /adventures | library/create definition |
| POST /adventures/validate | schema and semantic validation |
| POST /adventures/import | import preview and commit |
| GET/PATCH /adventures/{id} | definition/revision editor |
| GET /adventures/{id}/export | portable JSON |
| POST /campaigns/{id}/sessions | start/resume with party snapshot |
| GET /sessions/{id} | public game state and actions |
| GET /sessions/{id}/events | public transcript after sequence cursor |
| POST /sessions/{id}/commands | authoritative game command |
| POST /sessions/{id}/rolls | pending or free dice roll, same transactional pipeline |
| POST /backups | local backup |
| POST /backups/restore | explicit validated restore |

Command example:

```json
{"command_id":"unique-uuid","expected_revision":14,"type":"select_action","actor_id":"pc-1","payload":{"action_id":"search","target_ids":[]}}
```

Response returns new revision, public events, updated character/encounter view, available actions and optional pending roll. Other command types: choose_target, roll_pending, free_roll, move, attack, cast_spell, use_item, equip_item, dialogue_choice, end_turn, reaction_choice, rest, level_up, trade, journal_update, advance_adventure. Implement polling or SSE only if useful; local request/response is sufficient initially. No gameplay mutation through generic PATCH endpoints.

## 11. Local operation and security

Bind server to 127.0.0.1 by default. Dev proxy keeps same-origin API; production serves Angular assets and SPA fallback, excluding API routes. No public deployment/authentication in initial scope; explicitly separate adventure authoring view from player view, acknowledging that the local operator can access author data. Restrict allowed origins, validate upload sizes/types, prevent path traversal, reject unknown schema fields where appropriate, sanitize rendered user content, parameterize database operations. No imported executable scripts. Use local filesystem assets with safe generated filenames. Logs must not expose hidden gameplay information through public endpoints.

Provide scripts `setup.sh`, `dev.sh`, `build.sh`, `run.sh`, `test.sh`, `backup.sh`; document exact ports and commands, dependency versions, database location, reset procedure and offline operation. Scripts must not delete existing data on startup. Production startup should use a built frontend and persistent database, not require two development servers. No administrator privileges required.

## 12. Original demonstration campaign

Ship an original campaign, **The Echoes of Stonebridge**, with three adventures and at least 15 total meaningful nodes. Suggested sequence:

- **The Missing Relic:** village arrival, witness dialogue, branching gate/forest route, hidden clue, trap, combat with SRD creatures, relic recovery or failure ending.
- **Beneath the Mill:** unlock based on prior clue or alternate route, shop/rest opportunity, skill challenge, environmental hazard, combat, rescue and consequential choice.
- **The Watchtower:** branching entry, social or combat resolution, boss encounter with deterministic tactics, treasure, campaign conclusion.

Provide a ready-to-play sample party and the ability to use wizard-created PCs. Include at least one caster and martial character. Use attributed SRD stat blocks, original narration and maps. Sample must demonstrate failure branches, alternate success paths, revisits without duplicated rewards, campaign flag carry-forward, save/resume, combat, spellcasting, rest, level-up and a real campaign ending. Do not force every encounter to be won by combat.

## 13. Implementation roadmap and stage gates

Work in order, keeping the app runnable after each milestone. Implement vertical slices rather than generating all UI shells first. Each milestone includes migration/API/domain/UI tests as applicable. Commit progress locally; no remote push unless requested.

| Milestone | Deliverables | Acceptance gate |
|---|---|---|
| M0 Foundation | toolchain checks, repo, scripts, Angular shell, Python API, SQLite migrations | clean install, build, health endpoint, persistence smoke test |
| M1 Rules/content | rules profile, import validation, attributed corpus, compendium CRUD/search | import report, reference integrity, homebrew roundtrip |
| M2 Characters | wizard, derived stats, sheet, draft/save, inventory, party | create martial and caster without invalid choices; reopen exact state |
| M3 Adventure format | graph schema, predicates/effects, import/export, campaign ordering | reject broken links, roundtrip sample, persist revisions |
| M4 Play vertical slice | DM transcript, contextual actions, checks, pending dice, flags, branching | complete noncombat mini-adventure, restart pending roll, duplicate command safe |
| M5 Combat | grid, initiative, movement, action economy, attacks, conditions, NPC tactics | complete multi-round fight, death/reactions, resume mid-turn |
| M6 Magic and advancement | spell effects, resources, rests, XP/leveling, features | caster combat, concentration, slot/rest and level tests |
| M7 Expanded gameplay | dialogue, traps, shops, loot, travel, puzzles, objectives | multiple routes with consequences and no duplicated loot |
| M8 Adventure Studio | graph editor, forms, validation, isolated playtest | create branching adventure in UI and play exported/reimported copy |
| M9 Campaign demo | three adventures, party, unlocks, campaign endings | full end-to-end campaign including alternate branches |
| M10 Hardening | backup/restore, accessibility, error states, coverage report, production build | all critical tests pass, no dead UI, offline restart and final audit |

Within M1/M6, split large rule/content coverage into small independently tested batches. Do not stop at a successful demo while claiming complete 5e coverage. Track unfinished features explicitly. Avoid introducing an AI subsystem even as a placeholder.

## 14. Test and acceptance matrix

- **Rules unit tests:** ability modifier floor, proficiency level boundaries, point-buy validation, armor Dex caps, proficiency/expertise, advantage cancellation, attack critical dice vs modifiers, save vs attack natural 20, damage defenses, temp HP, death saves, concentration and duration, multiclass spell slots, rests and leveling. Use exact expected outcomes from chosen SRD and seeded/fixture dice.
- **Adventure unit tests:** predicate truth tables, invalid/missing references, first-visit and repeat policy, branching success/failure, loops, inaccessible secret actions, effect atomicity, reward uniqueness, revision pinning, automatic transition bound.
- **Combat tests:** initiative/tie ordering, movement/terrain/cover, action and reaction budgets, opportunity attacks, conditions, target validity, NPC termination, surrender/flee, defeat and victory, spell targeting and resources.
- **Integration tests:** actual SQLite temporary database, migration, transactional rollback, foreign keys, simultaneous commands with same revision, idempotent retry, public redaction, pending-roll resume, party snapshot isolation, import/export, backup/restore.
- **Frontend tests:** wizard branching and validation, API errors, action controls, target picker, dice tray, transcript, combat tracker, graph editor, responsive/keyboard behavior. Real API integration for end-to-end tests; mocks acceptable only in isolated UI unit tests.
- **End-to-end scenario A:** create fighter, start campaign, fail check, use alternate branch, win encounter, receive loot, restart, advance adventure.
- **Scenario B:** create caster, cast spell using slot, maintain/lose concentration, finish combat, rest, level up and confirm derived stats.
- **Scenario C:** create adventure in Studio, export, import, play to ending with alternative route; verify no hidden fields in public API.
- **Scenario D:** terminate server while awaiting roll, restart, resolve once, retry identical command, verify no duplicate effects; repeat mid-combat and after backup restore.
- **Manual audit:** every visible button and route tested, no console errors during sample campaign, empty/loading/error states, keyboard navigation, readable layout at desktop and tablet widths, real production build works without internet.

Definition of done: actual commands executed and results recorded; frontend build, backend tests and critical E2E pass; demo campaign playable; persistent state verified; README accurate; no fabricated test results. Report exact rule/content counts, unsupported mechanics, failed tests and known issues. Distinguish implemented, partially implemented and planned features.

## 15. Instructions for the Pi implementation agent

Read this plan in full before coding. Inspect the working directory and toolchain. Create `PROGRESS.md` with milestone checklist, decisions, commands run, actual results and next action. Keep `AUTO_DM_PLAN.md` unchanged unless the operator authorizes a change; document deviations separately. Build M0 then proceed in dependency order, autonomously within the workspace. Do not request approval for routine implementation decisions. Ask only when a genuinely blocking choice cannot be resolved safely; otherwise record assumptions. Do not install global software, use paid services, overwrite unrelated files or commit secrets.

At each milestone, run tests and build, fix regressions before advancing, and update progress with actual evidence. If context becomes constrained, persist a concise handoff including files changed, current failures, next command, and milestone state. Do not substitute TODOs or static mock screens for required functionality. If a feature is too complex for current iteration, disable unavailable actions with an explanation, track the gap and continue the playable core. Keep domain modules small and testable. Final handoff includes startup instructions, test summary, content coverage, sample campaign walkthrough and remaining gaps.

## 16. Reference and design decisions

- Official SRD and licensing: https://www.dndbeyond.com/srd (SRD 5.1 and 5.2.1 available under CC BY 4.0; selected 5.1 for initial profile).
- Angular version compatibility: https://angular.dev/reference/versions (verify exact selected patch requirements at implementation time).
- Angular release policy: https://angular.dev/reference/releases.
- JSON Schema: https://json-schema.org/draft/2020-12.

Assumptions: local single-session operator with one or more controlled PCs, 2014 SRD baseline, tactical grid, FastAPI/SQLAlchemy, and original sample campaign. These are proposed implementation defaults, not additional user requirements. Full proprietary 5e content, open-ended improvisation, AI narration, internet multiplayer, voice, and commercial deployment are outside initial scope. The plan specifies intended behavior; no application has been built or tested by preparing this document.

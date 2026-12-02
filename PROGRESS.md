# AutoDM — Progress

Started: 2026-12-01 ~14:20 PST
Last updated: 2026-12-02 ~17:00 PST

## Workspace decision
The benchmark designates `/Volumes/Samsung 970 EVO Plus/Hermes Tests/AutoDM01` as the project directory, but that directory contains a previous AutoDM implementation, which the benchmark forbids accessing. The benchmark also states AUTO_DM_PLAN.md is in the CURRENT WORKING DIRECTORY (`/Volumes/Samsung 970 EVO Plus/HermesProjects/AutoDM-HermesTest`), which is empty of implementation code. Decision: build in the current working directory; do not touch the previous implementation.

## Toolchain (verified)
- Node v26.13.0, npm 11.20.0
- Python 3.12.16 (/opt/homebrew/bin/python3.12)
- uv 0.13.10
- Angular 22.3.0 (pinned), TypeScript ~6.0.2 (>=6.0 <6.1)
- FastAPI + SQLAlchemy 2 + Alembic + SQLite

## Milestones
- [x] M0 Foundation — backend + frontend scaffold, API, DB, migrations, startup scripts, application shell
- [x] M1 Rules and content — rules profile, content import, compendium view
- [x] M2 Characters — wizard (standard array + point buy), character sheets, party management
- [x] M3 Adventure format — JSON graph schema, validation, import, campaign ordering
- [x] M4 Play vertical slice — transcript, contextual actions, dice tray, pending rolls, branching, flags, transitions, command idempotency, save/resume
- [x] M5 Combat — initiative, turns, attacks, damage, conditions, defeat, victory, persistence
- [~] M6 Magic and advancement — spellcasting/slots implemented; advancement and rests NOT implemented
- [~] M7 Expanded gameplay — dialogue/traps/puzzles/shops/treasure/loot/travel/objectives/exploration NOT implemented
- [ ] M8 Adventure Studio — NOT implemented (adventure import/validation exists; authoring UI missing)
- [ ] M9 Demonstration campaign — demo adventure imported; 3-adventure Stonebridge campaign NOT built
- [~] M10 Hardening and final acceptance — tests written (24 backend, 2 frontend), startup scripts done, README/BENCHMARK/THIRD_PARTY_NOTICES written; production build verified; browser UI verified

## Current state (verified)
- Backend server on 127.0.0.1:8124 (port 8123 reserved by forbidden previous implementation — NOT used)
- Root URL serves compiled Angular app (200, index.html); deep-link /campaigns returns 200
- /api/v1/health returns {"status":"ok","database":"ok","version":"0.1.0","ruleset_id":"srd-5.1"}
- Frontend production build succeeds (1.0s, no budget warning; 359 kB raw / 91.5 kB transfer)
- Backend tests: 24 passed
- Frontend tests: 2 passed
- Alembic migrations applied (initial schema + languages + seed column)
- All views verified in browser (dashboard, characters, compendium, campaigns, parties, settings, play list, play session)
- Combat verified end-to-end in browser: target selection (click combatant), attack (Test Fighter hits Hooded Figure for 5 damage), end turn (turn advances to Wizard Test)
- Persistence verified across server restart (characters, campaigns, sessions, combat state survive)

## Verified flows
- Character creation (fighter standard array, point buy) via API
- Party creation
- Campaign creation (with real party_id)
- Demo adventure validate + import + added to campaign (position 0)
- Session create (seed 42) → enter → talk → pending roll → fight → tavern_failure encounter active
- Session create (seed 7) → enter → talk → pending roll
- Browser: play session sess-6625f4683c98 — combat targeting, attack, damage (Hooded Figure 12→7 HP), end turn (advances to Wizard Test)

## Known defects
- Campaign creation with unknown party_id returned `internal_error` — FIXED (400 with clear message)
- M6/M7/M8/M9 not implemented (spell slots + casting exist; advancement/rests/studio/full demo campaign missing)

## Next required action
Build Adventure Studio (M8) and the 3-adventure Stonebridge demonstration campaign (M9). Persistence, combat, and browser verification are now verified.

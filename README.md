# AutoDM — Automatic Dungeon Master

A deterministic, local-first Dungeons & Dragons 5th Edition role-playing application.

AutoDM is a full-stack application with a Python FastAPI + SQLite backend that is the authoritative source of game state, and an Angular 22 frontend that submits typed commands and renders authoritative backend responses. It requires **no LLM**, no external inference provider, no external accounts, and no network access once dependencies and content are installed.

## Architecture

```
AutoDM-HermesTest/
├── AUTO_DM_PLAN.md          # Benchmark specification (unmodified)
├── PROGRESS.md              # Live milestone tracker
├── BENCHMARK.md             # Benchmark log
├── README.md                # This file
├── THIRD_PARTY_NOTICES.md   # License/attribution
├── content/                 # Adventures, rulesets, schemas
├── scripts/                 # start.sh, stop.sh, test.sh, seed_content.py
├── backend/                 # Python FastAPI application
│   ├── autodm/
│   │   ├── config.py
│   │   ├── api/            # main app + routers
│   │   ├── domain/         # dice, rules, adventure, combat
│   │   ├── services/       # engine, content_import
│   │   └── db/             # session, models, Alembic migrations
│   └── tests/              # pytest suite
├── frontend/                # Angular 22 application
│   └── src/app/
│       ├── app.ts/html/css # Shell
│       ├── services/api.ts
│       └── views/          # dashboard, characters, wizard, parties, compendium, campaigns, play, settings
└── data/                   # SQLite database (gitignored)
```

## Requirements

- macOS (developed on Apple Mac Studio M5 Max)
- Node.js 22+ (developed with v26.13.0)
- Python 3.12+ (developed with 3.12.16)
- [uv](https://docs.astral.sh/uv/) for Python dependency management

## Quick start

```bash
# Start the production application (builds frontend + backend, serves on 127.0.0.1:8124)
./scripts/start.sh
```

Then open http://127.0.0.1:8124/ in a browser.

To stop the application:

```bash
./scripts/stop.sh
```

To run the tests:

```bash
./scripts/test.sh
```

## Development

### Backend

```bash
cd backend
uv venv --python 3.12
uv pip install --python .venv/bin/python fastapi uvicorn pydantic sqlalchemy alembic pytest httpx python-multipart jsonschema
uv run alembic upgrade head
uv run uvicorn autodm.api.main:app --host 127.0.0.1 --port 8124 --reload
```

### Frontend

```bash
cd frontend
npm install
npx ng serve
```

The Angular dev server runs on http://localhost:4200/ and proxies `/api/v1` to the backend (see `frontend/proxy.conf.json`).

## Production mode

The Python backend serves the compiled Angular application directly from `frontend/dist/frontend/browser` with SPA route fallback. Run:

```bash
cd frontend && npx ng build
cd ../backend && uv run uvicorn autodm.api.main:app --host 127.0.0.1 --port 8124
```

## Seeding content

```bash
cd backend
uv run python ../scripts/seed_content.py
```

This seeds the `srd-5.1` ruleset and the demo content records (races, classes, monsters, equipment, spells).

## API overview

- `GET  /api/v1/health` — health check
- `GET  /api/v1/rulesets` — list rulesets
- `GET  /api/v1/content` — searchable compendium records
- `GET/POST /api/v1/characters` — character list/create
- `GET/POST /api/v1/parties` — party list/create
- `GET/POST /api/v1/campaigns` — campaign list/create
- `GET/POST /api/v1/adventures` — adventure list/create
- `POST /api/v1/adventures/validate` — validate an adventure graph
- `GET/POST /api/v1/sessions` — session list/create
- `GET  /api/v1/sessions/{id}` — session state (public view, no DM secrets)
- `POST /api/v1/sessions/{id}/command` — send a typed game command
- `POST /api/v1/sessions/{id}/free-roll` — free dice roll
- `GET  /api/v1/backups` — list backups
- `POST /api/v1/backups` — create a backup
- `POST /api/v1/backups/restore` — restore a backup
- `GET/PUT /api/v1/settings` — settings

## Testing

```bash
cd backend && uv run pytest -q
cd frontend && npx ng test --watch=false --no-progress
```

Backend: 24 tests (dice, rules, API integration). Frontend: 2 tests (app shell).

## Determinism

The engine uses a `random.Random` instance seeded per session. Session creation persists the seed on the `Session` row, so deterministic replay works across process restarts.

## Coverage

See `PROGRESS.md` for the current milestone status and `BENCHMARK.md` for the engineering log. M6 (advancement), M7 (expanded gameplay), M8 (Adventure Studio), and M9 (full Stonebridge campaign) are not yet implemented.

## License

See `THIRD_PARTY_NOTICES.md` for licensing and attribution. SRD 5.1 content is licensed under CC-BY-4.0; adventure content in this repository is original.

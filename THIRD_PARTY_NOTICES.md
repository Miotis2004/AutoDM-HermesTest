# Third-Party Notices

AutoDM is a deterministic, local-first Dungeons & Dragons 5th Edition role-playing application. It is built on open-source components and licensed SRD content.

## SRD 5.1 Content

The D&D 5e rules baseline is the 2014-compatible System Reference Document 5.1 (SRD 5.1), licensed under the Creative Commons Attribution 4.0 International License (CC-BY-4.0).

- Source: https://www.dndbeyond.com/srd (licensed SRD content)
- Attribution: "System Reference Document 5.1", derived from Dungeons & Dragons 5e by Wizards of the Coast, licensed under CC-BY-4.0.
- Copyright © Wizards of the Coast LLC and licensed under CC-BY-4.0.

This repository does not redistribute the full SRD corpus. It includes original rule data (races, classes, spells, monsters, equipment) derived from SRD 5.1 content and original adventure content.

## Original Adventure Content

All adventure narration, node text, and the demo adventure "Echoes of Stonebridge" are original to this project. They are not reproduced SRD content.

## Open-Source Dependencies

- Angular 22 (MIT) — frontend framework
- TypeScript 6 (Apache-2.0) — frontend language
- FastAPI (MIT) — backend framework
- SQLAlchemy 2 (MIT) — ORM
- Alembic (MIT) — migrations
- SQLite (public domain) — database
- pytest (MIT) — testing
- uv (Apache-2.0) — Python dependency management

See `frontend/package-lock.json` and `backend/pyproject.toml` for exact pinned versions.

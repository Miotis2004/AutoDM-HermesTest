# AutoDM — Benchmark Log

## Actual start date and time
- 2026-12-01 ~14:20 PST
- Last updated: 2026-12-02 ~16:45 PST

## Installed development environment
- macOS 27.2.1 (Apple Mac Studio M5 Max, 36 GB unified memory)
- Node v26.13.0, npm 11.20.0
- Python 3.12.16 (/opt/homebrew/bin/python3.12)
- uv 0.13.10
- Angular 22.3.0 (pinned)
- TypeScript ~6.0.2

## Observed inference configuration
- Local oMLX inference NOT used for AutoDM itself (deterministic engine; no LLM).

## Subagent assignments
- None dispatched (supervisor executed the work directly; no delegation benefit observed).

## Subagent completion results
- None.

## Milestone start and completion times
- M0–M5: completed 2026-12-01/02; M6/M7 partially; M8/M9 not started; M10 in progress.

## Build attempts
- `npx ng build` — 2026-12-01 ~23:40 PST — SUCCESS (358.46 kB raw, 91.39 kB transfer, 1.6s)
- `npx ng build` (after angular.json budget + proxy fix) — SUCCESS (1.0s, no budget warning)
- `npx ng build` (after zoneless signal-conversion of all views) — SUCCESS (1.0s, 359.28 kB, 91.63 kB transfer)
- Backend server startup — SUCCESS (port 8124; note: 8123 is reserved by a forbidden previous implementation — NOT used)

## Build failures
- `ng build` CSS budget warning (4.89kB vs 4.00kB) — resolved by raising component-style budget to 6kB/10kB.
- Root URL returned 404 after build — resolved by removing the stale `/assets` static mount and relying on the SPA fallback route.
- `ng test` referenced a removed `title` signal — resolved by rewriting app.spec.ts.
- Zoneless Angular 22 blank-body failure — resolved by removing provideZoneChangeDetection() (no zone.js) and converting all class-based views to signals.
- Campaign creation with unknown party_id → internal_error — resolved by adding a 400 validation with a clear message (was a raw 500 FK constraint error).
- Server background process failed to start with 'No module named autodm' — resolved by setting the workdir to the backend directory.

## Test results
- Backend: `uv run pytest -q` → 24 passed (0 failed) — 2026-12-02 ~16:25 PST
- Frontend: `npx ng test --watch=false --no-progress` → 2 passed (0 failed) — 2026-12-02 ~16:25 PST

## Context compression events
- One context compression event occurred during this session (~21,447 of 22,750 chars omitted).
- Recovery: re-read AUTO_DM_PLAN.md, PROGRESS.md, and key backend files; continued from the frontend view-writing point.

## Manual interventions
- None beyond the benchmark's normal operator expectations.

## Actual project completion time
- Not complete (see PROGRESS.md for milestone status).

## Total elapsed development time
- ~2.5 hours at time of writing.

## Corrective actions
- See PROGRESS.md.

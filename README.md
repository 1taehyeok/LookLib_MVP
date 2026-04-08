# LookLib MVP

LookLib is a locally reproducible MVP for in-store fashion outfit discovery. The implementation follows the planning documents in [`C:\LookLib\output`](C:\LookLib\output), with `FastAPI + PostgreSQL + Next.js` and a single-store pilot dataset sourced from the crawling CSV plus local image assets.

## Source Of Truth

Implementation decisions in this repository follow:

- [`C:\LookLib\output\data-model.md`](C:\LookLib\output\data-model.md)
- [`C:\LookLib\output\system-architecture.md`](C:\LookLib\output\system-architecture.md)
- [`C:\LookLib\output\ui-plan.md`](C:\LookLib\output\ui-plan.md)
- [`C:\LookLib\output\test-harness.md`](C:\LookLib\output\test-harness.md)

## Stack

- Backend: FastAPI
- Database: PostgreSQL + Alembic
- Frontend: Next.js with `/admin` and `/tablet`
- Tests: `pytest`, `vitest`, `Playwright`
- Orchestration: Docker Compose

## Repository Structure

- [`C:\LookLib\apps\api`](C:\LookLib\apps\api): FastAPI application and API tests
- [`C:\LookLib\apps\web`](C:\LookLib\apps\web): Next.js admin/tablet UI and frontend tests
- [`C:\LookLib\packages\db`](C:\LookLib\packages\db): DB models, ingestion pipeline, CLI, migrations
- [`C:\LookLib\packages\contracts`](C:\LookLib\packages\contracts): shared DTO types
- [`C:\LookLib\packages\ui`](C:\LookLib\packages\ui): shared UI primitives and theme
- [`C:\LookLib\infra\docker`](C:\LookLib\infra\docker): Docker Compose definition
- [`C:\LookLib\scripts`](C:\LookLib\scripts): setup, migrate, seed, reset, dev, and test scripts
- [`C:\LookLib\tests\e2e`](C:\LookLib\tests\e2e): Playwright scenarios
- [`C:\LookLib\storage\catalog-images`](C:\LookLib\storage\catalog-images): downloaded local catalog images

## Install

1. Run:

```powershell
pwsh ./scripts/setup.ps1
```

This creates the Python virtual environment, installs backend packages, installs frontend workspace dependencies with `pnpm@9.15.4`, and downloads the Playwright browser.

## Run

Initialize the local database and seed the full MVP dataset:

```powershell
pwsh ./scripts/db-reset.ps1
```

Start the full system with Docker Compose:

```powershell
pwsh ./scripts/dev.ps1
```

Important local URLs:

- Admin UI: [http://localhost:3000/admin](http://localhost:3000/admin)
- Tablet UI: [http://localhost:3000/tablet](http://localhost:3000/tablet)
- API health: [http://localhost:8000/health](http://localhost:8000/health)

Admin credentials:

- username: `admin`
- password: `looklib123`

## Data Pipeline

The ingestion path follows the Stage 1 design:

1. Validate `input/cralwling.csv`
2. Parse `temperature_range`
3. Split `mood` and `TPO` tags
4. Download catalog images into local storage
5. Merge manual metadata
6. Upsert items and tags
7. Seed outfits, sessions, interaction events, and POS fixtures

Useful commands:

```powershell
pwsh ./scripts/db-migrate.ps1
pwsh ./scripts/catalog-import.ps1
pwsh ./scripts/catalog-download-images.ps1
pwsh ./scripts/db-seed.ps1
pwsh ./scripts/pos-import-fixture.ps1
pwsh ./scripts/db-reset.ps1
```

Image serving:

- downloaded files are stored under `storage/catalog-images`
- the API statically serves the whole `storage` root at `/assets`
- catalog images are therefore browsed at `http://localhost:8000/assets/catalog-images/<filename>.jpg`
- the web app rewrites any `storage/...`, `/assets/...`, or bare catalog filename into the API asset URL

## Test

Run backend tests:

```powershell
pwsh ./scripts/test-api.ps1
```

Run frontend tests:

```powershell
pwsh ./scripts/test-web.ps1
```

Run E2E tests:

```powershell
pwsh ./scripts/test-e2e.ps1
```

Run the whole test suite:

```powershell
pwsh ./scripts/test.ps1
```

## KPI Attribution

The MVP does not do live POS integration. Instead, it computes attribution candidates from:

- a `location_lookup` interaction event
- a matching POS fixture/manual import purchase for the same item
- a purchase timestamp within 30 minutes of the lookup

That summary is exposed in the admin insights view and validated in the E2E harness.

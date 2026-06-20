# Creators Studio AI Monorepo

This repository is organized as a domain-oriented monorepo with ShipFree as the primary creator-facing shell.

## Canonical memory

Planning and architecture source of truth is under `docs/CORE/`.
Read `docs/CORE/00_PRECEDENCE.md` first.
Use `docs/README.md` for active vs historical document index.

## Governance docs

- Domain contract: `docs/CORE/40_DOMAIN_CONTRACT.md`
- Document lifecycle (archive vs delete): `docs/CORE/70_DOCUMENT_LIFECYCLE.md`
- Third-party registry: `docs/THIRD_PARTY_REGISTRY.md`

## Top-level layout

- shipfree/ - primary UX shell (auth, routing, workspaces, dashboards, creator interactions)
- packages/ - first-party reusable capabilities
- third_party/ - upstream external systems (integrated via adapters)
- services/ - background/runtime services (api, workers, scheduler, events)
- infrastructure/ - deployment and runtime assets
- docs/ - product and architecture docs
- scripts/ - automation and developer scripts

## Current aligned services

- services/api/ - FastAPI service with health endpoint
- services/workers/
- services/scheduler/
- services/events/

## Docker quick start

1. Ensure the external Docker network exists in your environment:
	- studio-stack_core
2. Start fast shell mode (no Archon engine container, API falls back to mock/CLI adapter):
	- docker compose -f docker-compose.yml up -d --build postgres api shipfree wkr-openmontage
3. Start full orchestration mode (dedicated Archon engine + Archon DB):
	- docker compose -f docker-compose.yml --profile orchestration up -d --build postgres archon-db archon api shipfree wkr-openmontage
4. Verify health:
	- curl http://127.0.0.1:18011/health
	- curl http://127.0.0.1:13900/api/health

## Runtime validation

- Adapter contract check:
	- python services/api/tests/validate_archon_adapter_contract.py
- Live Archon integration check (requires orchestration profile running):
	- python services/api/tests/validate_archon_engine_integration.py
- Deterministic intake-to-run lifecycle check:
	- python services/api/tests/validate_story_intake_run_e2e.py
- Archon third-party boundary governance check:
	- python scripts/validation/validate_archon_boundary.py --base-ref origin/main

## Studio harness topology

- `shipfree` service (container `app-web`): creator-facing shell
- `api` service (container `api-contract`): first-party FastAPI contract API
- `archon` service (container `archon-engine`): third-party orchestration engine
- `postgres` service (container `app-db`): app/auth/billing persistence
- `archon-db` service (container `archon-db`): Archon durability persistence
- `wkr-openmontage` service (container `openmontage-worker`): worker runtime

Notes:
- Service names are runtime DNS contracts in Docker Compose.
- Container names are operational labels and can be changed with lower risk.
- The existing `postgres_harness_data` volume name is intentionally retained to avoid app data migration churn.

## Architecture principles

- ShipFree owns the creator experience.
- Story manifests are canonical objects.
- Archon orchestrates workflows.
- Composer develops ideas.
- Curator refines narratives.
- OpenMontage provides production capabilities.
- Producer optimizes execution.
- Third-party systems stay loosely coupled and upgradeable.
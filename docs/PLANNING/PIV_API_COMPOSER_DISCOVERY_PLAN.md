# PIV Discovery Plan: api-composer Migration and Refactor

## Objective
Migrate and modernize legacy api-composer into the current monorepo with clear domain boundaries, reduced redundancy, and stronger quality gates.

## Why this matters
api-composer and app-composer are product differentiators for knowledge-backed content generation workflows. They must integrate cleanly with RAGFlow, OpenMontage, and orchestration adapters while preserving unique value.

## Discovery outcomes required
- complete endpoint and workflow inventory
- extracted contract map (request/response/events)
- dependency map and risk profile
- candidate bounded-context split
- migration sequence with regression harness

## Phase 1: System inventory
- locate legacy api-composer services, jobs, scripts, and env dependencies
- enumerate API endpoints and background processes
- identify external integrations and data stores
- output: inventory ledger under `docs/PLANNING/`

## Phase 2: Runtime truth capture
- collect representative request/response payloads
- capture error taxonomies and retry behavior
- identify performance hotspots and unstable paths
- output: observed-behavior contract notes

## Phase 3: Contract extraction
- define first-party contracts for:
  - knowledge ingestion/retrieval operations
  - content generation workflows
  - artifact generation and metadata
- classify each contract as keep, refine, or replace
- output: versioned contract specs

## Phase 4: Domain split design
- propose bounded contexts:
  - composer-core (knowledge and generation logic)
  - pipeline-orchestration adapters
  - production adapters (OpenMontage and future)
- identify seams where app-composer and api-composer remain coupled
- output: target architecture and migration seam map

## Phase 5: Golden baseline harness
- create regression fixtures from legacy outputs:
  - youtube scripts
  - course modules
  - PDF product outlines
  - rewrite/reformat variants
- define quality checks for semantic parity and output structure
- output: baseline test corpus and pass/fail thresholds

## Phase 6: Strangler migration sequence
- move one capability slice at a time behind first-party adapters
- preserve outward contracts while replacing internals incrementally
- deprecate legacy paths only after parity gates pass
- output: phased rollout checklist and cutover criteria

## Mandatory gates each phase
- contract tests updated and passing
- Semgrep scan run and reviewed
- Trivy scan run for relevant image/dependency scope
- evidence posted in issue/milestone notes

## Initial PIV backlog proposal
1. PIV-COMP-001 Legacy inventory and dependency graph
2. PIV-COMP-002 Runtime contract capture and error taxonomy
3. PIV-COMP-003 Composer bounded-context target architecture
4. PIV-COMP-004 Golden output corpus and regression harness
5. PIV-COMP-005 First migration slice behind adapter seam

## Foundation context note
`docs/FOUNDATION.md` should be enriched after discovery with validated system-specific context from migration findings, not assumptions.

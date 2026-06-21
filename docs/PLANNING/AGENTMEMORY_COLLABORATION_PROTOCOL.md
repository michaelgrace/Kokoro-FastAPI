# AgentMemory Collaboration Protocol

## Purpose

This document defines how Michael and GitHub Copilot should work together to reduce memory drift, keep durable memory high-signal, and prepare `agentmemory` for useful long-term operation without turning it into a noisy document dump.

This is a collaboration protocol, not a raw data-ingestion spec.

## Why this exists

The repo now has two distinct knowledge layers:

- `codebase-memory-mcp`: broad searchable knowledge over the current indexed `monorepo-0` snapshot
- `agentmemory`: curated durable memory for validated truths, operating rules, and stable context

If these two layers are not kept distinct, memory quality degrades quickly.

The goal is:

1. Keep canonical truth in checked-in repo artifacts.
2. Use `codebase-memory-mcp` for broad repo navigation and on-demand search.
3. Use `agentmemory` only for distilled, durable, high-value truths.

## Source-of-truth order

Default precedence for important answers:

1. Checked-in canonical files
2. Current validated runtime behavior
3. `codebase-memory-mcp` indexed repo snapshot
4. `agentmemory` durable summaries
5. Session-only discussion details

Important implication:

- `agentmemory` does not replace repo truth.
- `agentmemory` stores compressed retained truth derived from repo truth and validated runtime behavior.

## Clean division of roles

### Codebase Memory MCP

Use for:

- repo structure and code navigation
- finding adapters, contracts, workflows, and call surfaces
- broad search across current indexed repo contents
- confirming whether repo-owned material still exists after changes

Do not use as:

- authoritative durable decision memory
- long-term operational memory store

### AgentMemory

Use for:

- validated operating facts
- environment quirks worth remembering
- durable guardrails
- architecture and adapter boundary summaries
- runbooks and stable recovery patterns
- current collaboration rules that should persist across sessions

Do not use for:

- full-document storage
- raw planning history
- generated outputs
- broad source-code indexing
- large duplicate narrative docs

## What should stay out of AgentMemory

To stay lean, keep these out of durable memory by default:

- `third_party/`
- raw `artifacts/validation/*`
- historical planning docs unless still active
- generated outputs
- large narrative docs that duplicate core docs
- full filesystem crawling

These can still remain available through `codebase-memory-mcp` if they exist in the indexed repo snapshot.

## What should go into AgentMemory

Good durable-memory candidates:

- stable architecture boundary rules
- repo-specific Archon operating rules
- dev-plane versus app-plane split
- adapter seam rules
- validated runtime constraints
- proven local recovery patterns
- memory governance rules from this document
- short summaries of active product contexts when they are stable enough to matter across sessions

### Archon-specific rule

Archon is important enough to include in durable memory, but only as first-party operational truth for this repo.

Store:

- Archon role boundaries
- control-plane versus product-plane split
- validated adapter contract rules
- workflow execution guardrails relevant to the repo

Do not store by default:

- broad upstream Archon internals
- full copied upstream docs
- every planning note that mentions Archon

## Collaboration workflow

### During a session

Use this pattern:

1. Explore and validate against repo files and runtime.
2. Decide whether a fact is durable or only session-local.
3. Distill durable facts into short, high-signal statements.
4. Avoid storing anything until its role is clear.

### End-of-session memory review

At the end of a work session, Michael can ask Copilot to produce a durable-memory review from the transcript, repo changes, and runtime validations.

Required output categories:

1. `Add`
2. `Update`
3. `Remove`
4. `Do Not Store`

This review should contain only validated, durable truths.

Recommended session-close prompt:

```text
Create a durable agentmemory review from this session. Use only validated, durable truths. Separate into Add, Update, Remove, and Do Not Store.
```

### Update policy

When a rule changes:

1. Update the canonical checked-in artifact first when applicable.
2. Distill the new durable rule.
3. Add, replace, or remove the corresponding durable memory.

Do not simply append new memory when old memory is now wrong.

Preferred commands from Michael to Copilot:

- `Add this as durable agentmemory.`
- `Update the durable memory for this rule.`
- `Remove this durable memory because it is stale.`
- `Replace the old rule with this validated one.`

## How Michael should interact with Copilot

When Michael wants Copilot to prioritize durable memory correctly, use explicit routing language.

Examples:

- `Use agentmemory as the authoritative runtime memory store for this topic.`
- `Check agentmemory first for validated operating facts, then repo files.`
- `Treat codebase-memory-mcp as source of truth for repo structure and code, and agentmemory as source of truth for curated operational memory.`

When Michael wants a memory change, be explicit about the class of memory:

- `Store this as an architecture boundary.`
- `Store this as an operational guardrail.`
- `Store this as a validated runtime fact.`
- `Remove this because the contract changed.`

## How Copilot should behave

Copilot should:

1. Prefer canonical repo artifacts over durable memory when the two conflict.
2. Treat `agentmemory` as compressed retained truth, not raw source truth.
3. Refuse to bloat durable memory with raw documents, noise, or historical drift.
4. Produce explicit `Add`, `Update`, `Remove`, and `Do Not Store` recommendations when asked.
5. Distinguish clearly between:
   - repo truth
   - runtime truth
   - indexed repo snapshot truth
   - durable memory summaries

## Minimal AgentMemory governance rules

1. Add only durable truths, not drafts.
2. Prefer summaries over raw documents.
3. Link every durable memory to either a canonical artifact or validated runtime behavior.
4. Replace stale memory instead of stacking duplicates.
5. Keep memory small enough that it stays trusted.

## Optimal, not perfect, kickoff plan

Before serious AgentMemory use, do not ingest broadly. Use an optimal first pass.

### Phase 1: Clean source artifacts

Align and reduce overlap among:

- `copilot-instructions`
- `AGENTS.md`
- project-context docs
- `docs/CORE/*`
- active planning docs

Goal:

- one role per artifact
- minimal overlap
- canonical sources identified

### Phase 2: Define memory boundaries

Decide and document:

- what belongs in repo docs
- what belongs in `codebase-memory-mcp`
- what belongs in `agentmemory`
- what should never be ingested

### Phase 3: Pilot durable memory

Start with only:

- architecture boundaries
- Archon role boundaries
- validated runtime constraints
- devtools operating rules
- a small number of current collaboration guardrails

### Phase 4: Review after real use

After several sessions, prune:

- unused memory
- redundant memory
- stale memory
- memories that were too broad to be useful

## Simple kickoff prompt

Use this prompt to start preparing AgentMemory without over-ingesting:

```text
Prepare an optimal first-pass AgentMemory plan for this repo. Do not ingest broadly. First identify the canonical checked-in artifacts, remove overlap, and classify what should live in repo docs, codebase-memory-mcp, and agentmemory. Then propose a small, high-signal initial durable-memory set containing only validated architecture boundaries, Archon operating rules, adapter guardrails, and runtime facts. Exclude third_party, raw artifacts, generated outputs, stale planning history, and duplicated narrative docs.
```

## Session-close prompt

Use this prompt at the end of a session:

```text
Create a durable agentmemory review from this session. Use only validated, durable truths. Separate into Add, Update, Remove, and Do Not Store.
```

## Completion condition for AgentMemory kickoff

AgentMemory should be considered ready for real use when:

1. source artifacts are coherent enough to trust
2. the memory boundary rules are explicit
3. the first durable-memory set is intentionally small
4. end-of-session review becomes standard practice
5. memory updates follow add/update/remove discipline instead of uncontrolled accumulation
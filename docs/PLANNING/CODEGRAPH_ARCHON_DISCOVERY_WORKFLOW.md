# CodeGraph + Archon Discovery Workflow

## Why this order

1. CodeGraph gives code-reality edges (routes, symbols, callers, callees, impact) with fast local lookup.
2. Archon then uses those grounded paths to run discovery workflows and evaluate capability slices.
3. This reduces architecture drift because discovery starts from verified implementation paths, not assumptions.

## Workflow

### 1. Clean preflight

```powershell
pwsh -File scripts/validation/preflight_submodule_clean.ps1
```

Expected output: `SUBMODULE_PREFLIGHT_OK`

### 2. Build local code graph index

```powershell
codegraph init
codegraph status
```

Expected outcome: local `.codegraph/` index present and active.

### 3. Extract discovery map inputs

```powershell
codegraph explore "How does story intake move from API boundary to orchestration provider and status tracking?"
codegraph callers trigger_archon_run
codegraph callers get_archon_run_status
codegraph affected services/api/adapters/archon_adapter.py --json
```

Store outputs under `artifacts/validation/` for traceability.

### 3.5 Generate first human visual

```powershell
python scripts/validation/generate_intake_archon_mermaid.py
```

Output artifact:

- `artifacts/validation/intake-archon-flow.mmd`

This file is a focused, human-readable flow map for intake to orchestration and run-status tracking.

### 4. Run Archon discovery workflows

Use Archon to execute path and use-case discovery on top of CodeGraph findings:

1. Enumerate capability paths (intake, normalization, compression, orchestration, production).
2. Mark each path with current contract tests and validation evidence.
3. Identify missing tests/coverage per capability path.

### 5. Close the loop with validation

```powershell
python services/api/tests/validate_archon_adapter_contract.py
python services/api/tests/validate_archon_engine_integration.py
```

## Decision rule

- If CodeGraph path evidence and Archon discovery output disagree, prefer code-reality evidence first and open a drift issue.
- If validation fails, discovery findings are informational only and must not be promoted to roadmap status.
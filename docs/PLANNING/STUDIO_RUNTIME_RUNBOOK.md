# Studio Runtime Runbook

This runbook defines safe operating procedures for the studio harness topology.

## Topology

- `shipfree` (`app-web`): creator shell
- `api` (`api-contract`): first-party FastAPI contract boundary and Archon orchestration gateway
- `postgres` (`app-db`): app persistence
- `archon` (`archon-engine`): third-party orchestration engine
- `archon-db` (`archon-db`): Archon durability
- `wkr-openmontage` (`openmontage-worker`): worker runtime
- `kokoro-tts` (`kokoro-tts`, media profile): local TTS inference service
- `headroom-proxy` (`headroom-proxy`, media profile): compression/proxy service used before LLM handoff
- `headroom-qdrant` (`headroom-qdrant`, media profile): Headroom vector store backend
- `headroom-neo4j` (`headroom-neo4j`, media profile): Headroom graph store backend

## Startup modes

Fast shell mode (no Archon engine container):

```powershell
docker compose -f docker-compose.yml up -d --build postgres api shipfree wkr-openmontage
```

Full orchestration mode:

```powershell
docker compose -f docker-compose.yml --profile orchestration up -d --build postgres archon-db archon api shipfree wkr-openmontage
```

## Health checks

```powershell
curl http://127.0.0.1:18011/health
curl http://127.0.0.1:13900/api/health
curl http://127.0.0.1:13000
```

## Validation checks

```powershell
pwsh -File scripts/validation/preflight_submodule_clean.ps1
python services/api/tests/validate_archon_adapter_contract.py
python services/api/tests/validate_archon_engine_integration.py
```

## Archon execution policy

- Runtime default is strict: `ARCHON_EXECUTION_MODE=strict`.
- In strict mode, API intake fails fast when Archon orchestration is unavailable.
- In strict mode, queued workflow acceptance without immediate run ID is valid when Archon returns an accepted conversation; adapter stores a `conversation:<platform_conversation_id>` provider handle and resolves status from Archon conversation/run endpoints.
- Simulated lifecycle (`simulate_elapsed_seconds`) is disabled in strict mode.
- Test-only fallback behavior requires explicit `ARCHON_EXECUTION_MODE=test`.

## Archon auth bootstrap (Codex/OpenAI)

1. Configure Codex credentials on host (either `codex login` subscription flow or API-key-backed Codex auth).
2. Sync host Codex credentials into Archon control env file:

```powershell
pwsh -File scripts/validation/sync_codex_auth_to_env.ps1
```

3. Recreate Archon services with orchestration profile:

```powershell
docker compose -f docker-compose.yml --profile orchestration up -d --build archon-db archon
```

4. Validate auth env presence (safe, no secret output):

```powershell
docker exec archon-engine sh -lc 'for k in CODEX_ID_TOKEN CODEX_ACCESS_TOKEN CODEX_REFRESH_TOKEN CODEX_ACCOUNT_ID; do v="$(printenv "$k")"; if [ -n "$v" ]; then echo "$k=set"; else echo "$k=missing"; fi; done'
```

5. Run strict integration proof:

```powershell
python services/api/tests/validate_archon_engine_integration.py
```

## Update-safe procedure (Archon submodule)

1. Update `third_party/archon` to target commit in a dedicated branch.
2. Rebuild full orchestration mode.
3. Run health checks and both validation checks.
4. Run one end-to-end smoke flow through `api` contract endpoint(s).
5. Record any required compatibility patch in `docs/THIRD_PARTY_REGISTRY.md`.

## Submodule drift and stash policy

- Local edits inside `third_party/*` submodules are treated as drift unless they are part of an intentional upstream/fork workflow.
- Temporary stash usage is allowed only as short-lived local safety during active recovery work.
- No stash entries may remain after validation sign-off (`git -C <submodule> stash list` must be empty).
- Pre-discovery and pre-release gates require clean submodule status (`git submodule status --recursive`) and clean submodule worktrees (`git -C <submodule> status --short`).
- If a third-party change is required long-term, pin a fork or upstream commit and update `.gitmodules`/submodule pointer instead of keeping local uncommitted patches.

## Data safety notes

- Keep `postgres_harness_data` volume name unchanged unless a migration plan is ready.
- `archon_db_data` is isolated from app data by design.
- Never point app shell and Archon engine at the same database.

# Devtools Memory Operations

This repo currently uses two local-first memory services in the `studio-devtools` Docker plane:

- `codebase-memory-mcp` for code graph and indexed repository queries
- `agentmemory` for runtime memory and durable local service state

## Codebase Memory MCP

### Current shape

- Container service: `codebase-memory-mcp`
- Host UI: `http://localhost:9749/`
- Internal repo path: `/workspace/monorepo-0`
- VS Code MCP registration: `.vscode/mcp.json`
- Stdio launcher: `scripts/validation/codebase_memory_mcp_stdio.ps1`
- Operational helper: `scripts/validation/codebase_memory_mcp_in_devtools.ps1`

### Important constraint

This container does not read the live Windows workspace directly. The repo is copied into a named Docker volume because direct host bind mounts were unreliable in this environment.

That means repo updates are a two-step operation:

1. Sync repo contents into the container workspace.
2. Rebuild or refresh the index from that copied snapshot.

### Standard commands

```powershell
pwsh -File scripts/validation/codebase_memory_mcp_in_devtools.ps1 -Action ui
pwsh -File scripts/validation/codebase_memory_mcp_in_devtools.ps1 -Action refresh
pwsh -File scripts/validation/codebase_memory_mcp_in_devtools.ps1 -Action projects
pwsh -File scripts/validation/codebase_memory_mcp_in_devtools.ps1 -Action status
```

### Action meanings

- `ui`: verifies the host-forwarded web UI responds on `localhost:9749`
- `sync`: copies the current archived repo snapshot into `/workspace/monorepo-0`
- `index`: rebuilds the graph index for the copied repo snapshot
- `refresh`: runs `sync` and `index` back to back; this is the normal update command
- `projects`: lists indexed projects
- `status`: returns readiness and graph counts for `workspace-monorepo-0`
- `version`: prints the installed binary version
- `logs`: prints recent container logs

### Current sync behavior

`sync` uses `git archive HEAD`, then copies the extracted archive into the container. This is deliberate because it avoids Windows Docker Desktop bind-mount failures and noisy dependency trees.

Consequence: `codebase-memory-mcp` sees the archived tracked snapshot, not arbitrary uncommitted workspace drift.

If MCP answers look stale:

1. Run `refresh`.
2. Re-run the MCP query.
3. If the files still do not appear, confirm they are part of the archived tracked snapshot being copied.

## AgentMemory

### Current shape

- Container service: `agentmemory`
- Host endpoints: `3911`, `3912`, `3913`
- Public readiness probe: `http://localhost:3911/agentmemory/livez`
- Authenticated health probe: `http://localhost:3911/agentmemory/health`
- Operational helper: `scripts/validation/agentmemory_in_devtools.ps1`

### Important constraint

`agentmemory` is an HTTP service in this repo, not a VS Code MCP server. It persists its secret and runtime data under the `agentmemory_data` volume.

The bearer token is the contents of `/data/.hmac` inside the container. The helper reads that file and sends `Authorization: Bearer <secret>` for authenticated checks.

### Standard commands

```powershell
pwsh -File scripts/validation/agentmemory_in_devtools.ps1 -Action livez
pwsh -File scripts/validation/agentmemory_in_devtools.ps1 -Action health
pwsh -File scripts/validation/agentmemory_in_devtools.ps1 -Action status
pwsh -File scripts/validation/agentmemory_in_devtools.ps1 -Action logs
```

### Action meanings

- `livez`: cheapest readiness probe, no auth required
- `health`: authenticated API health probe
- `status`: runs `agentmemory status` inside the container
- `logs`: prints recent container logs

## Done State

This setup should be treated as operationally complete when all of the following are true:

1. `codebase-memory-mcp` is running, its VS Code MCP server is trusted, and `refresh` plus `status` succeed.
2. `agentmemory` responds on `livez`, `health`, and `status`.
3. Team usage follows the helper scripts instead of ad hoc Docker commands.

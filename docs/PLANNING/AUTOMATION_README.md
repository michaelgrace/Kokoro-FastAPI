# Planning Automation README

## Files

- `docs/PLANNING/github_issues_piv.ndjson` - machine-postable issue payloads
- `docs/PLANNING/ARCHON_KANBAN_QUEUE.yaml` - kanban-ready queue seed
- `docs/PLANNING/AGENT_EXECUTION_NOTES.md` - concise multi-agent handoff notes
- `docs/PLANNING/DEVTOOLS_MEMORY_OPERATIONS.md` - current devtools memory service operations and validation commands
- `scripts/planning/post_piv_issues.ps1` - GitHub issue posting helper

## Post issues to GitHub

1. Authenticate GitHub CLI:
   - `gh auth login`
2. Dry run:
   - `pwsh ./scripts/planning/post_piv_issues.ps1 -Repo <owner/repo> -DryRun`
3. Post:
   - `pwsh ./scripts/planning/post_piv_issues.ps1 -Repo <owner/repo>`

## Archon Kanban bootstrap

1. Keep queue source in `docs/PLANNING/ARCHON_KANBAN_QUEUE.yaml`.
2. Select next `ready` item.
3. Run suggested workflow and branch from queue metadata.
4. On completion, move item to `validated` then `done`, and append validation evidence.

## Second pass note

This pack is pass-1 planning bootstrap. Run a second planning pass after the first two PIVs complete to reduce architecture drift.

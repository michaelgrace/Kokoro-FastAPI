# Instruction Recovery Audit (2026-06-22)

## Summary
The legacy-instruction reorganization work is partially present but not safely persisted.

## Recoverable Artifacts Found (Untracked)
- `.github/copilot-instructions.recovered.md`
- `.github/legacy-copilot-migration-report.md`
- `.github/archive-legacy-copilot-instructions-review.md`
- `.github/legacy-isntructions.md`
- `docs/CORE/15_AGENT_FIRST_OPERATING_MODEL.md`
- `docs/CORE/55_VALIDATION_DOCTRINE.md`

## Tracked But Modified (Not Committed)
- `.github/copilot-instructions.md` (currently contains 29 inserted lines)
- `docs/CORE/20_ARCHITECTURE_BOUNDARIES.md` (includes yt-dlp decoupling additions)

## Key Risk
`docs/CORE/15_AGENT_FIRST_OPERATING_MODEL.md` and `docs/CORE/55_VALIDATION_DOCTRINE.md` are currently untracked in this working tree. They can disappear from Git history unless explicitly committed.

## What Looks Lost vs What Is Recoverable
- The canonical split content for 15_/55_ appears to have been started as local files but not persisted in Git.
- The full legacy source and migration manifest are still recoverable from `.github/*` files above.
- The canonical files currently in Core are much smaller than recovered legacy content, indicating migration incompleteness.

## Diff Size Signals
- recovered -> 15_: 1,564 deleted lines vs 18 inserted (very large gap)
- recovered -> 55_: 1,564 deleted lines vs 18 inserted (very large gap)
- recovered -> 60_: 1,524 deleted lines vs 107 inserted (expected because scoped extraction)

## How To Diff In VS Code (Exact Commands)
Run from repo root:

```powershell
code --diff .github/copilot-instructions.recovered.md docs/CORE/15_AGENT_FIRST_OPERATING_MODEL.md
code --diff .github/copilot-instructions.recovered.md docs/CORE/55_VALIDATION_DOCTRINE.md
code --diff .github/copilot-instructions.recovered.md docs/CORE/60_DOCKER_STACK_SAFETY.md
code --diff .github/legacy-isntructions.md .github/copilot-instructions.recovered.md
```

Terminal-only equivalents:

```powershell
git diff --no-index .github/copilot-instructions.recovered.md docs/CORE/15_AGENT_FIRST_OPERATING_MODEL.md
git diff --no-index .github/copilot-instructions.recovered.md docs/CORE/55_VALIDATION_DOCTRINE.md
git diff --no-index .github/copilot-instructions.recovered.md docs/CORE/60_DOCKER_STACK_SAFETY.md
```

## Immediate Recovery Recommendation
1. Create a safety commit that captures all untracked recovery artifacts.
2. Then reconcile section-by-section from `copilot-instructions.recovered.md` into 15_/55_/60_ and related Core docs.
3. Keep migration report as the source mapping contract during reconciliation.

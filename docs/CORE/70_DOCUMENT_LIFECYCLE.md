# Document Lifecycle (Archive vs Delete)

This file defines how to handle obsolete or superseded documentation.

## Policy

- Default action is archive, not delete.
- Delete only for clear duplicates, accidental files, or sensitive content that must not persist.
- Historical planning and foundation prompts should remain discoverable with a status banner and canonical pointer.

## Decision Rule

Archive when any of the following is true:
1. The file has historical execution context or audit value.
2. The file is referenced by issues, PRs, or milestone evidence.
3. The file was a prior canonical source now superseded.

Delete when all of the following are true:
1. The file is not referenced by active docs, issues, scripts, or tests.
2. The file has no governance or audit value.
3. A replacement exists, and links are already updated.

## Archive Procedure

1. Add a status header to the file:
- `Status: archived (superseded by <canonical file>)`
2. Add a short reason and date.
3. Keep the file in place if external references may still exist.
4. Optionally move to `docs/archive/` only after references are updated.

## Delete Procedure

1. Confirm zero references with repository search.
2. Confirm replacement source exists and is linked from canonical docs.
3. Remove file in a standalone change with explicit rationale in commit or issue notes.

## Canonical Sources for Current Operations

- `docs/CORE/00_PRECEDENCE.md`
- `docs/CORE/10_PRODUCT_CONSTITUTION.md`
- `docs/CORE/30_MVP_TARGET.md`
- `docs/CORE/50_SECURITY_GATES.md`
- `docs/CORE/60_DOCKER_STACK_SAFETY.md`
- `docs/PLANNING/AGENT_EXECUTION_NOTES.md`

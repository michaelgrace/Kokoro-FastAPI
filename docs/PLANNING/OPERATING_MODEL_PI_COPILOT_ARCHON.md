# Operating Model: Pi + Copilot + Archon

## Purpose
Define clear role boundaries so planning, implementation, and orchestration reinforce each other instead of overlapping.

## Role split

### Pi Agent
- Primary role: strategic thinking and option framing.
- Best use:
  - requirements sharpening
  - product tradeoff analysis
  - prompt and strategy drafting
- Output type: decision proposals, option matrices, planning intent.

### GitHub Copilot
- Primary role: in-repo execution and validation.
- Best use:
  - code and docs implementation
  - contract tests and harness updates
  - defect diagnosis and fixes
  - acceptance evidence packaging
- Output type: code deltas, test results, reproducible commands, issue evidence.

### Archon
- Primary role: workflow orchestration and run tracking.
- Best use:
  - task sequencing
  - run lifecycle/state transitions
  - integration workflow invocation
- Output type: orchestrated run states, execution traces, status mappings.

## Hand-off protocol

1. Pi -> Copilot
- Provide objective, constraints, and acceptance criteria.
- Copilot executes and validates against those criteria.

2. Copilot -> Archon
- Expose a stable first-party adapter contract.
- Keep orchestration logic behind adapter boundaries.

3. Archon -> Copilot
- Return run status and execution metadata.
- Copilot maps results to first-party API contracts.

## Anti-overlap rules
- Do not use Pi for source-of-truth implementation.
- Do not use Copilot as primary long-horizon strategy tool.
- Do not let Archon own business-domain contracts.

## Definition of done per PIV item
- Contract defined.
- Adapter boundary enforced.
- Validation automated.
- Evidence posted to issue.
- Security gates completed (Semgrep + Trivy).

## Operator guidance
- Default execution mode: continue through milestones unless blocked by ambiguity or security risk.
- Pause conditions:
  - ambiguous requirements affecting architecture
  - missing credentials/secrets
  - failing mandatory security gate

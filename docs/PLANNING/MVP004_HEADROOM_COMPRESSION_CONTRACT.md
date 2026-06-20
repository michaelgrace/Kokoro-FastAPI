# MVP004 Headroom Compression Contract

## Goal
Introduce an optional compression stage on normalized RAGFlow chunks before LLM handoff.

## Adapter
- Module: `services/api/adapters/headroom_compression.py`
- Function: `compress_chunks(chunks, min_quality_ratio=0.6)`

## Input
- A non-empty list of normalized chunk docs containing `text` and `metadata`.

## Output
- `chunks`: compressed chunk docs preserving IDs and metadata.
- `metrics`:
  - `original_tokens`
  - `compressed_tokens`
  - `reduction_pct`
  - `quality_guard_pass`

## Quality guard
- Per-chunk retention ratio must be >= `0.6`.
- If compression empties text, fallback keeps original text.

## Validation
- `python services/api/tests/validate_headroom_compression_contract.py`

## Scope boundaries
- Compression is optional and controlled by intake payload flag.
- Model-specific prompt optimization remains out of scope.

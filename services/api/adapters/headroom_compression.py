from __future__ import annotations

import re
from typing import Any

FILLER_WORDS = {
    "a",
    "actually",
    "an",
    "basically",
    "for",
    "from",
    "in",
    "just",
    "kind",
    "like",
    "literally",
    "of",
    "our",
    "really",
    "simply",
    "the",
    "to",
    "um",
    "uh",
}


def _tokenize(text: str) -> list[str]:
    return [token for token in re.split(r"\s+", text.strip()) if token]


def _compress_text(text: str) -> str:
    tokens = _tokenize(text)
    cleaned: list[str] = []
    for token in tokens:
        normalized = re.sub(r"[^a-z0-9]", "", token.lower())
        if normalized in FILLER_WORDS:
            continue
        cleaned.append(token)

    compressed = " ".join(cleaned)
    return re.sub(r"\s+", " ", compressed).strip()


def _retention_ratio(original: str, compressed: str) -> float:
    original_tokens = _tokenize(original)
    compressed_tokens = _tokenize(compressed)
    if not original_tokens:
        return 1.0

    original_set = {re.sub(r"[^a-z0-9]", "", token.lower()) for token in original_tokens if token}
    compressed_set = {re.sub(r"[^a-z0-9]", "", token.lower()) for token in compressed_tokens if token}

    if not original_set:
        return 1.0

    kept = len([token for token in original_set if token in compressed_set])
    return kept / len(original_set)


def compress_chunks(chunks: list[dict[str, Any]], min_quality_ratio: float = 0.6) -> dict[str, Any]:
    if not isinstance(chunks, list) or len(chunks) == 0:
        raise ValueError("chunks must be a non-empty list")

    compressed_chunks: list[dict[str, Any]] = []
    original_tokens = 0
    compressed_tokens = 0
    quality_checks: list[bool] = []

    for chunk in chunks:
        if not isinstance(chunk, dict):
            raise ValueError("each chunk must be an object")

        text = str(chunk.get("text", "")).strip()
        if not text:
            raise ValueError("chunk text cannot be empty")

        original_count = len(_tokenize(text))
        compressed_text = _compress_text(text)
        compressed_count = len(_tokenize(compressed_text))

        if compressed_count == 0:
            compressed_text = text
            compressed_count = original_count

        retention = _retention_ratio(text, compressed_text)
        quality_checks.append(retention >= min_quality_ratio)

        metadata = dict(chunk.get("metadata", {}))
        metadata["compression_retention_ratio"] = round(retention, 3)

        compressed_chunks.append(
            {
                **chunk,
                "text": compressed_text,
                "metadata": metadata,
            }
        )

        original_tokens += original_count
        compressed_tokens += compressed_count

    reduction_pct = 0.0
    if original_tokens > 0:
        reduction_pct = round((1 - (compressed_tokens / original_tokens)) * 100, 2)

    return {
        "chunks": compressed_chunks,
        "metrics": {
            "original_tokens": original_tokens,
            "compressed_tokens": compressed_tokens,
            "reduction_pct": reduction_pct,
            "quality_guard_pass": all(quality_checks),
        },
    }

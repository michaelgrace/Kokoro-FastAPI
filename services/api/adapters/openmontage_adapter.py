from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class OpenMontageAdapterError(Exception):
    code: str
    message: str

    def __str__(self) -> str:
        return self.message


def _require(manifest: dict[str, Any], key: str) -> Any:
    value = manifest.get(key)
    if value in (None, "", []):
        raise OpenMontageAdapterError("invalid_manifest", f"missing required field: {key}")
    return value


def _submodule_present() -> bool:
    current = Path(__file__).resolve()
    candidates = [Path("/repo/third_party/openmontage")]

    # Walk up to a reasonable depth to find a workspace-local third_party root.
    for parent in current.parents[:6]:
        candidates.append(parent / "third_party" / "openmontage")

    return any(path.exists() for path in candidates)


def _select_provider() -> str:
    mode = os.getenv("OPENMONTAGE_PROVIDER_MODE", "auto").strip().lower()

    if mode in ("", "auto"):
        return "openmontage_submodule" if _submodule_present() else "mock_openmontage"

    if mode == "mock":
        return "mock_openmontage"

    if mode == "submodule":
        if _submodule_present():
            return "openmontage_submodule"
        raise OpenMontageAdapterError(
            "provider_unavailable",
            "OPENMONTAGE_PROVIDER_MODE=submodule requested but openmontage submodule is unavailable",
        )

    raise OpenMontageAdapterError(
        "invalid_provider_mode",
        "unsupported OPENMONTAGE_PROVIDER_MODE; expected auto, mock, or submodule",
    )


def produce_talking_head_metadata(manifest: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(manifest, dict):
        raise OpenMontageAdapterError("invalid_manifest", "manifest must be an object")

    story_id = str(_require(manifest, "story_id"))
    project_id = str(_require(manifest, "project_id"))
    title = str(_require(manifest, "title"))
    source_media = _require(manifest, "source_media")

    if not isinstance(source_media, list) or len(source_media) == 0:
        raise OpenMontageAdapterError("invalid_manifest", "source_media must be a non-empty array")

    provider = _select_provider()

    canonical_input = {
        "story_id": story_id,
        "project_id": project_id,
        "title": title,
        "source_media": source_media,
    }
    canonical_json = json.dumps(canonical_input, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    artifact_id = f"artifact_{digest[:16]}"
    duration_ms = 12000 + (len(title) * 40)

    return {
        "artifact_id": artifact_id,
        "story_id": story_id,
        "project_id": project_id,
        "provider": provider,
        "status": "ready",
        "format": "mp4",
        "duration_ms": duration_ms,
        "checksum": digest,
    }

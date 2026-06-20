import json
import sys
from pathlib import Path


def _find_repo_root() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[3],
        Path("/repo"),
        Path.cwd(),
    ]

    for candidate in candidates:
        if (candidate / "services" / "api" / "adapters").exists():
            return candidate

    raise RuntimeError("Could not locate repository root containing services/api/adapters")


def main() -> None:
    repo_root = _find_repo_root()
    api_root = repo_root / "services" / "api"
    sys.path.insert(0, str(api_root))

    from adapters.headroom_compression import compress_chunks
    from adapters.ragflow_normalization import normalize_transcript

    fixture = repo_root / "services" / "api" / "tests" / "fixtures" / "transcript_uploaded_media.json"
    raw = json.loads(fixture.read_text(encoding="utf-8"))

    normalized = normalize_transcript(raw)
    result = compress_chunks(normalized["chunks"])

    assert result["metrics"]["original_tokens"] > 0
    assert result["metrics"]["compressed_tokens"] > 0
    assert result["metrics"]["compressed_tokens"] <= result["metrics"]["original_tokens"]
    assert result["metrics"]["reduction_pct"] >= 0.0
    assert result["metrics"]["quality_guard_pass"] is True

    print("HEADROOM_COMPRESSION_CONTRACT_VALID")


if __name__ == "__main__":
    main()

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

    from adapters.ragflow_normalization import normalize_transcript

    uploaded_fixture = repo_root / "services" / "api" / "tests" / "fixtures" / "transcript_uploaded_media.json"
    youtube_fixture = repo_root / "services" / "api" / "tests" / "fixtures" / "transcript_youtube.json"

    uploaded_raw = json.loads(uploaded_fixture.read_text(encoding="utf-8"))
    youtube_raw = json.loads(youtube_fixture.read_text(encoding="utf-8"))

    uploaded_doc = normalize_transcript(uploaded_raw)
    youtube_doc = normalize_transcript(youtube_raw)

    assert uploaded_doc["source"]["type"] == "uploaded_media"
    assert uploaded_doc["source"]["source_id"] == "media_abc123"
    assert uploaded_doc["chunks"][0]["metadata"]["locator"] == "creator-intro.mp4"
    assert len(uploaded_doc["chunks"]) == 2

    assert youtube_doc["source"]["type"] == "youtube"
    assert youtube_doc["source"]["source_id"] == "yt_998877"
    assert youtube_doc["chunks"][0]["metadata"]["locator"].startswith("https://www.youtube.com/")
    assert len(youtube_doc["chunks"]) == 2

    print("TRANSCRIPT_NORMALIZATION_CONTRACT_VALID")


if __name__ == "__main__":
    main()

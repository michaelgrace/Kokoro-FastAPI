import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient


def _find_repo_root() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[3],
        Path("/repo"),
        Path.cwd(),
    ]
    for candidate in candidates:
        if (candidate / "services" / "api" / "main.py").exists():
            return candidate
    raise RuntimeError("Could not locate repository root containing services/api/main.py")


def _load_manifest(repo_root: Path) -> dict:
    manifest_path = repo_root / "packages" / "story-manifest" / "examples" / "talking-head-minimal.json"
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def main() -> None:
    repo_root = _find_repo_root()
    api_root = repo_root / "services" / "api"
    sys.path.insert(0, str(api_root))

    from main import app  # pylint: disable=import-error

    client = TestClient(app)
    manifest = _load_manifest(repo_root)

    previous_mode = os.environ.get("OPENMONTAGE_PROVIDER_MODE")
    try:
        os.environ["OPENMONTAGE_PROVIDER_MODE"] = "invalid"
        invalid_mode_resp = client.post("/v1/production/talking-head", json={"manifest": manifest})
        assert invalid_mode_resp.status_code == 502
        invalid_mode_obj = invalid_mode_resp.json()
        assert invalid_mode_obj["detail"]["code"] == "invalid_provider_mode"

        os.environ["OPENMONTAGE_PROVIDER_MODE"] = "submodule"
        unavailable_resp = client.post("/v1/production/talking-head", json={"manifest": manifest})
        if unavailable_resp.status_code == 200:
            # Submodule present in this environment; error path cannot be asserted.
            obj = unavailable_resp.json()
            assert obj["provider"] == "openmontage_submodule"
        else:
            assert unavailable_resp.status_code == 502
            unavailable_obj = unavailable_resp.json()
            assert unavailable_obj["detail"]["code"] == "provider_unavailable"
    finally:
        if previous_mode is None:
            os.environ.pop("OPENMONTAGE_PROVIDER_MODE", None)
        else:
            os.environ["OPENMONTAGE_PROVIDER_MODE"] = previous_mode

    print("OPENMONTAGE_API_ERROR_MAPPING_VALID")


if __name__ == "__main__":
    main()

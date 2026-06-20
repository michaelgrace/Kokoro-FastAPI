import json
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


def main() -> None:
    repo_root = _find_repo_root()
    api_root = repo_root / "services" / "api"
    sys.path.insert(0, str(api_root))

    from main import app  # pylint: disable=import-error

    fixture_success_path = repo_root / "docs" / "PLANNING" / "fixtures" / "piv-comp-002" / "job_status_success.json"
    fixture_error_path = repo_root / "docs" / "PLANNING" / "fixtures" / "piv-comp-002" / "job_status_error.json"

    fixture_success = json.loads(fixture_success_path.read_text(encoding="utf-8"))
    fixture_error = json.loads(fixture_error_path.read_text(encoding="utf-8"))

    client = TestClient(app)

    create_payload = {
        "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "job_type": "video",
    }
    create_resp = client.post("/jobs/", json=create_payload)
    assert create_resp.status_code == 200
    create_obj = create_resp.json()
    assert create_obj["status"] == "queued"

    job_id = create_obj["id"]
    status_resp = client.get(f"/jobs/{job_id}")
    assert status_resp.status_code == fixture_success["status_code"]
    status_obj = status_resp.json()

    # Parity check against runtime fixture shape (required keys).
    expected_fields = set(fixture_success["response"].keys())
    assert expected_fields.issubset(set(status_obj.keys()))
    assert status_obj["status"] == fixture_success["response"]["status"]

    missing_resp = client.get("/jobs/job_missing")
    assert missing_resp.status_code == fixture_error["status_code"]
    assert missing_resp.json() == fixture_error["error"]

    print("COMPOSER_JOBS_CONTRACT_VALID")


if __name__ == "__main__":
    main()

import sys
from pathlib import Path

from fastapi.testclient import TestClient


def _find_repo_root() -> Path:
    here = Path(__file__).resolve()
    candidates = [here.parents[3], Path("/repo"), Path.cwd()]
    for candidate in candidates:
        if (candidate / "services" / "api" / "main.py").exists():
            return candidate
    raise RuntimeError("Could not locate repository root containing services/api/main.py")


def main() -> None:
    repo_root = _find_repo_root()
    api_root = repo_root / "services" / "api"
    sys.path.insert(0, str(api_root))

    import main as api_main

    fixed_provider_run_id = "archon_e2e_provider_001"

    def _mock_trigger_archon_run(story_id: str, project_id: str) -> dict[str, str]:
        return {
            "run_id": "run_e2e_001",
            "provider": "mock_archon",
            "provider_run_id": fixed_provider_run_id,
        }

    api_main.trigger_archon_run = _mock_trigger_archon_run
    api_main.RUN_STORE.clear()

    client = TestClient(api_main.app)

    transcript = {
        "story_id": "story_e2e_001",
        "project_id": "project_shipfree_demo",
        "language": "en",
        "source": {
            "type": "uploaded_media",
            "media_id": "media_e2e_001",
            "filename": "story-e2e.mp4",
        },
        "segments": [
            {
                "start_ms": 0,
                "end_ms": 1200,
                "text": "First deterministic segment.",
            },
            {
                "start_ms": 1200,
                "end_ms": 2600,
                "text": "Second deterministic segment.",
            },
        ],
    }

    intake_payload = {
        "story_id": "story_e2e_001",
        "project_id": "project_shipfree_demo",
        "manifest_version": "0.1.0",
        "compression_enabled": True,
        "transcript": transcript,
    }

    intake_response = client.post("/v1/intake/story", json=intake_payload)
    assert intake_response.status_code == 200
    intake_body = intake_response.json()

    assert intake_body["run_id"] == "run_e2e_001"
    assert intake_body["status"] == "queued"
    assert intake_body["status_url"] == "/v1/runs/run_e2e_001"

    status_queued = client.get("/v1/runs/run_e2e_001", params={"simulate_elapsed_seconds": 0})
    assert status_queued.status_code == 200
    status_queued_body = status_queued.json()
    assert status_queued_body["status"] == "queued"

    status_running = client.get("/v1/runs/run_e2e_001", params={"simulate_elapsed_seconds": 2})
    assert status_running.status_code == 200
    status_running_body = status_running.json()
    assert status_running_body["status"] == "running"

    status_completed = client.get("/v1/runs/run_e2e_001", params={"simulate_elapsed_seconds": 5})
    assert status_completed.status_code == 200
    status_completed_body = status_completed.json()

    assert status_completed_body["status"] == "completed"
    assert status_completed_body["run_id"] == "run_e2e_001"
    assert status_completed_body["story_id"] == "story_e2e_001"
    assert status_completed_body["project_id"] == "project_shipfree_demo"
    assert status_completed_body["normalized_chunks"] == 2
    assert status_completed_body["normalized_source_type"] == "uploaded_media"
    assert status_completed_body["compression_enabled"] is True
    assert status_completed_body["compression_original_tokens"] is not None
    assert status_completed_body["compression_compressed_tokens"] is not None
    assert status_completed_body["compression_reduction_pct"] is not None
    assert status_completed_body["compression_quality_guard_pass"] is True
    assert status_completed_body["orchestration_provider"] == "mock_archon"
    assert status_completed_body["orchestration_run_id"] == fixed_provider_run_id

    print("STORY_INTAKE_RUN_E2E_VALID")


if __name__ == "__main__":
    main()
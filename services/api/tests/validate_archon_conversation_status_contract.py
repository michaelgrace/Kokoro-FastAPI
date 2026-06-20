import sys
from pathlib import Path
from urllib.error import HTTPError


def _find_repo_root() -> Path:
    here = Path(__file__).resolve()
    candidates = [here.parents[3], Path("/repo"), Path.cwd()]
    for candidate in candidates:
        if (candidate / "services" / "api" / "adapters").exists():
            return candidate
    raise RuntimeError("Could not locate repository root containing services/api/adapters")


def main() -> None:
    repo_root = _find_repo_root()
    api_root = repo_root / "services" / "api"
    sys.path.insert(0, str(api_root))

    import adapters.archon_adapter as adapter

    original_archon_base_url = adapter._archon_base_url
    original_archon_health_ok = adapter._archon_health_ok
    original_request_json_with_retry = adapter._request_json_with_retry

    try:
        adapter._archon_base_url = lambda: "http://archon.test"
        adapter._archon_health_ok = lambda _base_url: True

        def run_present(method: str, url: str, payload: dict | None = None, attempts: int = 4, initial_backoff_seconds: float = 0.2, timeout_seconds: float = 3.0) -> dict:
            if "/api/workflows/runs/by-worker/" in url:
                return {"run": {"id": "run_123", "status": "running"}}
            raise AssertionError(f"Unexpected URL for run-present scenario: {url}")

        adapter._request_json_with_retry = run_present
        status_running = adapter.get_archon_run_status("conversation:web-abc123")
        assert status_running == "running"

        def conversation_queued(method: str, url: str, payload: dict | None = None, attempts: int = 4, initial_backoff_seconds: float = 0.2, timeout_seconds: float = 3.0) -> dict:
            if "/api/workflows/runs/by-worker/" in url:
                raise HTTPError(url=url, code=404, msg="not found", hdrs=None, fp=None)
            if "/api/conversations/web-abc123" in url:
                return {"id": "conv_123", "deleted_at": None}
            raise AssertionError(f"Unexpected URL for queued scenario: {url}")

        adapter._request_json_with_retry = conversation_queued
        status_queued = adapter.get_archon_run_status("conversation:web-abc123")
        assert status_queued == "queued"

        def conversation_failed(method: str, url: str, payload: dict | None = None, attempts: int = 4, initial_backoff_seconds: float = 0.2, timeout_seconds: float = 3.0) -> dict:
            if "/api/workflows/runs/by-worker/" in url:
                raise HTTPError(url=url, code=404, msg="not found", hdrs=None, fp=None)
            if "/api/conversations/web-abc123" in url:
                return {"id": "conv_123", "deleted_at": "2026-06-20T00:00:00Z"}
            raise AssertionError(f"Unexpected URL for failed scenario: {url}")

        adapter._request_json_with_retry = conversation_failed
        status_failed = adapter.get_archon_run_status("conversation:web-abc123")
        assert status_failed == "failed"

    finally:
        adapter._archon_base_url = original_archon_base_url
        adapter._archon_health_ok = original_archon_health_ok
        adapter._request_json_with_retry = original_request_json_with_retry

    print("ARCHON_CONVERSATION_STATUS_CONTRACT_VALID")


if __name__ == "__main__":
    main()
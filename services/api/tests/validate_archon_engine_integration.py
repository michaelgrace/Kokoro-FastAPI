import os
import sys
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.error import URLError
from urllib.request import urlopen


def _find_repo_root() -> Path:
    here = Path(__file__).resolve()
    candidates = [here.parents[3], Path("/repo"), Path.cwd()]
    for candidate in candidates:
        if (candidate / "services" / "api" / "adapters").exists():
            return candidate
    raise RuntimeError("Could not locate repository root containing services/api/adapters")


def _health_ok(url: str) -> bool:
    try:
        with urlopen(url, timeout=2.0) as response:
            return response.status == 200
    except (URLError, TimeoutError):
        return False


def _json_ok(url: str) -> bool:
    try:
        with urlopen(url, timeout=3.0) as response:
            return response.status == 200
    except (URLError, TimeoutError):
        return False


def main() -> None:
    repo_root = _find_repo_root()
    api_root = repo_root / "services" / "api"
    sys.path.insert(0, str(api_root))
    os.environ["ARCHON_EXECUTION_MODE"] = "strict"

    archon_base_url = os.getenv("ARCHON_BASE_URL", "http://localhost:13900").rstrip("/")
    os.environ["ARCHON_BASE_URL"] = archon_base_url
    if not _health_ok(f"{archon_base_url}/api/health"):
        print("ARCHON_ENGINE_INTEGRATION_SKIPPED")
        return

    assert _json_ok(urljoin(f"{archon_base_url}/", "api/providers"))
    assert _json_ok(urljoin(f"{archon_base_url}/", "api/workflows"))

    from adapters.archon_adapter import get_archon_run_status, trigger_archon_run

    run = trigger_archon_run("story_integration", "project_integration")
    assert run["provider"] == "archon_engine"

    provider_run_id = run["provider_run_id"]
    assert isinstance(provider_run_id, str)
    assert len(provider_run_id) > 0

    observed_status = None
    for _ in range(10):
        observed_status = get_archon_run_status(provider_run_id)
        if observed_status is not None:
            break
        time.sleep(0.25)

    assert observed_status in {"queued", "running", "completed", "failed"}
    print("ARCHON_ENGINE_INTEGRATION_VALID")


if __name__ == "__main__":
    main()

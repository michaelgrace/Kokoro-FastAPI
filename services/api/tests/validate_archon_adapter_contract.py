import os
import sys
from datetime import datetime, timezone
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
    os.environ["ARCHON_EXECUTION_MODE"] = "test"

    from adapters.archon_adapter import advance_lifecycle_status, trigger_archon_run

    created_at = datetime.now(timezone.utc).isoformat()
    run = trigger_archon_run("story_0005", "project_shipfree_demo")

    assert run["run_id"].startswith("run_")
    assert isinstance(run["provider_run_id"], str)
    assert len(run["provider_run_id"]) > 0
    assert run["provider"] in {"mock_archon", "archon_cli", "archon_engine"}

    s0 = advance_lifecycle_status("queued", created_at, simulate_elapsed_seconds=0)
    s2 = advance_lifecycle_status("queued", created_at, simulate_elapsed_seconds=2)
    s5 = advance_lifecycle_status("running", created_at, simulate_elapsed_seconds=5)

    assert s0 == "queued"
    assert s2 == "running"
    assert s5 == "completed"

    print("ARCHON_ADAPTER_CONTRACT_VALID")


if __name__ == "__main__":
    main()

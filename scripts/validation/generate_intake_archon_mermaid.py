from __future__ import annotations

from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main() -> None:
    repo = _repo_root()
    output = repo / "artifacts" / "validation" / "intake-archon-flow.mmd"
    output.parent.mkdir(parents=True, exist_ok=True)

    mermaid = """flowchart LR
    client[Client / UI] --> routeIntake[/POST /v1/intake/story\\nservices/api/main.py:73/]
    routeIntake --> intake[intake_story()\\nservices/api/main.py:74]
    intake --> trigger[trigger_archon_run()\\nservices/api/adapters/archon_adapter.py:243]

    trigger --> wf[/GET /api/workflows\\narchon_adapter.py:258/]
    trigger --> conv[/POST /api/conversations\\narchon_adapter.py:269/]
    trigger --> run[/POST /api/workflows/{name}/run\\narchon_adapter.py:285/]

    run --> lookup[/runs/by-worker + runs?conversationId\\narchon_adapter.py:122,127/]
    lookup --> providerId[(provider_run_id\\nrun-id or conversation:platform_id\\narchon_adapter.py:306)]

    providerId --> store[(RUN_STORE.orchestration_run_id\\nservices/api/main.py:117)]

    client --> routeStatus[/GET /v1/runs/{run_id}\\nservices/api/main.py:123/]
    routeStatus --> status[get_run_status()\\nservices/api/main.py:123]
    status --> providerStatus[get_archon_run_status()\\narchon_adapter.py:179]

    providerStatus --> byWorker[/GET /api/workflows/runs/by-worker/{id}\\narchon_adapter.py:190/]
    providerStatus --> convStatus[/GET /api/conversations/{platform_id}\\narchon_adapter.py:163/]
    providerStatus --> runDetail[/GET /api/workflows/runs/{run_id}\\narchon_adapter.py:217/]

    byWorker --> state[(queued/running/completed/failed)]
    convStatus --> state
    runDetail --> state
    state --> routeStatus
"""

    output.write_text(mermaid, encoding="utf-8")
    print(f"INTAKE_ARCHON_FLOW_MERMAID_WRITTEN {output}")


if __name__ == "__main__":
    main()

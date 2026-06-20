from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from time import sleep
from shutil import which
from subprocess import run
from subprocess import TimeoutExpired
from urllib.error import HTTPError
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request
from urllib.request import urlopen
from uuid import uuid4


class ArchonPolicyError(RuntimeError):
    pass


def _archon_base_url() -> str:
    return os.getenv("ARCHON_BASE_URL", "http://archon:3000").rstrip("/")


def _execution_mode() -> str:
    return os.getenv("ARCHON_EXECUTION_MODE", "strict").strip().lower()


def _strict_mode_enabled() -> bool:
    return _execution_mode() == "strict"


def _request_json(
    method: str,
    url: str,
    payload: dict | None = None,
    timeout_seconds: float = 3.0,
) -> dict:
    data: bytes | None = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    request = Request(url=url, method=method.upper(), data=data, headers=headers)
    with urlopen(request, timeout=timeout_seconds) as response:
        body = response.read().decode("utf-8")
        if not body:
            return {}
        parsed = json.loads(body)
        if isinstance(parsed, dict):
            return parsed
        return {}


def _request_json_with_retry(
    method: str,
    url: str,
    payload: dict | None = None,
    attempts: int = 4,
    initial_backoff_seconds: float = 0.2,
    timeout_seconds: float = 3.0,
) -> dict:
    backoff = initial_backoff_seconds
    last_error: Exception | None = None

    for attempt in range(attempts):
        try:
            return _request_json(method=method, url=url, payload=payload, timeout_seconds=timeout_seconds)
        except (URLError, HTTPError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt == attempts - 1:
                break
            sleep(backoff)
            backoff = min(backoff * 2, 1.0)

    if last_error:
        raise last_error
    return {}


def _archon_health_ok(base_url: str) -> bool:
    health_url = f"{base_url}/api/health"
    try:
        with urlopen(health_url, timeout=2.0) as response:
            return response.status == 200
    except (URLError, TimeoutError):
        return False


def _select_workflow_name(workflows_payload: dict) -> str | None:
    recommended = workflows_payload.get("recommended")
    if isinstance(recommended, list) and recommended:
        first = recommended[0]
        if isinstance(first, str) and first:
            return first

    workflows = workflows_payload.get("workflows")
    if not isinstance(workflows, list):
        return None

    for item in workflows:
        if not isinstance(item, dict):
            continue
        workflow = item.get("workflow")
        if not isinstance(workflow, dict):
            continue
        name = workflow.get("name")
        if isinstance(name, str) and name:
            return name

    return None


def _wait_for_archon_run_id(
    base_url: str,
    platform_conversation_id: str,
    conversation_db_id: str | None = None,
) -> str | None:
    encoded_platform_id = quote(platform_conversation_id, safe="")
    by_worker_url = f"{base_url}/api/workflows/runs/by-worker/{encoded_platform_id}"

    runs_url: str | None = None
    if conversation_db_id:
        encoded_conversation_id = quote(conversation_db_id, safe="")
        runs_url = f"{base_url}/api/workflows/runs?conversationId={encoded_conversation_id}&limit=1"

    for _ in range(20):
        try:
            by_worker_payload = _request_json_with_retry(
                method="GET",
                url=by_worker_url,
                attempts=2,
                timeout_seconds=2.5,
            )
            run = by_worker_payload.get("run")
            if isinstance(run, dict):
                run_id = run.get("id")
                if isinstance(run_id, str) and run_id:
                    return run_id
        except HTTPError as exc:
            if exc.code != 404:
                raise

        if runs_url:
            runs_payload = _request_json_with_retry(method="GET", url=runs_url, attempts=2, timeout_seconds=2.5)
            runs = runs_payload.get("runs")
            if isinstance(runs, list) and runs:
                first = runs[0]
                if isinstance(first, dict):
                    run_id = first.get("id")
                    if isinstance(run_id, str) and run_id:
                        return run_id

        sleep(0.5)

    return None


def _conversation_status(base_url: str, platform_conversation_id: str) -> str | None:
    encoded_platform_id = quote(platform_conversation_id, safe="")
    conversation_url = f"{base_url}/api/conversations/{encoded_platform_id}"

    try:
        conversation = _request_json_with_retry(method="GET", url=conversation_url, attempts=2, timeout_seconds=2.5)
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return None

    if not isinstance(conversation, dict):
        return None

    if conversation.get("deleted_at"):
        return "failed"

    return "queued"


def get_archon_run_status(provider_run_id: str) -> str | None:
    base_url = _archon_base_url()
    if not _archon_health_ok(base_url):
        return None

    if provider_run_id.startswith("conversation:"):
        platform_conversation_id = provider_run_id.split(":", 1)[1]
        if not platform_conversation_id:
            return None

        encoded_platform_id = quote(platform_conversation_id, safe="")
        by_worker_url = f"{base_url}/api/workflows/runs/by-worker/{encoded_platform_id}"
        try:
            by_worker_payload = _request_json_with_retry(method="GET", url=by_worker_url, attempts=2, timeout_seconds=2.5)
            run = by_worker_payload.get("run")
            if isinstance(run, dict):
                status = run.get("status")
                if isinstance(status, str):
                    status_map = {
                        "pending": "queued",
                        "running": "running",
                        "paused": "running",
                        "completed": "completed",
                        "failed": "failed",
                        "cancelled": "failed",
                    }
                    mapped = status_map.get(status)
                    if mapped:
                        return mapped
        except HTTPError as exc:
            if exc.code != 404:
                return None
        except (URLError, TimeoutError, json.JSONDecodeError):
            return None

        return _conversation_status(base_url, platform_conversation_id)

    encoded_run_id = quote(provider_run_id, safe="")
    detail_url = f"{base_url}/api/workflows/runs/{encoded_run_id}"

    try:
        detail_payload = _request_json_with_retry(method="GET", url=detail_url, attempts=3, timeout_seconds=2.5)
    except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
        return None

    run = detail_payload.get("run")
    if not isinstance(run, dict):
        return None

    status = run.get("status")
    if not isinstance(status, str):
        return None

    status_map = {
        "pending": "queued",
        "running": "running",
        "paused": "running",
        "completed": "completed",
        "failed": "failed",
        "cancelled": "failed",
    }
    return status_map.get(status)


def trigger_archon_run(story_id: str, project_id: str) -> dict[str, str]:
    run_id = f"run_{uuid4().hex[:12]}"
    archon_base_url = _archon_base_url()
    strict_mode = _strict_mode_enabled()

    provider = "mock_archon"
    provider_run_id = f"archon_{uuid4().hex[:12]}"

    if strict_mode and not _archon_health_ok(archon_base_url):
        raise ArchonPolicyError("archon_unavailable_in_strict_mode")

    if _archon_health_ok(archon_base_url):
        try:
            workflows_payload = _request_json_with_retry(
                method="GET",
                url=f"{archon_base_url}/api/workflows",
                attempts=3,
                timeout_seconds=2.5,
            )
            workflow_name = _select_workflow_name(workflows_payload)
            if strict_mode and not workflow_name:
                raise ArchonPolicyError("archon_workflow_unavailable_in_strict_mode")

            if workflow_name:
                conversation_payload = _request_json_with_retry(
                    method="POST",
                    url=f"{archon_base_url}/api/conversations",
                    payload={"message": f"story:{story_id} project:{project_id}"},
                    attempts=3,
                    timeout_seconds=2.5,
                )
                platform_conversation_id = conversation_payload.get("conversationId")
                conversation_db_id = conversation_payload.get("id")

                if strict_mode and not isinstance(platform_conversation_id, str):
                    raise ArchonPolicyError("archon_conversation_unavailable_in_strict_mode")
                if strict_mode and not isinstance(conversation_db_id, str):
                    raise ArchonPolicyError("archon_conversation_db_id_unavailable_in_strict_mode")

                if isinstance(platform_conversation_id, str) and platform_conversation_id:
                    run_trigger_payload = _request_json_with_retry(
                        method="POST",
                        url=f"{archon_base_url}/api/workflows/{quote(workflow_name, safe='')}/run",
                        payload={
                            "conversationId": platform_conversation_id,
                            "message": f"Execute for story {story_id} project {project_id}",
                        },
                        attempts=3,
                        timeout_seconds=4.0,
                    )
                    lookup_conversation_db_id = (
                        conversation_db_id if isinstance(conversation_db_id, str) and conversation_db_id else None
                    )
                    resolved_run_id = _wait_for_archon_run_id(
                        archon_base_url,
                        platform_conversation_id,
                        lookup_conversation_db_id,
                    )
                    if resolved_run_id:
                        provider = "archon_engine"
                        provider_run_id = resolved_run_id
                    elif run_trigger_payload.get("accepted") is True:
                        provider = "archon_engine"
                        provider_run_id = f"conversation:{platform_conversation_id}"
                    elif strict_mode:
                        raise ArchonPolicyError("archon_run_id_unavailable_in_strict_mode")
                    else:
                        provider = "archon_engine"
                elif strict_mode:
                    raise ArchonPolicyError("archon_conversation_unavailable_in_strict_mode")
            elif strict_mode:
                raise ArchonPolicyError("archon_workflow_unavailable_in_strict_mode")
        except ArchonPolicyError:
            raise
        except (URLError, HTTPError, TimeoutError, json.JSONDecodeError):
            if strict_mode:
                raise ArchonPolicyError("archon_trigger_failed_in_strict_mode")
            provider = "mock_archon"
    else:
        if strict_mode:
            raise ArchonPolicyError("archon_unavailable_in_strict_mode")
        archon_cli = which("archon")
        if archon_cli:
            try:
                check = run([archon_cli, "--version"], capture_output=True, text=True, check=False, timeout=1.0)
                if check.returncode == 0:
                    provider = "archon_cli"
            except (FileNotFoundError, TimeoutExpired):
                provider = "mock_archon"

    return {
        "run_id": run_id,
        "provider": provider,
        "provider_run_id": provider_run_id,
    }


def advance_lifecycle_status(current_status: str, created_at_iso: str, simulate_elapsed_seconds: int | None = None) -> str:
    if _strict_mode_enabled() and simulate_elapsed_seconds is not None:
        raise ArchonPolicyError("simulated_lifecycle_disabled_in_strict_mode")

    if current_status in {"completed", "failed"}:
        return current_status

    if simulate_elapsed_seconds is None:
        created_at = datetime.fromisoformat(created_at_iso)
        elapsed_seconds = int((datetime.now(timezone.utc) - created_at).total_seconds())
    else:
        elapsed_seconds = simulate_elapsed_seconds

    if elapsed_seconds >= 5:
        return "completed"
    if elapsed_seconds >= 2:
        return "running"
    return "queued"

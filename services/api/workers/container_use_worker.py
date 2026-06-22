from __future__ import annotations

import json
import os
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ContainerUseWorkerError(Exception):
    pass


@dataclass(frozen=True)
class ContainerUseWorkerConfig:
    base_url: str
    timeout_seconds: float = 6.0


def build_default_configs() -> list[ContainerUseWorkerConfig]:
    base_url_override = os.getenv("CONTAINER_USE_BASE_URL", "").strip().rstrip("/")
    timeout_raw = os.getenv("CONTAINER_USE_TIMEOUT_SECONDS", "6.0").strip()
    try:
        timeout_seconds = float(timeout_raw)
    except ValueError as exc:
        raise ContainerUseWorkerError("CONTAINER_USE_TIMEOUT_SECONDS must be numeric") from exc

    if base_url_override:
        return [ContainerUseWorkerConfig(base_url=base_url_override, timeout_seconds=timeout_seconds)]

    return [
        ContainerUseWorkerConfig(base_url="http://container-use:8000", timeout_seconds=timeout_seconds),
        ContainerUseWorkerConfig(base_url="http://localhost:3810", timeout_seconds=timeout_seconds),
    ]


def resolve_available_config() -> ContainerUseWorkerConfig:
    configs = build_default_configs()
    for config in configs:
        if probe_gateway_health(config):
            return config
    return configs[0]


def probe_gateway_health(config: ContainerUseWorkerConfig) -> bool:
    health_url = f"{config.base_url}/healthz"
    request = Request(url=health_url, method="GET")
    try:
        with urlopen(request, timeout=config.timeout_seconds) as response:
            body = response.read().decode("utf-8").strip()
            return response.status == 200 and body == "ok"
    except (HTTPError, URLError, TimeoutError):
        return False


def list_tools(config: ContainerUseWorkerConfig) -> list[dict]:
    initialize_payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "monorepo-api", "version": "0.1.0"},
        },
    }
    _, session_id = _mcp_call(config=config, payload=initialize_payload, session_id=None)
    if not session_id:
        raise ContainerUseWorkerError("container-use gateway did not return an mcp-session-id")

    tools_payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/list",
        "params": {},
    }
    result, _ = _mcp_call(config=config, payload=tools_payload, session_id=session_id)
    tools = result.get("tools")
    if not isinstance(tools, list):
        raise ContainerUseWorkerError("container-use tools/list returned an invalid payload")
    return [tool for tool in tools if isinstance(tool, dict)]


def _mcp_call(config: ContainerUseWorkerConfig, payload: dict, session_id: str | None) -> tuple[dict, str | None]:
    mcp_url = f"{config.base_url}/mcp"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session_id:
        headers["mcp-session-id"] = session_id

    body = json.dumps(payload).encode("utf-8")
    request = Request(url=mcp_url, method="POST", data=body, headers=headers)

    try:
        with urlopen(request, timeout=config.timeout_seconds) as response:
            raw = response.read().decode("utf-8")
            next_session_id = response.headers.get("mcp-session-id") or session_id
    except HTTPError as exc:
        error_body = _decode_error_body(exc)
        raise ContainerUseWorkerError(f"container-use HTTP error {exc.code}: {error_body}") from exc
    except (URLError, TimeoutError) as exc:
        raise ContainerUseWorkerError(f"container-use request failed: {exc}") from exc

    event_payload = _extract_event_data(raw)
    parsed = json.loads(event_payload)
    if not isinstance(parsed, dict):
        raise ContainerUseWorkerError("container-use response was not a JSON object")
    if "error" in parsed:
        raise ContainerUseWorkerError(f"container-use MCP error: {parsed['error']}")

    result = parsed.get("result")
    if not isinstance(result, dict):
        raise ContainerUseWorkerError("container-use MCP result was missing or invalid")

    return result, next_session_id


def _extract_event_data(raw: str) -> str:
    for line in raw.splitlines():
        if line.startswith("data: "):
            payload = line[len("data: ") :].strip()
            if payload:
                return payload
    raise ContainerUseWorkerError("container-use gateway response did not include event data")


def _decode_error_body(exc: HTTPError) -> str:
    try:
        body = exc.read().decode("utf-8").strip()
        return body or exc.reason
    except Exception:
        return str(exc.reason)

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

from workers.container_use_worker import (
    ContainerUseWorkerError,
    list_tools,
    probe_gateway_health,
    resolve_available_config,
)


@dataclass(frozen=True)
class ContainerUseNetworkPlan:
    execution_plane: Literal["dev_harness"] = "dev_harness"
    runtime_plane: Literal["studio_harness"] = "studio_harness"
    default_network_mode: Literal["isolated_dagger_environment"] = "isolated_dagger_environment"
    compose_network_attachment: Literal["explicit_only"] = "explicit_only"
    service_discovery: str = "Container Use environments are not automatic members of studio-stack_core and do not inherit compose DNS by default."
    recommendation: str = "Reach shared services through explicit host-published endpoints or a deliberate bridge; do not assume direct access to studio-harness or dev-harness containers."


@dataclass(frozen=True)
class ContainerUseEnvironmentRequest:
    title: str
    explanation: str
    source_ref: str = "HEAD"
    execution_plane: Literal["dev_harness"] = "dev_harness"
    boundary: Literal["worker_only"] = "worker_only"


def get_network_plan() -> dict[str, str]:
    return asdict(ContainerUseNetworkPlan())


def build_environment_request(*, title: str, explanation: str, source_ref: str = "HEAD") -> dict[str, str]:
    request = ContainerUseEnvironmentRequest(
        title=title,
        explanation=explanation,
        source_ref=source_ref,
    )
    return asdict(request)


def get_gateway_status() -> dict[str, str | bool]:
    config = resolve_available_config()
    return {
        "base_url": config.base_url,
        "healthy": probe_gateway_health(config),
    }


def list_gateway_tools() -> dict[str, object]:
    config = resolve_available_config()
    healthy = probe_gateway_health(config)
    if not healthy:
        raise ContainerUseWorkerError("container-use gateway is unavailable")

    tools = list_tools(config)
    return {
        "base_url": config.base_url,
        "healthy": healthy,
        "tool_count": len(tools),
        "tools": tools,
    }
from datetime import datetime, timezone
from typing import Literal

from fastapi import Body, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from adapters.container_use_adapter import get_gateway_status, list_gateway_tools
from adapters.archon_adapter import ArchonPolicyError, advance_lifecycle_status, get_archon_run_status, trigger_archon_run
from adapters.headroom_compression import compress_chunks
from adapters.openmontage_adapter import OpenMontageAdapterError, produce_talking_head_metadata
from composer.contracts.jobs import JobCreateRequest, JobCreateResponse, JobStatusResponse
from composer.jobs_service import JobsServiceNotFoundError, build_jobs_service
from adapters.ragflow_normalization import normalize_transcript
from workers.container_use_worker import ContainerUseWorkerError

app = FastAPI(title="Monorepo Backend", version="0.1.0")


class StoryIntakeRequest(BaseModel):
    story_id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    manifest_version: str = Field(min_length=1)
    transcript: dict | None = None
    compression_enabled: bool = False


class StoryIntakeResponse(BaseModel):
    run_id: str
    status: Literal["queued"]
    status_url: str


class RunStatusResponse(BaseModel):
    run_id: str
    story_id: str
    project_id: str
    status: Literal["queued", "running", "completed", "failed"]
    created_at: str
    normalized_chunks: int | None = None
    normalized_source_type: Literal["uploaded_media", "youtube"] | None = None
    compression_enabled: bool = False
    compression_original_tokens: int | None = None
    compression_compressed_tokens: int | None = None
    compression_reduction_pct: float | None = None
    compression_quality_guard_pass: bool | None = None
    orchestration_provider: str = "mock_archon"
    orchestration_run_id: str | None = None


class ProductionRequest(BaseModel):
    manifest: dict


class ProductionResponse(BaseModel):
    artifact_id: str
    story_id: str
    project_id: str
    provider: str
    status: Literal["ready"]
    format: Literal["mp4"]
    duration_ms: int
    checksum: str


RUN_STORE: dict[str, RunStatusResponse] = {}
ARTIFACT_STORE: dict[str, ProductionResponse] = {}
JOBS_SERVICE = build_jobs_service()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/devtools/container-use/health")
def container_use_gateway_health() -> dict[str, str | bool]:
    return get_gateway_status()


@app.get("/v1/devtools/container-use/tools")
def container_use_gateway_tools() -> dict[str, object]:
    try:
        return list_gateway_tools()
    except ContainerUseWorkerError as exc:
        raise HTTPException(
            status_code=502,
            detail={"code": "container_use_gateway_error", "message": str(exc)},
        ) from exc


@app.post("/v1/intake/story", response_model=StoryIntakeResponse)
def intake_story(payload: StoryIntakeRequest) -> StoryIntakeResponse:
    try:
        orchestration = trigger_archon_run(payload.story_id, payload.project_id)
    except ArchonPolicyError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "archon_policy_violation", "message": str(exc)},
        ) from exc

    run_id = orchestration["run_id"]
    now = datetime.now(timezone.utc).isoformat()
    normalized_chunks: int | None = None
    normalized_source_type: Literal["uploaded_media", "youtube"] | None = None
    compression_original_tokens: int | None = None
    compression_compressed_tokens: int | None = None
    compression_reduction_pct: float | None = None
    compression_quality_guard_pass: bool | None = None

    if payload.transcript is not None:
        normalized = normalize_transcript(payload.transcript)
        normalized_chunks = len(normalized["chunks"])
        normalized_source_type = normalized["source"]["type"]
        if payload.compression_enabled:
            compressed = compress_chunks(normalized["chunks"])
            compression_original_tokens = compressed["metrics"]["original_tokens"]
            compression_compressed_tokens = compressed["metrics"]["compressed_tokens"]
            compression_reduction_pct = compressed["metrics"]["reduction_pct"]
            compression_quality_guard_pass = compressed["metrics"]["quality_guard_pass"]

    RUN_STORE[run_id] = RunStatusResponse(
        run_id=run_id,
        story_id=payload.story_id,
        project_id=payload.project_id,
        status="queued",
        created_at=now,
        normalized_chunks=normalized_chunks,
        normalized_source_type=normalized_source_type,
        compression_enabled=payload.compression_enabled,
        compression_original_tokens=compression_original_tokens,
        compression_compressed_tokens=compression_compressed_tokens,
        compression_reduction_pct=compression_reduction_pct,
        compression_quality_guard_pass=compression_quality_guard_pass,
        orchestration_provider=orchestration["provider"],
        orchestration_run_id=orchestration["provider_run_id"],
    )
    return StoryIntakeResponse(run_id=run_id, status="queued", status_url=f"/v1/runs/{run_id}")


@app.get("/v1/runs/{run_id}", response_model=RunStatusResponse)
def get_run_status(run_id: str, simulate_elapsed_seconds: int | None = Query(default=None, ge=0)) -> RunStatusResponse:
    run = RUN_STORE.get(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run_not_found")

    if run.orchestration_provider == "archon_engine" and run.orchestration_run_id:
        provider_status = get_archon_run_status(run.orchestration_run_id)
        if provider_status and provider_status != run.status:
            run = run.model_copy(update={"status": provider_status})
            RUN_STORE[run_id] = run
    else:
        try:
            next_status = advance_lifecycle_status(run.status, run.created_at, simulate_elapsed_seconds)
        except ArchonPolicyError as exc:
            raise HTTPException(
                status_code=400,
                detail={"code": "archon_policy_violation", "message": str(exc)},
            ) from exc
        if next_status != run.status:
            run = run.model_copy(update={"status": next_status})
            RUN_STORE[run_id] = run

    return run


@app.post(
    "/v1/production/talking-head",
    response_model=ProductionResponse,
    responses={
        400: {
            "description": "Invalid manifest payload",
            "content": {
                "application/json": {
                    "example": {
                        "detail": {
                            "code": "invalid_manifest",
                            "message": "missing required field: title",
                        }
                    }
                }
            },
        },
        502: {
            "description": "Upstream or adapter failure",
            "content": {
                "application/json": {
                    "example": {
                        "detail": {
                            "code": "upstream_error",
                            "message": "openmontage unavailable",
                        }
                    }
                }
            },
        },
    },
)
def produce_talking_head(
    payload: ProductionRequest = Body(
        ...,
        examples=[
            {
                "summary": "Talking-head minimal manifest",
                "value": {
                    "manifest": {
                        "manifest_version": "0.1.0",
                        "story_id": "story_0001",
                        "project_id": "project_shipfree_demo",
                        "title": "Talking Head MVP Example",
                        "source_media": [
                            {
                                "media_id": "media_youtube_001",
                                "media_type": "youtube",
                                "uri": "https://youtube.com/watch?v=example",
                            }
                        ],
                        "transcription": {
                            "default_format": "ragflow",
                            "captions_required": True,
                        },
                        "pipeline": {
                            "orchestrator": "archon",
                            "knowledge_backend": "ragflow",
                            "compression_stage": "headroom_optional",
                        },
                    }
                },
            }
        ],
    )
) -> ProductionResponse:
    try:
        metadata = produce_talking_head_metadata(payload.manifest)
    except OpenMontageAdapterError as exc:
        status_code = 400 if exc.code == "invalid_manifest" else 502
        raise HTTPException(status_code=status_code, detail={"code": exc.code, "message": str(exc)}) from exc

    artifact = ProductionResponse(**metadata)
    ARTIFACT_STORE[artifact.artifact_id] = artifact
    return artifact


@app.post("/jobs/", response_model=JobCreateResponse)
def create_job(payload: JobCreateRequest) -> JobCreateResponse:
    record = JOBS_SERVICE.create_job(payload)
    return JobCreateResponse(**record)


@app.get("/jobs/{job_id}", response_model=JobStatusResponse)
def get_job(job_id: str) -> JobStatusResponse:
    try:
        record = JOBS_SERVICE.get_job_status(job_id)
    except JobsServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return JobStatusResponse(**record)

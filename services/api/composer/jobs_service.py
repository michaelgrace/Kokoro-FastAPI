from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from adapters.composer_jobs_adapter import ComposerJobsAdapter, JobNotFoundError
from composer.contracts.jobs import JobCreateRequest


class JobsServiceError(Exception):
    pass


class JobsServiceNotFoundError(JobsServiceError):
    pass


class _LegacyJobsPath:
    """Fallback implementation kept for rollback via feature flag."""

    def __init__(self) -> None:
        self._store: dict[str, dict] = {}

    def create_job(self, payload: JobCreateRequest) -> dict:
        job_id = str(uuid4())
        requested_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record = {
            "id": job_id,
            "job_type": payload.job_type,
            "input_url": payload.url,
            "kb_id": payload.kb_id,
            "status": "queued",
            "items_discovered": 0,
            "items_processed": 0,
            "items_skipped": 0,
            "requested_at": requested_at,
            "started_at": None,
            "finished_at": None,
            "error_message": None,
            "max_items": payload.max_items,
            "enrichment_enabled": payload.enrichment_enabled,
            "requested": payload.max_items,
            "enumerated": 0,
            "new_found": 0,
            "duplicates_skipped": 0,
            "downloaded": 0,
            "remaining_new": 0,
            "message": None,
        }
        self._store[job_id] = record
        return record

    def get_job_status(self, job_id: str) -> dict:
        record = self._store.get(job_id)
        if record is None:
            raise JobsServiceNotFoundError("Job not found")
        return record


class JobsService:
    def __init__(self, adapter: ComposerJobsAdapter) -> None:
        self._adapter = adapter

    def create_job(self, payload: JobCreateRequest) -> dict:
        return self._adapter.create_job(
            url=payload.url,
            job_type=payload.job_type,
            kb_id=payload.kb_id,
            max_items=payload.max_items,
            enrichment_enabled=payload.enrichment_enabled,
        )

    def get_job_status(self, job_id: str) -> dict:
        try:
            return self._adapter.get_job_status(job_id)
        except JobNotFoundError as exc:
            raise JobsServiceNotFoundError(str(exc)) from exc


def build_jobs_service() -> JobsService | _LegacyJobsPath:
    if os.getenv("COMPOSER_JOBS_V2_ENABLED", "true").lower() in {"0", "false", "no", "off"}:
        return _LegacyJobsPath()
    return JobsService(ComposerJobsAdapter())

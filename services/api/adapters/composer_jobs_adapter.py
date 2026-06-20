from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4


class JobNotFoundError(Exception):
    pass


class ComposerJobsAdapter:
    """First-party adapter boundary for composer job lifecycle interactions."""

    def __init__(self) -> None:
        self._store: dict[str, dict] = {}

    def create_job(
        self,
        *,
        url: str,
        job_type: str,
        kb_id: str | None,
        max_items: int,
        enrichment_enabled: bool,
    ) -> dict:
        job_id = str(uuid4())
        requested_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        record = {
            "id": job_id,
            "job_type": job_type,
            "input_url": url,
            "kb_id": kb_id,
            "status": "queued",
            "items_discovered": 0,
            "items_processed": 0,
            "items_skipped": 0,
            "requested_at": requested_at,
            "started_at": None,
            "finished_at": None,
            "error_message": None,
            "max_items": max_items,
            "enrichment_enabled": enrichment_enabled,
            "requested": max_items,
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
            raise JobNotFoundError("Job not found")
        return record

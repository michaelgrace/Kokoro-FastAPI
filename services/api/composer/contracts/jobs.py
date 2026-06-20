from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class JobCreateRequest(BaseModel):
    url: str = Field(min_length=1)
    job_type: Literal["video", "playlist", "channel"]
    kb_id: str | None = None
    max_items: int = 1
    enrichment_enabled: bool = True


class JobCreateResponse(BaseModel):
    id: str
    job_type: Literal["video", "playlist", "channel"]
    input_url: str
    kb_id: str | None = None
    status: Literal["queued", "running", "completed", "failed"]
    items_discovered: int
    items_processed: int
    items_skipped: int
    requested_at: str
    started_at: str | None = None
    finished_at: str | None = None
    error_message: str | None = None
    max_items: int
    enrichment_enabled: bool


class JobStatusResponse(BaseModel):
    id: str
    job_type: Literal["video", "playlist", "channel"]
    input_url: str
    status: Literal["queued", "running", "completed", "failed"]
    kb_id: str | None = None
    requested_at: str
    started_at: str | None = None
    finished_at: str | None = None
    error_message: str | None = None
    requested: int
    enumerated: int
    new_found: int
    duplicates_skipped: int
    downloaded: int
    remaining_new: int
    message: str | None = None

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from yt_dlp import YoutubeDL


class ExtractInfoRequest(BaseModel):
    url: str
    ydl_opts: dict[str, Any] = Field(default_factory=dict)
    download: bool = False


class ExtractInfoResponse(BaseModel):
    info: dict[str, Any] | list[Any] | str | int | float | bool | None


app = FastAPI(title="yt-dlp-wrapper", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/extract-info", response_model=ExtractInfoResponse)
def extract_info(payload: ExtractInfoRequest) -> ExtractInfoResponse:
    try:
        with YoutubeDL(payload.ydl_opts) as ydl:
            info = ydl.extract_info(payload.url, download=payload.download)
        return ExtractInfoResponse(info=info)
    except Exception as exc:  # pragma: no cover - wrapper passthrough
        raise HTTPException(status_code=502, detail=str(exc)) from exc

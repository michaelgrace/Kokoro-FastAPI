from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


def _service_enabled() -> bool:
    return os.getenv("YTDLP_USE_SERVICE", "true").strip().lower() in {"1", "true", "yes", "on"}


def _service_url() -> str:
    return os.getenv("YTDLP_SERVICE_URL", "http://ytdlp-service:8090").rstrip("/")


def _json_serializable(value: Any) -> bool:
    try:
        json.dumps(value)
        return True
    except TypeError:
        return False


class YoutubeDL:
    """Compatibility wrapper that routes yt-dlp extract calls to ytdlp-service."""

    def __init__(self, params: dict[str, Any] | None = None):
        self.params: dict[str, Any] = dict(params or {})

    def __enter__(self) -> "YoutubeDL":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def extract_info(self, url: str, download: bool = False):
        if not _service_enabled():
            raise RuntimeError("YTDLP service mode disabled but local yt-dlp dependency is removed")
        if not _json_serializable(self.params):
            raise RuntimeError("YTDLP options are not JSON-serializable for service transport")

        payload = {
            "url": url,
            "ydl_opts": self.params,
            "download": bool(download),
        }
        req = urllib.request.Request(
            url=f"{_service_url()}/extract-info",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            return body.get("info")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"YTDLP service request failed: {exc}") from exc

    def process_ie_result(self, *args, **kwargs):
        raise RuntimeError("process_ie_result is not supported in service-only YTDLP mode")

    def prepare_filename(self, *args, **kwargs):
        info = args[0] if args else kwargs.get("info")
        if not isinstance(info, dict):
            raise RuntimeError("prepare_filename requires an info dict")

        if "_filename" in info and isinstance(info["_filename"], str):
            return info["_filename"]

        outtmpl = self.params.get("outtmpl", "%(id)s.%(ext)s")
        if isinstance(outtmpl, dict):
            outtmpl = outtmpl.get("default") or outtmpl.get("defaulttmpl") or "%(id)s.%(ext)s"
        if not isinstance(outtmpl, str):
            outtmpl = "%(id)s.%(ext)s"

        filename = outtmpl
        filename = filename.replace("%(id)s", str(info.get("id", "unknown")))
        filename = filename.replace("%(title)s", str(info.get("title", info.get("id", "unknown"))))
        filename = filename.replace("%(ext)s", str(info.get("ext", "webm")))
        return filename

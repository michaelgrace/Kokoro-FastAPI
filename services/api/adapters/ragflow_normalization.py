from __future__ import annotations

from typing import Any


def _normalize_source(source: dict[str, Any]) -> dict[str, str]:
    source_type = source.get("type")

    if source_type == "uploaded_media":
        media_id = str(source.get("media_id", "")).strip()
        filename = str(source.get("filename", "")).strip()
        if not media_id or not filename:
            raise ValueError("uploaded_media source requires media_id and filename")
        return {
            "type": "uploaded_media",
            "source_id": media_id,
            "locator": filename,
        }

    if source_type == "youtube":
        video_id = str(source.get("video_id", "")).strip()
        url = str(source.get("url", "")).strip()
        if not video_id or not url:
            raise ValueError("youtube source requires video_id and url")
        return {
            "type": "youtube",
            "source_id": video_id,
            "locator": url,
        }

    raise ValueError("source.type must be one of: uploaded_media, youtube")


def normalize_transcript(raw: dict[str, Any]) -> dict[str, Any]:
    story_id = str(raw.get("story_id", "")).strip()
    project_id = str(raw.get("project_id", "")).strip()
    language = str(raw.get("language", "")).strip() or "und"
    segments = raw.get("segments")
    source = raw.get("source")

    if not story_id or not project_id:
        raise ValueError("story_id and project_id are required")
    if not isinstance(source, dict):
        raise ValueError("source object is required")
    if not isinstance(segments, list) or len(segments) == 0:
        raise ValueError("segments must be a non-empty list")

    normalized_source = _normalize_source(source)

    chunks: list[dict[str, Any]] = []
    for index, segment in enumerate(segments, start=1):
        if not isinstance(segment, dict):
            raise ValueError("each segment must be an object")

        text = str(segment.get("text", "")).strip()
        start_ms = int(segment.get("start_ms", 0))
        end_ms = int(segment.get("end_ms", 0))

        if not text:
            raise ValueError("segment text cannot be empty")
        if end_ms <= start_ms:
            raise ValueError("segment end_ms must be greater than start_ms")

        chunk_id = f"chunk_{index:04d}"
        chunks.append(
            {
                "chunk_id": chunk_id,
                "text": text,
                "start_ms": start_ms,
                "end_ms": end_ms,
                "metadata": {
                    "story_id": story_id,
                    "project_id": project_id,
                    "source_type": normalized_source["type"],
                    "source_id": normalized_source["source_id"],
                    "locator": normalized_source["locator"],
                    "language": language,
                    "segment_index": index,
                },
            }
        )

    return {
        "schema_version": "ragflow_chunk_doc_v1",
        "story_id": story_id,
        "project_id": project_id,
        "source": normalized_source,
        "chunks": chunks,
    }

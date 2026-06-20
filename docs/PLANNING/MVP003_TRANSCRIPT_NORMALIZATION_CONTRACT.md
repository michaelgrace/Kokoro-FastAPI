# MVP003 Transcript Normalization Contract

## Goal
Normalize transcription outputs into a RAGFlow-ready chunk document shape by default.

## Accepted input shape

```json
{
  "story_id": "story_0001",
  "project_id": "project_shipfree_demo",
  "language": "en",
  "source": {
    "type": "uploaded_media | youtube",
    "media_id": "...",
    "filename": "...",
    "video_id": "...",
    "url": "..."
  },
  "segments": [
    {
      "start_ms": 0,
      "end_ms": 2500,
      "text": "..."
    }
  ]
}
```

## Normalized output shape

```json
{
  "schema_version": "ragflow_chunk_doc_v1",
  "story_id": "story_0001",
  "project_id": "project_shipfree_demo",
  "source": {
    "type": "uploaded_media",
    "source_id": "media_abc123",
    "locator": "creator-intro.mp4"
  },
  "chunks": [
    {
      "chunk_id": "chunk_0001",
      "text": "...",
      "start_ms": 0,
      "end_ms": 2500,
      "metadata": {
        "story_id": "story_0001",
        "project_id": "project_shipfree_demo",
        "source_type": "uploaded_media",
        "source_id": "media_abc123",
        "locator": "creator-intro.mp4",
        "language": "en",
        "segment_index": 1
      }
    }
  ]
}
```

## Validation
- Contract script: `python services/api/tests/validate_transcript_normalization_contract.py`
- Existing manifest script: `python services/api/tests/validate_story_manifest_contract.py`

## Notes
- Advanced retrieval ranking remains out of scope for MVP-003.
- Source mapping currently supports `uploaded_media` and `youtube`.

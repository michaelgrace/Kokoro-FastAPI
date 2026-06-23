# Composer Project Context

## Active Role

`packages/composer` is the Composer backend API and content/knowledge-base service boundary.

Composer is the first release target and first app/shell decoupling target. It should not absorb durable runtime, Director, Producer, or media-repair responsibilities.

## Composer-Owned Responsibilities

- ingestion and source content management
- knowledge base selection, build, upload, and related Composer API behavior
- writing, generation, chat, and rewrite endpoints
- generated script storage and retrieval
- Composer-specific configuration and persistence
- future production brief export for downstream creative runtime services

## Responsibilities Composer Should Not Own

- shared SaaS shell auth, billing, global navigation, or app switching
- durable OpenMontage job hosting
- model-driven Creative Director Agent runtime execution
- Director scene review, approval, repair, or replacement workflows
- Producer media execution, FFmpeg rendering, captions, TTS, or transcription workers

## Current UI Boundary

Composer now has two relevant UI surfaces during Phase 1 stabilization:

- `packages/app-composer` is the standalone Composer frontend validation path on `http://localhost:3600/composer`.
- `packages/interface/src/app/composer` remains the shared SaaS shell/rollback path on `http://localhost:3000/composer` until shell handoff is explicitly approved.

Do not cut `/composer` back over to the shared shell until standalone smoke/manual review is green.

## June 9, 2026 Ingest Restoration Context

The controlled YouTube single-video ingest path is restored and validated.

Validated path:

1. User submits a YouTube watch URL.
2. Watch URLs with `list=` are treated as video jobs, not playlist jobs.
3. Composer first prefers captions/subtitles when available.
4. If no captions are available, Composer downloads temporary audio, transcribes it, stores cleaned transcript text, removes temporary media, and uploads text to the selected RAGFlow KB.
5. Hosted transcription fallback order is local/OpenAI-compatible Whisper endpoint first when configured, then Deepgram, then OpenAI Whisper.
6. Deepgram is the preferred hosted fallback. OpenAI Whisper remains secondary and depends on quota/billing.
7. Local Faster-Whisper is not part of Phase 1 release stabilization. Keep the env-driven option for a later local transcription path, but do not spend release time restoring it unless explicitly reprioritized.

Validation proof:

- Test video: `bjU2oKPfqdU` / `Entanglement: Everything, Everywhere, All at Once`.
- Composer KB: `Of Course`, id `97fe62e7-a866-48f8-b4ef-44ae35b52702`.
- RAGFlow dataset: `895e89f0647811f199ab32db81746bbe`.
- RAGFlow document: `b077554f648911f18a4e32db81746bbe`.
- Composer DB: `processing_status=success`, `whisper_source=deepgram`, `kb_videos.chunks_uploaded=true`.
- RAGFlow: parse `DONE`, `chunk_num=1`, `token_num=517`, retrieval returns the transcript chunk.

Operational note:

- The restored direct RAGFlow upload path creates searchable RAGFlow chunks. `knowledge_bases.total_chunks` is currently a local `transcript_chunks` counter and can remain `0` for this path unless a future sync/display decision changes it.
- The tested RAGFlow KB needed Cohere embeddings and optional parse-time keyword/question/RAPTOR LLM enrichment disabled because the configured Anthropic model `claude-3-7-sonnet-20250219` is no longer available.

## Active Implementation Files

- `packages/composer/api/services/ingest.py` - Composer ingest, transcription fallback, Deepgram provider handling, fallback DB persistence, KB linking, RAGFlow upload-state marking.
- `packages/composer/api/routes/jobs.py` - backend job-type coercion for YouTube video/playlist/channel URLs.
- `packages/app-composer/src/app/composer/components/KBBuildModal.tsx` - standalone Composer URL classification.
- `packages/interface/src/app/composer/components/KBBuildModal.tsx` - shell rollback URL classification.
- `env/api-composer.env.example` - non-secret Deepgram/Whisper fallback env placeholders.

## Future Contract Direction

Composer should export production briefs and source/KB context for downstream services. The durable Creative Director Agent host should consume those contracts as a separate boundary.

## Rollback

This file is documentation only. Rollback is reverting the doc-only local change set.

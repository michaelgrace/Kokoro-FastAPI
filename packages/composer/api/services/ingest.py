from __future__ import annotations
import os
import hashlib
import datetime as dt
import time
from typing import Any, Dict, Iterable, Tuple, Optional

from .ytdlp_service_client import YoutubeDL
from sqlalchemy.orm import Session
from sqlalchemy import select

from ..config import settings
from ..models import Video, SubtitleKind, Job, JobStatus, JobType, KBVideo, KnowledgeBase
from .subtitle_cleaner import SubtitleCleaner
from ..utils.text_analysis import has_good_punctuation, estimate_punctuation_cost
from ..utils.ragflow import upload_to_ragflow, upload_video_to_ragflow
import logging


YDL_BASE_OPTS = {
    'quiet': True,
    'skip_download': True,
    'writesubtitles': True,
    'writeautomaticsub': True,
    'subtitleslangs': [],  # set dynamically
    # Note: We use JSON3 format (YouTube's native API) and extract text directly
    # No format conversion needed - faster and simpler pipeline
    'ignoreerrors': True,
    'extract_flat': True,  # for playlists/channels to list entries first
    'nocheckcertificate': True,
}

# Format priority ranking: (kind, format, priority_score)
# Lower score = higher priority
FORMAT_PRIORITY = {
    ('manual', 'vtt'): 1,
    ('manual', 'json3'): 2,
    ('manual', 'srv1'): 3,
    ('manual', 'srv2'): 4,
    ('manual', 'srv3'): 5,
    ('manual', 'srt'): 6,
    ('auto', 'vtt'): 10,
    ('auto', 'json3'): 11,
    ('auto', 'srv1'): 12,
    ('auto', 'srv2'): 13,
    ('auto', 'srv3'): 14,
    ('auto', 'srt'): 15,
}


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def _get_format_priority(kind: str, format: str) -> int:
    """Get priority score for a subtitle format. Lower is better."""
    return FORMAT_PRIORITY.get((kind, format), 999)


class IngestionService:
    def __init__(self):
        self.cleaner = SubtitleCleaner(noise_tokens=settings.noise_tokens)
        self.logger = logging.getLogger(__name__)

    def _get_whisper_endpoint_candidates(self) -> list[tuple[str, str, dict[str, str]]]:
        """Return Whisper endpoints to try in order.

        Supports two config styles that exist in this repo:
        - Single endpoint: WHISPER_API_URL (OpenAI-compatible)
        - Mode + endpoints: WHISPER_MODE + LOCAL_WHISPER_API + ONLINE_WHISPER_API
        """
        import os
        from urllib.parse import urlparse, urlunparse

        def normalize_local_url(url: str) -> str:
            # Common pitfall: using host-mapped port 8100 from inside Docker.
            # Inside the Docker network, the Faster-Whisper service listens on 8000.
            try:
                parsed = urlparse(url)
                if parsed.hostname == 'api-fasterwhisper' and parsed.port == 8100:
                    netloc = 'api-fasterwhisper:8000'
                    path = parsed.path
                    if path.rstrip('/') == '/api/transcribe':
                        path = '/v1/audio/transcriptions'
                    return urlunparse(parsed._replace(netloc=netloc, path=path))
            except Exception:
                pass
            return url

        whisper_mode = os.getenv('WHISPER_MODE', 'local').lower()

        candidates: list[tuple[str, str, dict[str, str]]] = []

        # 1) Prefer WHISPER_API_URL if present (compose sets this to local Faster-Whisper).
        whisper_api_url = (os.getenv('WHISPER_API_URL') or '').strip()
        if whisper_api_url:
            candidates.append(('whisper_api_url', whisper_api_url, {}))

        local_url = (os.getenv('LOCAL_WHISPER_API') or '').strip()
        if local_url:
            candidates.append(('local', normalize_local_url(local_url), {}))

        deepgram_url = (os.getenv('DEEPGRAM_API_URL') or 'https://api.deepgram.com/v1/listen').strip()
        deepgram_key = (os.getenv('DEEPGRAM_API_KEY') or '').strip()
        if deepgram_key and deepgram_url:
            candidates.append(('deepgram', deepgram_url, {'Authorization': f'Token {deepgram_key}'}))

        online_url = (os.getenv('ONLINE_WHISPER_API') or '').strip()
        online_key = (os.getenv('ONLINE_WHISPER_API_KEY') or os.getenv('OPENAI_API_KEY') or '').strip()
        if online_url:
            headers = {}
            if online_key:
                headers['Authorization'] = f"Bearer {online_key}"
            candidates.append(('online', online_url, headers))

        # De-duplicate by URL (keep first occurrence / highest priority).
        seen_urls: set[str] = set()
        unique_candidates: list[tuple[str, str, dict[str, str]]] = []
        for name, url, headers in candidates:
            if url in seen_urls:
                continue
            seen_urls.add(url)
            unique_candidates.append((name, url, headers))
        candidates = unique_candidates

        # If WHISPER_MODE=online, prefer hosted providers first while keeping Deepgram before OpenAI.
        if whisper_mode == 'online':
            candidates.sort(key=lambda c: {'deepgram': 0, 'online': 1}.get(c[0], 2))

        return candidates

    def _call_whisper(self, *, url: str, headers: dict[str, str], file_path: str) -> dict:
        import os
        import mimetypes
        import requests
        from pathlib import Path

        file_path_obj = Path(file_path)

        if 'api.deepgram.com' in url:
            content_type, _ = mimetypes.guess_type(file_path)
            params = {
                'model': os.getenv('DEEPGRAM_MODEL', 'nova-2'),
                'punctuate': os.getenv('DEEPGRAM_PUNCTUATE', 'true'),
                'paragraphs': os.getenv('DEEPGRAM_PARAGRAPHS', 'false'),
                'diarize': os.getenv('DEEPGRAM_DIARIZE', 'false'),
                'smart_format': 'true',
                'utterances': os.getenv('DEEPGRAM_UTTERANCES', 'false'),
            }
            language = (os.getenv('DEEPGRAM_LANGUAGE') or '').strip()
            if language:
                params['language'] = language

            request_headers = dict(headers or {})
            request_headers['Content-Type'] = content_type or 'application/octet-stream'
            with open(file_path, 'rb') as f:
                r = requests.post(url, params=params, headers=request_headers, data=f.read(), timeout=600)

            if r.status_code != 200:
                raise RuntimeError(f"Deepgram API returned {r.status_code}: {r.text[:200]}")

            response = r.json()
            alternative = (
                response.get('results', {})
                .get('channels', [{}])[0]
                .get('alternatives', [{}])[0]
            )
            transcript = (alternative.get('transcript') or '').strip()
            segments = []
            for index, word in enumerate(alternative.get('words', []) or []):
                token = (word.get('punctuated_word') or word.get('word') or '').strip()
                if not token:
                    continue
                start = float(word.get('start', 0.0) or 0.0)
                end = float(word.get('end', start) or start)
                segments.append({
                    'id': index,
                    'start': start,
                    'end': end,
                    'text': token,
                    'words': [{'word': token, 'start': start, 'end': end}],
                })

            return {'text': transcript, 'segments': segments}

        with open(file_path, 'rb') as f:
            files = {'file': (file_path_obj.name, f)}
            model_name = os.getenv('WHISPER_MODEL', 'base')
            if 'api.openai.com' in url:
                model_name = os.getenv('ONLINE_WHISPER_MODEL', 'whisper-1')
            data = {
                'model': model_name,
                'response_format': 'verbose_json',
            }
            if 'api.openai.com' not in url and os.getenv('WHISPER_WORD_TIMESTAMPS', 'true').lower() in {'1', 'true', 'yes', 'on'}:
                data['timestamp_granularities'] = 'word'
            r = requests.post(url, files=files, data=data, headers=headers or None, timeout=600)

        if r.status_code != 200:
            raise RuntimeError(f"Whisper API returned {r.status_code}: {r.text[:200]}")

        try:
            return r.json()
        except Exception:
            # Keep behavior tolerant; callers can fallback to raw text if needed.
            return {'text': r.text.strip(), 'segments': []}

    async def enhance_punctuation_with_gpt(self, text: str) -> Tuple[str, int]:
        """
        Enhance transcript text with punctuation using GPT.
        
        Args:
            text: Raw transcript text without punctuation
            
        Returns:
            Tuple of (enhanced_text, tokens_used)
        """
        if not settings.openai_api_key:
            self.logger.warning("OpenAI API key not configured, skipping punctuation enhancement")
            return text, 0
        
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=settings.openai_api_key)
            
            prompt = """Add proper punctuation and capitalization to the following transcript. Keep the exact same words and order, only add punctuation marks (periods, commas, question marks, etc.) and fix capitalization. Do not add, remove, or change any words.

Transcript:
{text}

Enhanced version with punctuation:"""
            
            # Calculate max_tokens safely (gpt-4o-mini limit: 16384 output tokens)
            # Estimate: 1 token ≈ 4 characters, output length ≈ input length * 1.1
            estimated_output_tokens = min((len(text) // 4) * 1.1, 15000)  # Leave buffer
            
            response = client.chat.completions.create(
                model=settings.openai_ai_model,  # gpt-4o-mini
                messages=[
                    {"role": "system", "content": "You are a text formatting assistant. Add punctuation and capitalization to transcripts without changing any words."},
                    {"role": "user", "content": prompt.format(text=text)}
                ],
                temperature=0.3,  # Lower temperature for consistent formatting
                max_tokens=int(estimated_output_tokens),
            )
            
            enhanced_text = response.choices[0].message.content.strip()
            tokens_used = response.usage.total_tokens
            
            self.logger.info(f"✅ Enhanced transcript with GPT (tokens used: {tokens_used}, cost: ${tokens_used * 0.00000015:.6f})")
            
            return enhanced_text, tokens_used
            
        except Exception as e:
            self.logger.error(f"Failed to enhance punctuation with GPT: {e}")
            return text, 0

    def run_job(self, db: Session, job_id: str):
        job = db.get(Job, job_id)
        if not job:
            return
        job.status = JobStatus.running
        job.started_at = dt.datetime.utcnow()
        db.commit()
        try:
            # In case job was canceled just before starting
            db.refresh(job)
            if job.status in [JobStatus.canceled, JobStatus.error]:
                return
            # If this is a transcribe subtype job, run transcribe flow
            if getattr(job, 'job_subtype', None) == 'transcribe':
                # job.input_url should be the video URL
                self._transcribe_video(db, job.input_url, job)
                # Only mark success if the transcribe routine did not set error
                if job.status != JobStatus.error:
                    job.status = JobStatus.success
                job.finished_at = dt.datetime.utcnow()
                db.commit()
                return
            
            # If this is a document_upload subtype job, handle document processing
            if getattr(job, 'job_subtype', None) == 'document_upload':
                self._process_document_upload(db, job)
                if job.status != JobStatus.error:
                    job.status = JobStatus.success
                job.finished_at = dt.datetime.utcnow()
                db.commit()
                return
            
            # If this is an audio_upload subtype job, handle audio transcription
            if getattr(job, 'job_subtype', None) == 'audio_upload':
                self._process_audio_upload(db, job)
                if job.status != JobStatus.error:
                    job.status = JobStatus.success
                job.finished_at = dt.datetime.utcnow()
                db.commit()
                return

            if job.job_type == JobType.video:
                entries = [job.input_url]
                job.items_discovered = 1
                db.commit()
            else:
                # Smart enumeration: Get larger pool to find N new videos
                user_id = getattr(job, 'user_id', 'default')  # Future: real user IDs
                requested = job.max_items or settings.default_max_items
                
                # Apply hard limit
                requested = min(requested, settings.max_items_limit)
                
                # Calculate enumeration count (find new videos from larger pool)
                enumerate_count = min(
                    requested * settings.enumeration_multiplier,
                    settings.max_enumeration_absolute
                )
                
                self.logger.info(
                    f"🔍 Smart enumeration: requesting {requested} new videos, "
                    f"will enumerate up to {enumerate_count} to find them"
                )
                
                # Enumerate larger pool
                all_entries = list(self._enumerate(job.input_url))
                job.items_discovered = len(all_entries)
                db.commit()
                
                self.logger.info(f"📋 Enumerated {len(all_entries)} total videos from source")
                
                # Extract video IDs from URLs
                enumerated_ids = [self._extract_video_id(url) for url in all_entries[:enumerate_count]]
                
                # Batch check DB for existing videos (per-user tracking - future feature)
                # For now, check globally, but structure is ready for per-user
                from sqlalchemy import select
                existing_ids_result = db.execute(
                    select(Video.video_id).where(
                        Video.video_id.in_(enumerated_ids)
                    )
                ).scalars().all()
                
                existing_ids = set(existing_ids_result)
                
                self.logger.info(f"💾 Found {len(existing_ids)} videos already in database")
                
                # Filter to new videos only
                new_entries = [
                    url for url in all_entries[:enumerate_count]
                    if self._extract_video_id(url) not in existing_ids
                ]
                
                # Take first N new videos
                entries = new_entries[:requested]
                
                duplicates_skipped = len(existing_ids)
                new_found = len(new_entries)
                downloading = len(entries)
                remaining_new = new_found - downloading
                
                self.logger.info(
                    f"✨ Smart enumeration results: "
                    f"found {new_found} new videos, "
                    f"downloading {downloading}, "
                    f"skipped {duplicates_skipped} duplicates, "
                    f"{remaining_new} new videos remaining"
                )
                
                # Store stats in job for API response
                job.items_discovered = len(all_entries)  # Total enumerated
                job.items_skipped = duplicates_skipped  # Duplicates
                db.commit()
            
            # Process selected videos
            for idx, url in enumerate(entries):
                db.refresh(job)
                if job.status == JobStatus.canceled:
                    job.finished_at = dt.datetime.utcnow()
                    db.commit()
                    return
                try:
                    self._process_video(db, url, job)
                    db.refresh(job)
                    if job.status == JobStatus.error:
                        job.finished_at = job.finished_at or dt.datetime.utcnow()
                        db.commit()
                        return
                except Exception as e:  # noqa
                    self.logger.error(f"Failed to process {url}: {e}")
                    job.items_skipped += 1
                    
                    # Track failure reason in video record
                    try:
                        video_id = self._extract_video_id(url)
                        video = db.get(Video, video_id)
                        if video:
                            video.processing_status = 'failed'
                            error_str = str(e).lower()
                            if 'subtitle' in error_str or 'caption' in error_str:
                                video.failure_reason = 'no_subtitles'
                            elif 'api' in error_str or 'timeout' in error_str:
                                video.failure_reason = 'api_error'
                            elif 'parse' in error_str or 'format' in error_str:
                                video.failure_reason = 'parsing_error'
                            else:
                                video.failure_reason = str(e)[:128]  # Truncate long errors
                    except Exception:
                        pass  # Don't fail on failure tracking
                    
                    db.commit()
            
            job.status = JobStatus.success
            job.finished_at = dt.datetime.utcnow()
            db.commit()
        except Exception as e:  # noqa
            job.status = JobStatus.error
            job.error_message = str(e)
            job.finished_at = dt.datetime.utcnow()
            db.commit()

    def _transcribe_video(self, db: Session, video_url: str, job: Job):
        # Transcribe video using Faster-Whisper (local GPU) or OpenAI Whisper API (online)
        # WHISPER_MODE env var controls: "local" (GPU) or "online" (API)
        import tempfile
        import subprocess
        from ..config import settings

        whisper_source_used = None  # Track which source we actually use
        whisper_candidates = self._get_whisper_endpoint_candidates()

        if not whisper_candidates:
            self.logger.error("No Whisper API configured (check WHISPER_API_URL/LOCAL_WHISPER_API/ONLINE_WHISPER_API)")
            job.error_message = 'No Whisper API configured'
            job.status = JobStatus.error
            job.finished_at = dt.datetime.utcnow()
            db.commit()
            return
        
        # Use ytdlp-service to resolve media and download audio to a temp file
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(tempfile.gettempdir(), '%(id)s.%(ext)s'),
            'quiet': True,
            'nocheckcertificate': True,
            'no_warnings': True,
        }
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=True)
        if not info:
            self.logger.error("ytdlp-service failed to download audio for %s", video_url)
            job.error_message = 'ytdlp-service failed to download audio'
            job.status = JobStatus.error
            job.finished_at = dt.datetime.utcnow()
            db.commit()
            return
        fname = ydl.prepare_filename(info)
        
        transcript_raw = None
        srt_text = None
        
        last_error: str | None = None
        for candidate_name, candidate_url, candidate_headers in whisper_candidates:
            try:
                self.logger.info("Posting audio for video %s to Whisper (%s)", video_url, candidate_name)
                data_response = self._call_whisper(url=candidate_url, headers=candidate_headers, file_path=fname)
                transcript_raw = (data_response.get('text') or '').strip()
                segments = data_response.get('segments', []) or []
                self.logger.info("Got transcript with %d segments for %s", len(segments), video_url)
                if transcript_raw:
                    whisper_source_used = candidate_name
                    self.logger.info("Successfully got transcript via Whisper (%s)", candidate_name)
                    break
                last_error = f"Whisper ({candidate_name}) returned empty transcript"
                self.logger.warning(last_error)
            except Exception as exc:
                last_error = str(exc)
                self.logger.warning("Whisper (%s) attempt failed: %s", candidate_name, exc)

        if not (srt_text or transcript_raw):
            self.logger.error("All transcription methods failed for %s", video_url)
            job.error_message = last_error or 'All transcription methods failed to produce output'
            job.status = JobStatus.error
            job.finished_at = dt.datetime.utcnow()
            db.commit()
            return
            return

        try:
            video_id = info.get('id') or self._extract_video_id(video_url)
            channel_id = info.get('channel_id')
            channel_name = info.get('channel') or info.get('uploader')
            title = info.get('title') or video_id
            now = dt.datetime.utcnow()
            out_dir = os.path.join(settings.raw_subs_root, channel_id or 'unknown')
            os.makedirs(out_dir, exist_ok=True)

            # Decide file extension: prefer .srt if we truly have SRT markers, else .txt
            has_srt_cues = bool(srt_text and ('-->' in srt_text or 'WEBVTT' in srt_text))
            final_text = srt_text if has_srt_cues else (transcript_raw or srt_text)
            ext = 'srt' if has_srt_cues else 'txt'
            out_path = os.path.join(out_dir, f"{video_id}.{ext}")
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(final_text)
            self.logger.info("Wrote generated transcript (%s) to %s for video %s", ext, out_path, video_id)

            # Update DB video row: if plain text, also populate transcript_text_clean/enriched
            v = db.get(Video, video_id) or Video(video_id=video_id)
            v.channel_id = channel_id
            v.channel_name = channel_name
            v.source_url = video_url
            v.playlist_id = None
            v.title = title
            v.duration_seconds = info.get('duration')
            v.manual_sub_available = False
            v.auto_sub_available = False
            v.selected_sub_kind = None
            v.srt_path = out_path
            v.srt_kind = 'generated'
            v.srt_generated = True
            v.source_format = 'whisper'
            v.had_punctuation = True
            v.gpt_enhanced = False
            # Track which Whisper source was used
            v.whisper_source = whisper_source_used
            if not has_srt_cues:
                cleaned = self.cleaner.clean_srt(final_text)
                v.transcript_text_clean = cleaned
                if settings.enrichment_default:
                    v.transcript_text_enriched = self.cleaner.enrich(cleaned)
                transcript_hash = _hash(v.transcript_text_clean) if v.transcript_text_clean else None
                
                # Check for duplicate transcripts across other videos
                if transcript_hash:
                    from sqlalchemy import select
                    existing_duplicates = db.execute(
                        select(Video).where(
                            (Video.transcript_hash == transcript_hash) & 
                            (Video.video_id != video_id)
                        )
                    ).scalars().all()
                    
                    if existing_duplicates:
                        channels = set(d.channel_id for d in existing_duplicates if d.channel_id)
                        self.logger.warning(
                            "Duplicate transcript detected for video %s (hash=%s). Found %d duplicates across %d channels: %s",
                            video_id, transcript_hash[:12], len(existing_duplicates), 
                            len(channels), list(channels)
                        )
                
                v.transcript_hash = transcript_hash
            v.first_ingested_at = v.first_ingested_at or now
            v.updated_at = now
            v.last_checked_at = now
            v.processing_status = 'success'
            db.add(v)
            db.commit()

            if job.kb_id:
                existing_link = db.query(KBVideo).filter(
                    KBVideo.kb_id == job.kb_id,
                    KBVideo.video_id == video_id,
                ).first()

                if not existing_link:
                    db.add(KBVideo(kb_id=job.kb_id, video_id=video_id, added_at=now))
                    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == job.kb_id).first()
                    if kb:
                        kb.total_videos = (kb.total_videos or 0) + 1
                        kb.updated_at = now
                    db.commit()
                    self.logger.info(f"✅ Linked video {video_id} to KB {job.kb_id}")

                kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == job.kb_id).first()
                upload_content = v.transcript_text_enriched or v.transcript_text_clean or final_text
                if settings.ragflow_enabled and kb and kb.ragflow_dataset_id and upload_content:
                    ragflow_success = upload_video_to_ragflow(
                        dataset_id=kb.ragflow_dataset_id,
                        video_id=video_id,
                        title=title,
                        content=upload_content,
                        metadata={
                            "channel_id": channel_id,
                            "channel_name": channel_name,
                            "source_format": "whisper",
                            "had_punctuation": True,
                            "gpt_enhanced": False,
                            "quality_score": 4,
                            "published_at": info.get('upload_date'),
                            "duration_seconds": info.get('duration'),
                            "view_count": info.get('view_count'),
                            "whisper_source": whisper_source_used,
                        },
                    )
                    if ragflow_success:
                        kb_video = db.query(KBVideo).filter(
                            KBVideo.kb_id == job.kb_id,
                            KBVideo.video_id == video_id,
                        ).first()
                        if kb_video:
                            kb_video.chunks_uploaded = True
                            kb.updated_at = now
                        self.logger.info(f"✅ SUCCESS: Uploaded {video_id} to RAGFlow (whisper_source={whisper_source_used})")
                    else:
                        self.logger.warning(f"❌ Failed to upload {video_id} to RAGFlow")

            job.items_processed += 1
            db.commit()
        finally:
            # cleanup downloaded file
            try:
                if os.path.exists(fname):
                    os.remove(fname)
            except Exception:
                pass

    def _extract_video_id(self, url: str) -> str:
        """Extract YouTube video ID from URL"""
        import re
        
        # Handle different URL formats:
        # - https://www.youtube.com/watch?v=VIDEO_ID
        # - https://youtu.be/VIDEO_ID
        # - Just VIDEO_ID (11 chars)
        
        if len(url) == 11 and not '/' in url:
            return url
        
        patterns = [
            r'(?:v=|/)([0-9A-Za-z_-]{11}).*',
            r'youtu\.be/([0-9A-Za-z_-]{11})',
            r'embed/([0-9A-Za-z_-]{11})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        # Fallback: return URL as-is (shouldn't happen with valid YouTube URLs)
        return url
    
    def _enumerate(self, url: str) -> Iterable[str]:
        opts = dict(YDL_BASE_OPTS)
        opts['extract_flat'] = True
        
        # CRITICAL FIX: Clean playlist URLs to avoid single-video extraction
        # When users paste from YouTube, they often get: watch?v=VIDEO_ID&list=PLAYLIST_ID
        # This causes the extractor service to resolve only that video instead of the full playlist
        original_url = url
        if 'list=' in url and ('watch?v=' in url or '/watch?' in url):
            # Extract playlist ID and reconstruct proper playlist URL
            import re
            playlist_match = re.search(r'[?&]list=([^&]+)', url)
            if playlist_match:
                playlist_id = playlist_match.group(1)
                url = f"https://www.youtube.com/playlist?list={playlist_id}"
                self.logger.info(f"🔧 Cleaned playlist URL: {original_url} → {url}")
        
        self.logger.info(f"🔍 Enumerating URL: {url}")
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        if not info:
            self.logger.warning(f"⚠️ No info extracted from URL: {url}")
            return []
        
        # Log what we got
        has_entries = 'entries' in info
        num_entries = len(info.get('entries', [])) if has_entries else 0
        self.logger.info(f"📋 Extracted info: has_entries={has_entries}, num_entries={num_entries}, type={info.get('_type', 'unknown')}")
        
        if 'entries' in info and isinstance(info['entries'], list):
            for idx, e in enumerate(info['entries']):
                if not e:
                    continue
                vid = e.get('url') or e.get('id')
                if vid:
                    video_url = f"https://www.youtube.com/watch?v={vid}" if len(vid) == 11 and not vid.startswith('http') else vid
                    self.logger.debug(f"  [{idx+1}/{num_entries}] {video_url}")
                    yield video_url
        else:
            self.logger.info(f"📹 Single video (no entries): {url}")
            yield url

    def _process_video(self, db: Session, video_url: str, job: Job):
        # Quick existence check
        existing = db.get(Video, self._extract_video_id(video_url))
        if existing and existing.transcript_hash:
            job.items_skipped += 1
            db.commit()
            return

        # Fetch subtitle content through the extraction service workflow.
        # Key insight: transient URLs can expire quickly, so extraction and fetch should stay coupled.
        import tempfile
        import os
        
        temp_dir = tempfile.mkdtemp()
        subtitle_content = None
        subtitle_format_used = None
        
        opts = dict(YDL_BASE_OPTS)
        opts.update({
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': settings.allowed_langs,
            'skip_download': True,
            'outtmpl': os.path.join(temp_dir, '%(id)s.%(ext)s'),
            # Request subtitle fetch through the extraction client.
            'subtitlesformat': 'vtt/srv1/srv2/srv3/json3',
        })
        
        # Use the extractor workflow path to avoid transient subtitle fetch failures.
        with YoutubeDL(opts) as ydl:
            try:
                # Get info first
                info = ydl.extract_info(video_url, download=False)
                video_id = info.get('id')
                
                # Trigger subtitle download via extractor workflow.
                if info.get('subtitles') or info.get('automatic_captions'):
                    ydl.params['skip_download'] = True
                    
                    # Trigger subtitle processing
                    ydl.process_ie_result(info, download=True)
                    
            except Exception as e:
                self.logger.warning(f"extractor subtitle download failed: {e}")
                info = ydl.extract_info(video_url, download=False)  # Fallback to just metadata

        if not info:
            return
        video_id = info.get('id') or self._extract_video_id(video_url)
        channel_id = info.get('channel_id')
        channel_name = info.get('channel') or info.get('uploader')
        title = info.get('title')
        subs = info.get('subtitles') or {}
        auto_subs = info.get('automatic_captions') or {}

        manual_sub_available = any(subs.get(lang) for lang in settings.allowed_langs)
        auto_sub_available = any(auto_subs.get(lang) for lang in settings.allowed_langs)

        chosen_kind = None
        raw_text = None
        processing_start = time.time()
        had_punctuation = False
        gpt_enhanced = False
        punctuation_metrics = {}
        selected_priority = None
        subtitle_format_found = None
        existing_duplicates = []

        # Check temp directory for subtitle files produced by extractor download.
        # Use smart priority: manual > auto, and prefer VTT/JSON3 formats
        subtitle_candidates = []
        
        if info:
            video_id = info.get('id')
            subs = info.get('subtitles', {})
            auto_subs = info.get('automatic_captions', {})
            
            # Scan for all available subtitle files
            for lang in settings.allowed_langs:
                for ext in ['vtt', 'json3', 'srv1', 'srv2', 'srv3', 'srt']:
                    potential_path = os.path.join(temp_dir, f"{video_id}.{lang}.{ext}")
                    if os.path.exists(potential_path):
                        # Determine if manual or auto
                        kind_str = 'manual' if subs.get(lang) else 'auto'
                        kind_enum = SubtitleKind.manual if subs.get(lang) else SubtitleKind.auto
                        priority = _get_format_priority(kind_str, ext)
                        
                        subtitle_candidates.append({
                            'path': potential_path,
                            'format': ext,
                            'kind': kind_enum,
                            'kind_str': kind_str,
                            'priority': priority,
                            'lang': lang,
                        })
                        self.logger.debug(f"Found {kind_str} {ext} subtitle (priority {priority}): {potential_path}")
        
        # Select best subtitle file by priority (lowest score wins)
        subtitle_file_path = None
        subtitle_format_found = None
        selected_priority = None
        
        if subtitle_candidates:
            best = min(subtitle_candidates, key=lambda x: x['priority'])
            subtitle_file_path = best['path']
            subtitle_format_found = best['format']
            chosen_kind = best['kind']
            selected_priority = best['priority']
            self.logger.info(
                f"Selected {best['kind_str']} {best['format']} subtitle "
                f"(priority {selected_priority}) from {len(subtitle_candidates)} candidates"
            )

        # Read and parse subtitle file
        if subtitle_file_path:
            try:
                with open(subtitle_file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                self.logger.info(f"Read {len(content)} bytes from {subtitle_format_found} file")
                
                # Parse based on format
                if subtitle_format_found == 'json3':
                    # JSON3 format
                    import json
                    json_data = json.loads(content)
                    text_segments = []
                    for event in json_data.get('events', []):
                        for seg in event.get('segs', []):
                            text = seg.get('utf8', '').strip()
                            if text:
                                text_segments.append(text)
                    raw_text = ' '.join(text_segments)
                    self.logger.info(f"Extracted {len(text_segments)} segments, {len(raw_text)} chars from JSON3")
                
                else:
                    # VTT/SRT/srv formats - extract text lines, skip timestamps
                    import re
                    lines = content.split('\n')
                    text_lines = []
                    for line in lines:
                        line = line.strip()
                        if (line and 
                            not line.startswith('WEBVTT') and
                            not line.startswith('NOTE') and
                            not '-->' in line and
                            not line.isdigit()):
                            # Strip VTT inline timing tags like <00:00:06.400> and <c>
                            cleaned = re.sub(r'<\d{2}:\d{2}:\d{2}\.\d{3}>', '', line)  # Remove timestamps
                            cleaned = re.sub(r'</?c>', '', cleaned)  # Remove <c> and </c> tags
                            cleaned = re.sub(r'<[^>]+>', '', cleaned)  # Remove any other tags
                            cleaned = cleaned.strip()
                            if cleaned:
                                text_lines.append(cleaned)
                    raw_text = ' '.join(text_lines)
                    self.logger.info(f"Extracted {len(text_lines)} lines, {len(raw_text)} chars from {subtitle_format_found}")
                        
            except Exception as e:
                self.logger.error(f"Failed to read subtitle file: {type(e).__name__}: {e}")
                raw_text = None
        
        # Analyze punctuation quality and determine if GPT enhancement needed
        had_punctuation = False
        gpt_enhanced = False
        punctuation_metrics = {}
        estimated_tokens = None
        estimated_cost_usd = None
        actual_tokens_used = None
        
        if raw_text:
            has_quality, metrics = has_good_punctuation(raw_text)
            had_punctuation = has_quality
            punctuation_metrics = metrics
            
            # Calculate cost estimate for ALL transcripts (for analytics)
            cost_estimate = estimate_punctuation_cost(raw_text, model="gpt-3.5-turbo")
            estimated_tokens = cost_estimate['estimated_total_tokens']
            estimated_cost_usd = cost_estimate['total_cost_usd']
            
            self.logger.info(
                f"Punctuation analysis for {video_id}: quality_score={metrics.get('quality_score', 0)}/4, "
                f"has_good_quality={has_quality}, est_cost=${estimated_cost_usd:.6f} ({estimated_tokens} tokens)"
            )
            
            # Only enhance auto-generated captions that lack punctuation
            # Manual captions are usually high quality already
            if not has_quality and chosen_kind == SubtitleKind.auto:
                self.logger.info(
                    f"Caption needs GPT punctuation restoration. "
                    f"Estimated cost: ${estimated_cost_usd:.6f} ({estimated_tokens} tokens)"
                )
                
                # Enhance with GPT
                import asyncio
                raw_text, actual_tokens_used = asyncio.run(self.enhance_punctuation_with_gpt(raw_text))
                gpt_enhanced = True
            elif not has_quality and chosen_kind == SubtitleKind.manual:
                self.logger.warning(
                    f"Manual caption has poor punctuation quality (unexpected). "
                    f"Quality score: {metrics.get('quality_score', 0)}/4"
                )
        
        # Cleanup temp directory
        try:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception:
            pass
        
        # Calculate processing time
        processing_time_ms = int((time.time() - processing_start) * 1000)

        # If no subtitles available or extraction failed, automatically use Whisper transcription
        if not raw_text and (manual_sub_available or auto_sub_available):
            self.logger.warning(f"Caption existed for {video_id} but extraction failed (extractor issue) - falling back to Whisper transcription")
            return self._transcribe_video(db, video_url, job)
        
        if not raw_text and not manual_sub_available and not auto_sub_available:
            self.logger.info(f"No captions available for {video_id} - using Whisper transcription")
            return self._transcribe_video(db, video_url, job)

        # Note: chosen_kind already set earlier during subtitle file detection

        cleaned = None
        enriched = None
        transcript_hash = None

        if raw_text:
            cleaned = self.cleaner.clean_srt(raw_text)
            transcript_hash = _hash(cleaned)
            
            # Check for duplicate transcripts across other videos
            if transcript_hash:
                from sqlalchemy import select
                existing_duplicates = db.execute(
                    select(Video).where(
                        (Video.transcript_hash == transcript_hash) & 
                        (Video.video_id != video_id)
                    )
                ).scalars().all()
                
                if existing_duplicates:
                    channels = set(d.channel_id for d in existing_duplicates if d.channel_id)
                    self.logger.warning(
                        "Duplicate transcript detected for video %s (hash=%s). Found %d duplicates across %d channels: %s",
                        video_id, transcript_hash[:12], len(existing_duplicates), 
                        len(channels), list(channels)
                    )
            
            # FIX: Only enrich if GPT was NOT used (GPT already formats text)
            # If GPT enhanced, the text is already properly formatted with punctuation and paragraphs
            if job.enrichment_enabled if hasattr(job, 'enrichment_enabled') else settings.enrichment_default:
                if gpt_enhanced:
                    # GPT already formatted the text, use it as the enriched version
                    enriched = cleaned
                else:
                    # No GPT enhancement, use basic enrichment (paragraph splitting)
                    enriched = self.cleaner.enrich(cleaned)

        now = dt.datetime.utcnow()
        video = existing or Video(video_id=video_id)
        video.channel_id = channel_id
        video.source_url = video_url
        video.playlist_id = None  # can be extended later
        video.title = title
        video.duration_seconds = info.get('duration')  # Capture duration from extractor metadata
        video.manual_sub_available = manual_sub_available
        video.auto_sub_available = auto_sub_available
        video.selected_sub_kind = chosen_kind
        video.transcript_hash = transcript_hash
        video.transcript_text_clean = cleaned
        video.transcript_text_enriched = enriched
        # Processing metadata (new)
        video.source_format = subtitle_format_found
        video.had_punctuation = had_punctuation
        video.gpt_enhanced = gpt_enhanced
        video.processing_time_ms = processing_time_ms
        video.format_priority = selected_priority
        # Cost tracking
        video.estimated_tokens = estimated_tokens
        video.estimated_cost_usd = estimated_cost_usd
        video.actual_tokens_used = actual_tokens_used
        # Set duplicate_group if duplicates found
        if transcript_hash and existing_duplicates:
            video.duplicate_group = transcript_hash[:12]
        # srt metadata
        if raw_text:
            video.srt_kind = chosen_kind.value if chosen_kind else None
        else:
            video.srt_kind = None
        video.first_ingested_at = video.first_ingested_at or now
        video.updated_at = now
        video.last_checked_at = now
        # Track successful processing
        video.processing_status = 'success'
        db.add(video)
        db.commit()

        # Link video to KB if kb_id was provided in the job
        if job.kb_id:
            # Check if link already exists
            existing_link = db.query(KBVideo).filter(
                KBVideo.kb_id == job.kb_id,
                KBVideo.video_id == video_id
            ).first()
            
            if not existing_link:
                # Create new link
                kb_video = KBVideo(
                    kb_id=job.kb_id,
                    video_id=video_id,
                    added_at=now
                )
                db.add(kb_video)
                
                # Update KB total_videos counter
                kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == job.kb_id).first()
                if kb:
                    kb.total_videos = (kb.total_videos or 0) + 1
                    kb.updated_at = now
                
                db.commit()
                self.logger.info(f"✅ Linked video {video_id} to KB {job.kb_id}")
            else:
                self.logger.info(f"Video {video_id} already linked to KB {job.kb_id}")

        # Raw transcript archival (plain text, ready for punctuation/RAGFlow)
        if settings.store_raw_subs and raw_text:
            folder_key = channel_id or 'unknown'
            out_dir = os.path.join(settings.raw_subs_root, folder_key)
            os.makedirs(out_dir, exist_ok=True)
            raw_filename = os.path.join(out_dir, f"{video_id}.txt")
            try:
                with open(raw_filename, 'w', encoding='utf-8') as f:
                    f.write(raw_text)
                video.srt_path = raw_filename
                video.srt_generated = False
                db.commit()  # Commit the srt_path update
                self.logger.info(f"Saved transcript text: {raw_filename} ({len(raw_text)} chars)")
            except Exception as e:
                self.logger.error(f"Failed to save transcript for {video_id}: {e}")

        # Upload to RAGFlow if enabled and we have good quality content
        self.logger.info(
            f"📊 RAGFlow Upload Check for {video_id}:"
        )
        self.logger.info(f"  - RAGFlow enabled: {settings.ragflow_enabled}")
        self.logger.info(f"  - Has text: {bool(raw_text)} ({len(raw_text) if raw_text else 0} chars)")
        self.logger.info(f"  - Has good punctuation: {had_punctuation}")
        self.logger.info(f"  - GPT enhanced: {gpt_enhanced}")
        self.logger.info(f"  - Quality score: {punctuation_metrics.get('quality_score', 0)}/4")
        self.logger.info(f"  - KB ID: {job.kb_id}")
        
        # QUALITY CHECK RESTORED: Only upload transcripts with proper punctuation
        # This ensures all content in RAGFlow has proper sentence structure and grammar
        if settings.ragflow_enabled and raw_text and had_punctuation and job.kb_id:
            try:
                # Get KB to find RAGFlow dataset ID
                kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == job.kb_id).first()
                if kb and kb.ragflow_dataset_id:
                    self.logger.info(f"✅ Quality check passed - uploading to RAGFlow...")
                    # Use enriched text (if available) or cleaned text, NOT raw_text
                    # raw_text may contain duplicates or formatting issues from subtitle extraction
                    upload_content = enriched if enriched else cleaned
                    ragflow_success = upload_video_to_ragflow(
                        dataset_id=kb.ragflow_dataset_id,
                        video_id=video_id,
                        title=title,
                        content=upload_content,
                        metadata={
                            "channel_id": channel_id,
                            "channel_name": channel_name,
                            "source_format": subtitle_format_found or "unknown",
                            "had_punctuation": had_punctuation,
                            "gpt_enhanced": gpt_enhanced,
                            "quality_score": punctuation_metrics.get('quality_score', 0),
                            "format_priority": selected_priority,
                            "processing_time_ms": processing_time_ms,
                            "actual_tokens_used": actual_tokens_used,
                            "estimated_cost_usd": estimated_cost_usd,
                            "published_at": info.get('upload_date'),
                            "duration_seconds": info.get('duration'),
                            "view_count": info.get('view_count')
                        }
                    )
                else:
                    self.logger.warning(f"KB {job.kb_id} has no ragflow_dataset_id, skipping upload")
                    ragflow_success = False
                
                if ragflow_success:
                    kb_video = db.query(KBVideo).filter(
                        KBVideo.kb_id == job.kb_id,
                        KBVideo.video_id == video_id,
                    ).first()
                    if kb_video:
                        kb_video.chunks_uploaded = True
                        kb.updated_at = dt.datetime.utcnow()
                    enhancement_note = "GPT-enhanced" if gpt_enhanced else "already high-quality"
                    self.logger.info(
                        f"✅ SUCCESS: Uploaded {video_id} to RAGFlow "
                        f"({enhancement_note}, quality_score={punctuation_metrics.get('quality_score', 0)}/4)"
                    )
                else:
                    self.logger.warning(f"❌ Failed to upload {video_id} to RAGFlow")
                    
            except Exception as e:
                self.logger.error(f"❌ Error uploading {video_id} to RAGFlow: {e}")
        elif settings.ragflow_enabled and raw_text and not had_punctuation:
            # This should NEVER happen if enhancement is working correctly
            self.logger.error(
                f"❌ QUALITY CHECK FAILED: {video_id} has poor punctuation quality and was NOT enhanced! "
                f"This indicates a bug in the enhancement logic. "
                f"Quality score: {punctuation_metrics.get('quality_score', 0)}/4, "
                f"GPT enhanced: {gpt_enhanced}"
            )
        elif not settings.ragflow_enabled:
            self.logger.info(f"⏭️  RAGFlow disabled - skipping upload for {video_id}")
        elif not raw_text:
            self.logger.info(f"⏭️  No transcript text - skipping upload for {video_id}")
        elif not job.kb_id:
            self.logger.info(f"⏭️  No KB ID - skipping upload for {video_id}")

        # If no subtitles, still count as processed but flagged for potential future download decision
        job.items_processed += 1
        db.commit()

    def _process_document_upload(self, db: Session, job: Job):
        """
        Process uploaded document (PDF, DOCX, TXT, MD) and upload to RAGFlow
        
        Flow:
        1. Read document file from disk
        2. Upload directly to RAGFlow (RAGFlow handles parsing)
        3. Update Video record with RAGFlow metadata
        """
        from ..utils.ragflow import get_ragflow_client
        from ..models import Video, KnowledgeBase, KBVideo
        from pathlib import Path
        
        try:
            # Extract file path from job.input_url (format: "file:///app/uploads/documents/uuid.ext")
            file_path = job.input_url.replace("file://", "")
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                raise FileNotFoundError(f"Document file not found: {file_path}")
            
            # Get Video record (created during upload)
            video_id = file_path_obj.stem  # UUID from filename
            video = db.query(Video).filter(Video.video_id == video_id).first()
            if not video:
                raise ValueError(f"Video record not found for document: {video_id}")
            
            # Get Knowledge Base
            if not job.kb_id:
                raise ValueError("Job missing kb_id for document upload")
            
            kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == job.kb_id).first()
            if not kb:
                raise ValueError(f"Knowledge base not found: {job.kb_id}")
            
            # Read document content
            with open(file_path, 'rb') as f:
                file_content = f.read()
            
            self.logger.info(
                f"Processing document upload: {video.title} "
                f"({len(file_content)} bytes, KB: {kb.name})"
            )
            
            # Get RAGFlow client
            ragflow_client = get_ragflow_client()
            
            if not ragflow_client.enabled:
                self.logger.warning("RAGFlow disabled - skipping document upload")
                return
            
            # Use KB's existing RAGFlow dataset ID (don't create new dataset)
            if not kb.ragflow_dataset_id:
                # This can happen if the KB was created while RAGFlow was misconfigured
                # (e.g., tenant model authorization not set). Try to repair by linking
                # an owned dataset by name, or creating a fresh dataset.
                self.logger.warning(
                    "Knowledge base %s missing RAGFlow dataset ID; attempting to provision/link dataset",
                    kb.name,
                )

                ds = None
                err = None
                for candidate in [kb.name, kb.display_name]:
                    if not candidate:
                        continue
                    ds, err = ragflow_client.find_dataset_by_name(candidate)
                    if ds:
                        break

                if not ds:
                    ds = ragflow_client.create_dataset(
                        name=kb.name,
                        description=kb.description or "",
                        chunk_method="naive",
                    )

                dataset_id = (ds or {}).get("id")
                if not dataset_id:
                    raise ValueError(
                        f"Knowledge base {kb.name} missing RAGFlow dataset ID and auto-provision failed"
                        + (f" ({(err or {}).get('message')})" if err else "")
                    )

                kb.ragflow_dataset_id = dataset_id
                kb.updated_at = dt.datetime.utcnow()
                db.add(kb)
                db.commit()

                self.logger.info(
                    "✅ Linked/provisioned RAGFlow dataset for KB %s (dataset=%s)",
                    kb.name,
                    dataset_id,
                )
            
            dataset_id = kb.ragflow_dataset_id
            self.logger.info(f"Uploading document to RAGFlow KB: {kb.name} (dataset: {dataset_id})")
            
            # Upload document to RAGFlow
            # RAGFlow will handle PDF/DOCX/TXT/MD parsing internally
            import requests
            
            files = {
                'file': (file_path_obj.name, file_content, self._get_mime_type(file_path_obj.suffix))
            }
            
            response = ragflow_client._retry_request(
                "POST",
                f"{ragflow_client.api_url}/datasets/{dataset_id}/documents",
                headers={"Authorization": f"Bearer {ragflow_client.api_key}"},
                files=files,
                timeout=60
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                if result.get("code") == 0:
                    # Extract document ID from response to trigger parsing
                    data = result.get("data", [])
                    doc_id = None
                    if data and len(data) > 0:
                        doc_id = data[0].get("id")
                    
                    self.logger.info(
                        f"✅ Uploaded document {video.title} to RAGFlow "
                        f"(KB: {kb.name}, dataset: {dataset_id}, doc_id: {doc_id}, size: {len(file_content)} bytes)"
                    )
                    
                    # CRITICAL: Trigger parsing after upload (RAGFlow doesn't auto-parse)
                    if doc_id:
                        self.logger.info(f"Triggering parsing for document {doc_id}...")
                        parse_success = ragflow_client.trigger_parsing(dataset_id, [doc_id])
                        if parse_success:
                            self.logger.info(f"✅ Parsing triggered for document {doc_id}")
                        else:
                            self.logger.warning(f"⚠️ Failed to trigger parsing for document {doc_id}")
                    else:
                        self.logger.warning(f"⚠️ No document ID returned - cannot trigger parsing")
                    
                    # Update Video record
                    video.first_ingested_at = dt.datetime.utcnow()
                    video.updated_at = dt.datetime.utcnow()
                    db.commit()
                    
                    job.items_processed += 1
                else:
                    raise RuntimeError(f"RAGFlow API error: {result.get('message')}")
            else:
                raise RuntimeError(
                    f"Failed to upload document: {response.status_code} - {response.text[:200]}"
                )
                
        except Exception as e:
            self.logger.error(f"Error processing document upload: {e}")
            job.status = JobStatus.error
            job.error_message = str(e)
            db.commit()
            raise
    
    def _process_audio_upload(self, db: Session, job: Job):
        """
        Process uploaded audio/video file with Whisper transcription
        
        Flow:
        1. Read audio/video file from disk (already uploaded)
        2. Send to Whisper API for transcription (verbose_json for segments)
        3. Parse sentence-level segments
        4. Create transcript chunks with timestamp boundaries
        5. Upload to RAGFlow knowledge base
        """
        from ..models import Video, KnowledgeBase
        from pathlib import Path
        import requests
        
        try:
            # Extract file path from job.input_url (format: "file:///app/uploads/media/uuid.ext")
            file_path = job.input_url.replace("file://", "")
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                raise FileNotFoundError(f"Audio file not found: {file_path}")
            
            # Get Video record (created during upload)
            video_id = file_path_obj.stem  # UUID from filename
            video = db.query(Video).filter(Video.video_id == video_id).first()
            if not video:
                raise ValueError(f"Video record not found for audio: {video_id}")
            
            # Get Knowledge Base
            if not job.kb_id:
                raise ValueError("Job missing kb_id for audio upload")
            
            kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == job.kb_id).first()
            if not kb:
                raise ValueError(f"Knowledge base not found: {job.kb_id}")
            
            self.logger.info(
                f"Processing audio upload: {video.title} "
                f"(file: {file_path_obj.name}, KB: {kb.name})"
            )
            
            whisper_candidates = self._get_whisper_endpoint_candidates()
            if not whisper_candidates:
                raise ValueError("No Whisper API configured")

            self.logger.info(f"Sending {file_path_obj.name} to Whisper for transcription")

            transcript_text = ''
            segments = []
            whisper_source_used: str | None = None
            last_error: str | None = None

            for candidate_name, candidate_url, candidate_headers in whisper_candidates:
                try:
                    self.logger.info("Transcribing via Whisper (%s)", candidate_name)
                    result = self._call_whisper(url=candidate_url, headers=candidate_headers, file_path=file_path)
                    transcript_text = (result.get('text') or '').strip()
                    segments = result.get('segments', []) or []
                    if not transcript_text:
                        raise ValueError("Whisper returned empty transcript")
                    whisper_source_used = candidate_name
                    self.logger.info(
                        f"✅ Whisper transcribed {video.title}: "
                        f"{len(transcript_text)} chars, {len(segments)} segments (source={candidate_name})"
                    )
                    break
                except Exception as exc:
                    last_error = str(exc)
                    self.logger.warning("Whisper (%s) attempt failed: %s", candidate_name, exc)

            if not transcript_text:
                raise RuntimeError(last_error or "Whisper transcription failed")
            
            # Clean transcript
            transcript_clean = self.cleaner.clean_srt(transcript_text)
            
            # Update Video record with transcript
            video.transcript_text_clean = transcript_clean
            video.srt_path = str(file_path)
            video.srt_kind = 'whisper'
            video.srt_generated = True
            video.selected_sub_kind = None
            video.whisper_source = whisper_source_used
            
            # Store transcript hash for deduplication
            transcript_hash = _hash(transcript_clean)
            video.transcript_hash = transcript_hash
            
            # TODO: Store segments for word-level chunking
            # For now, segments are logged but not persisted to DB
            if segments:
                self.logger.info(
                    f"Segments preview (first 3): {segments[:3]}"
                )
            
            video.first_ingested_at = dt.datetime.utcnow()
            video.updated_at = dt.datetime.utcnow()
            db.commit()
            
            # Upload transcript to RAGFlow using KB's dataset ID
            self.logger.info(f"Uploading transcript to RAGFlow KB: {kb.name} (dataset: {kb.ragflow_dataset_id})")
            
            if not kb.ragflow_dataset_id:
                # Same repair logic as document uploads: attempt to link/create a dataset.
                from ..utils.ragflow import get_ragflow_client

                ragflow_client = get_ragflow_client()
                if ragflow_client.enabled:
                    self.logger.warning(
                        "Knowledge base %s missing RAGFlow dataset ID; attempting to provision/link dataset",
                        kb.name,
                    )

                    ds = None
                    err = None
                    for candidate in [kb.name, kb.display_name]:
                        if not candidate:
                            continue
                        ds, err = ragflow_client.find_dataset_by_name(candidate)
                        if ds:
                            break

                    if not ds:
                        ds = ragflow_client.create_dataset(
                            name=kb.name,
                            description=kb.description or "",
                            chunk_method="naive",
                        )

                    dataset_id = (ds or {}).get("id")
                    if dataset_id:
                        kb.ragflow_dataset_id = dataset_id
                        kb.updated_at = dt.datetime.utcnow()
                        db.add(kb)
                        db.commit()
                        self.logger.info(
                            "✅ Linked/provisioned RAGFlow dataset for KB %s (dataset=%s)",
                            kb.name,
                            dataset_id,
                        )

            if not kb.ragflow_dataset_id:
                raise ValueError(
                    f"Knowledge base {kb.name} missing RAGFlow dataset ID and auto-provision failed"
                )
            
            from ..utils.ragflow import upload_video_to_ragflow
            
            ragflow_success = upload_video_to_ragflow(
                dataset_id=kb.ragflow_dataset_id,
                video_id=video.video_id,
                title=video.title or file_path_obj.name,
                content=transcript_clean,
                metadata={
                    "source_format": "whisper",
                    "upload_source": "audio_upload",
                    "file_type": file_path_obj.suffix,
                    "kb_name": kb.name,
                    "kb_id": kb.id
                }
            )
            
            if not ragflow_success:
                self.logger.warning(f"Failed to upload to RAGFlow, but continuing")
            else:
                kb_video = db.query(KBVideo).filter(
                    KBVideo.kb_id == job.kb_id,
                    KBVideo.video_id == video.video_id,
                ).first()
                if kb_video:
                    kb_video.chunks_uploaded = True
                    kb.updated_at = dt.datetime.utcnow()

            
            job.items_processed += 1
            self.logger.info(
                f"✅ Audio upload complete: {video.title} → KB: {kb.name}"
            )
            
        except Exception as e:
            self.logger.error(f"Error processing audio upload: {e}", exc_info=True)
            job.status = JobStatus.error
            job.error_message = str(e)
            db.commit()
            raise
    
    @staticmethod
    def _get_mime_type(suffix: str) -> str:
        """Get MIME type for file extension"""
        mime_types = {
            '.pdf': 'application/pdf',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.txt': 'text/plain',
            '.md': 'text/markdown'
        }
        return mime_types.get(suffix.lower(), 'application/octet-stream')

    @staticmethod
    def _extract_video_id(url: str) -> str:
        # Very simple fallback; extractor metadata normally provides id
        if 'watch?v=' in url:
            return url.split('watch?v=')[1][:11]
        return url[-11:]

    @staticmethod
    def _seconds_to_srt_time(seconds: float) -> str:
        """Convert seconds to SRT timestamp format (HH:MM:SS,mmm)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        milliseconds = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

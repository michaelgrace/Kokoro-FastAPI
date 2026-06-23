# Phase 6b.2: Document Upload Integration (PDF, DOCX, TXT, MD)

**Date**: November 11, 2025  
**Status**: Ready to implement  
**Estimated Time**: 2-3 hours  
**Goal**: Add document upload to downloader API using existing Docling service

---

## Executive Summary

**What we have**:
- ✅ Docling service running (`api-docling` on port 1421)
- ✅ Docling supports: PDF, DOCX, TXT, MD via `/convert` endpoint
- ✅ Database schema ready (Video model with `content_type` field)
- ✅ YouTube video ingestion working end-to-end

**What we're adding**:
- 📄 `POST /files/upload/document` - Upload documents
- 🔗 Wire to Docling for text extraction
- 💾 Store in database with `content_type=upload_document`
- 🔀 Integrate with existing chunking pipeline

**Time Breakdown**:
- Document upload endpoint: 45 min
- Docling integration: 45 min
- Database wiring: 30 min
- Testing: 30 min

---

## Architecture Overview

### Current Flow (YouTube):
```
YouTube URL
  ↓
yt-dlp download
  ↓
Whisper transcription
  ↓
Store in Video table
  ↓
Chunk transcript
  ↓
Store in TranscriptChunk table
```

### New Flow (Documents):
```
Upload PDF/DOCX/TXT/MD
  ↓
Save to /app/uploads/documents/
  ↓
Send to Docling API (/convert)
  ↓
Extract text + metadata
  ↓
Store in Video table (content_type=upload_document)
  ↓
Chunk text
  ↓
Store in TranscriptChunk table
```

---

## Implementation Steps

### Step 1: Create Upload Endpoint (45 min)

**File**: `packages/downloader/api/routes/files.py` (NEW)

```python
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from sqlalchemy.orm import Session
import os
import shutil
import uuid
from pathlib import Path
from typing import Optional
import requests

from ..db import get_session
from ..models import Job, Video, KnowledgeBase
from ..services.queue import InMemoryQueue
from ..routes.jobs import queue_ref

router = APIRouter(prefix="/files", tags=["files"])

UPLOAD_DIR = Path("/app/uploads/documents")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Supported formats
DOCUMENT_FORMATS = {
    '.pdf': 'application/pdf',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.txt': 'text/plain',
    '.md': 'text/markdown'
}

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

@router.post("/upload/document")
async def upload_document(
    file: UploadFile = File(...),
    kb_id: str = Form(...),
    title: Optional[str] = Form(None),
    db: Session = Depends(get_session)
):
    """
    Upload a document (PDF, DOCX, TXT, MD) for ingestion
    
    Args:
        file: Document file
        kb_id: Knowledge base ID to add document to
        title: Optional custom title (defaults to filename)
    
    Returns:
        job_id: ID for tracking ingestion progress
    """
    
    # Validate knowledge base exists
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    if not kb:
        raise HTTPException(status_code=404, detail=f"Knowledge base {kb_id} not found")
    
    # Validate file extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in DOCUMENT_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format: {suffix}. Supported: {', '.join(DOCUMENT_FORMATS.keys())}"
        )
    
    # Validate file size
    file_content = await file.read()
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max size: 50 MB"
        )
    
    # Save file
    file_id = str(uuid.uuid4())
    file_path = UPLOAD_DIR / f"{file_id}{suffix}"
    
    with open(file_path, 'wb') as f:
        f.write(file_content)
    
    # Create Video record
    video = Video(
        video_id=file_id,  # Use UUID as video_id
        title=title or file.filename,
        content_type='upload_document',
        file_path=str(file_path),
        file_format=suffix,
        file_size=len(file_content),
        duration=None,  # N/A for documents
        status='pending'
    )
    db.add(video)
    db.flush()
    
    # Create Job
    job = Job(
        video_id=video.video_id,
        status='pending',
        job_type='document_upload'
    )
    db.add(job)
    db.commit()
    
    # Queue for processing
    queue_ref.enqueue({'job_id': job.id})
    
    return {
        'job_id': job.id,
        'video_id': video.video_id,
        'filename': file.filename,
        'size': len(file_content),
        'format': suffix,
        'kb_id': kb_id,
        'status': 'queued'
    }
```

**Register router** in `api/main.py`:
```python
from .routes import jobs, videos, health, knowledge_bases, files  # Add files

app.include_router(files.router)  # Add this line
```

---

### Step 2: Update Video Model (30 min)

**File**: `packages/downloader/api/models.py`

```python
# Add new fields to Video model
class Video(Base):
    __tablename__ = "videos"
    
    video_id = Column(String, primary_key=True)
    title = Column(String)
    duration = Column(Integer, nullable=True)  # Make nullable
    transcript = Column(Text, nullable=True)
    status = Column(String, default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # NEW FIELDS
    content_type = Column(
        String,
        default='youtube',
        nullable=False,
        comment='youtube | upload_document | upload_audio | upload_video'
    )
    file_path = Column(String, nullable=True, comment='Path for uploaded files')
    file_format = Column(String, nullable=True, comment='File extension: .pdf, .docx, etc.')
    file_size = Column(Integer, nullable=True, comment='File size in bytes')
```

**Create Alembic Migration**:
```bash
# In downloader container
docker exec api-downloader alembic revision -m "add document upload fields"
```

Edit the generated migration file:
```python
def upgrade():
    op.add_column('videos', sa.Column('content_type', sa.String(), nullable=False, server_default='youtube'))
    op.add_column('videos', sa.Column('file_path', sa.String(), nullable=True))
    op.add_column('videos', sa.Column('file_format', sa.String(), nullable=True))
    op.add_column('videos', sa.Column('file_size', sa.Integer(), nullable=True))
    
    # Make duration nullable
    op.alter_column('videos', 'duration', nullable=True)

def downgrade():
    op.drop_column('videos', 'file_size')
    op.drop_column('videos', 'file_format')
    op.drop_column('videos', 'file_path')
    op.drop_column('videos', 'content_type')
    op.alter_column('videos', 'duration', nullable=False)
```

Run migration:
```bash
docker exec api-downloader alembic upgrade head
```

---

### Step 3: Docling Integration (45 min)

**File**: `packages/downloader/api/services/docling.py` (NEW)

```python
import requests
import logging
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

DOCLING_API_URL = "http://api-docling:8080"

class DoclingService:
    """Service for extracting text from documents using Docling API"""
    
    def extract_text(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from document using Docling
        
        Args:
            file_path: Path to document file
        
        Returns:
            {
                'text': 'extracted text',
                'page_count': 10,  # For PDFs
                'word_count': 2500,
                'paragraphs': [...]  # For TXT/MD
            }
        
        Raises:
            Exception: If extraction fails
        """
        try:
            logger.info(f"Extracting text from {file_path} via Docling")
            
            # Send file to Docling
            with open(file_path, 'rb') as f:
                response = requests.post(
                    f"{DOCLING_API_URL}/convert",
                    files={'file': f},
                    timeout=60  # 1 minute timeout
                )
            
            if not response.ok:
                raise Exception(f"Docling API error: {response.status_code} - {response.text}")
            
            result = response.json()
            
            # Extract text from Docling response
            document = result.get('document', {})
            
            # Handle different document types
            if document.get('type') == 'txt_fallback':
                # Plain text
                paragraphs = document.get('paragraphs', [])
                text = '\n\n'.join(paragraphs)
                return {
                    'text': text,
                    'paragraphs': paragraphs,
                    'paragraph_count': len(paragraphs),
                    'word_count': len(text.split()),
                    'format': 'txt'
                }
            
            elif document.get('type') == 'vtt_fallback':
                # VTT (shouldn't happen for document upload, but handle it)
                cues = document.get('cues', [])
                text = ' '.join([cue.get('text', '') for cue in cues])
                return {
                    'text': text,
                    'cue_count': len(cues),
                    'word_count': len(text.split()),
                    'format': 'vtt'
                }
            
            else:
                # PDF/DOCX via Docling (full parse)
                # Extract text from document structure
                text = self._extract_from_docling_structure(document)
                
                return {
                    'text': text,
                    'word_count': len(text.split()),
                    'format': 'docling'
                }
        
        except Exception as e:
            logger.error(f"Docling extraction failed: {str(e)}")
            raise Exception(f"Failed to extract text from document: {str(e)}")
    
    def _extract_from_docling_structure(self, document: dict) -> str:
        """
        Extract plain text from Docling's document structure
        
        Docling returns structured data (tables, paragraphs, headings, etc.)
        We need to flatten this to plain text for chunking
        """
        # This is a simplified extraction - Docling's actual structure may vary
        # Adjust based on real Docling output
        
        text_parts = []
        
        # Try common fields
        if 'text' in document:
            return document['text']
        
        if 'content' in document:
            return document['content']
        
        if 'body' in document:
            body = document['body']
            if isinstance(body, str):
                return body
            elif isinstance(body, list):
                for item in body:
                    if isinstance(item, dict) and 'text' in item:
                        text_parts.append(item['text'])
                    elif isinstance(item, str):
                        text_parts.append(item)
        
        # Fallback: stringify the whole document
        if not text_parts:
            import json
            return json.dumps(document, indent=2)
        
        return '\n\n'.join(text_parts)

docling_service = DoclingService()
```

---

### Step 4: Update Ingestion Service (45 min)

**File**: `packages/downloader/api/services/ingest.py`

Add document processing to existing `run_job` method:

```python
from .docling import docling_service

class IngestionService:
    def run_job(self, db: Session, job_id: str):
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            raise Exception(f"Job {job_id} not found")
        
        video = db.query(Video).filter(Video.video_id == job.video_id).first()
        if not video:
            raise Exception(f"Video {job.video_id} not found")
        
        try:
            job.status = 'running'
            db.commit()
            
            # Route based on content type
            if video.content_type == 'youtube':
                self._process_youtube(db, job, video)
            
            elif video.content_type == 'upload_document':
                self._process_document(db, job, video)
            
            else:
                raise Exception(f"Unsupported content type: {video.content_type}")
            
            job.status = 'completed'
            video.status = 'completed'
            db.commit()
        
        except Exception as e:
            job.status = 'failed'
            job.error_message = str(e)
            video.status = 'failed'
            db.commit()
            raise
    
    def _process_youtube(self, db: Session, job: Job, video: Video):
        """Existing YouTube processing logic"""
        # ... existing code ...
        pass
    
    def _process_document(self, db: Session, job: Job, video: Video):
        """New document processing logic"""
        logger.info(f"Processing document {video.video_id}")
        
        # 1. Extract text via Docling
        result = docling_service.extract_text(video.file_path)
        
        # 2. Store extracted text as transcript
        video.transcript = result['text']
        video.word_count = result['word_count']
        db.commit()
        
        logger.info(f"Extracted {result['word_count']} words from {video.title}")
        
        # 3. Chunk the text (reuse existing chunking logic)
        from .chunker import chunk_transcript
        
        chunks = chunk_transcript(
            text=video.transcript,
            video_id=video.video_id,
            chunk_size=1000,  # words per chunk
            overlap=100
        )
        
        # 4. Store chunks
        from ..models import TranscriptChunk
        
        for i, chunk_text in enumerate(chunks):
            chunk = TranscriptChunk(
                video_id=video.video_id,
                chunk_index=i,
                text=chunk_text,
                start_time=None,  # N/A for documents
                end_time=None,
                word_count=len(chunk_text.split())
            )
            db.add(chunk)
        
        db.commit()
        logger.info(f"Created {len(chunks)} chunks for {video.video_id}")
```

---

### Step 5: Testing (30 min)

**Test 1: Upload PDF**
```bash
curl -X POST http://localhost:58000/files/upload/document \
  -F "file=@test-doc.pdf" \
  -F "kb_id=YOUR_KB_ID" \
  -F "title=My Test PDF"
```

**Expected Response**:
```json
{
  "job_id": "job_123",
  "video_id": "uuid-456",
  "filename": "test-doc.pdf",
  "size": 102400,
  "format": ".pdf",
  "kb_id": "kb_789",
  "status": "queued"
}
```

**Test 2: Check Job Status**
```bash
curl http://localhost:58000/jobs/job_123
```

**Test 3: Verify Chunks Created**
```bash
curl http://localhost:58000/videos/uuid-456/chunks
```

**Test 4: Test All Formats**
- Upload PDF (500 KB)
- Upload DOCX (200 KB)
- Upload TXT (50 KB)
- Upload MD (100 KB)

**Test 5: Error Cases**
- Upload 60 MB PDF (should fail with 413)
- Upload .exe file (should fail with 400)
- Upload to non-existent KB (should fail with 404)

---

## API Reference

### POST /files/upload/document

**Request**:
```
Content-Type: multipart/form-data

file: (binary)
kb_id: string
title: string (optional)
```

**Response**:
```json
{
  "job_id": "string",
  "video_id": "string",
  "filename": "string",
  "size": 102400,
  "format": ".pdf",
  "kb_id": "string",
  "status": "queued"
}
```

**Errors**:
- `400`: Unsupported file format
- `404`: Knowledge base not found
- `413`: File too large (> 50 MB)
- `500`: Processing error

---

## Database Schema Changes

### videos Table (New Columns)

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| content_type | String | No | 'youtube' | Source type |
| file_path | String | Yes | NULL | Path to uploaded file |
| file_format | String | Yes | NULL | File extension |
| file_size | Integer | Yes | NULL | File size in bytes |
| duration | Integer | Yes | NULL | Duration (now nullable) |

**Enum Values** for `content_type`:
- `youtube` - YouTube video
- `upload_document` - Uploaded PDF/DOCX/TXT/MD
- `upload_audio` - Uploaded MP3/WAV/M4A (Phase 6b.1)
- `upload_video` - Uploaded MP4/MOV (Phase 6b.1)

---

## Integration Checklist

- [ ] Create `api/routes/files.py` with upload endpoint
- [ ] Create `api/services/docling.py` with extraction logic
- [ ] Update `api/models.py` with new fields
- [ ] Create Alembic migration for schema changes
- [ ] Run migration: `alembic upgrade head`
- [ ] Update `api/services/ingest.py` with document processing
- [ ] Register files router in `api/main.py`
- [ ] Test with PDF file
- [ ] Test with DOCX file
- [ ] Test with TXT file
- [ ] Test with MD file
- [ ] Test error cases (wrong format, too large, etc.)
- [ ] Verify chunks created in database
- [ ] Verify content searchable in RAGFlow

---

## Success Criteria

✅ **Functional**:
- Can upload PDF, DOCX, TXT, MD files
- Text extracted via Docling
- Chunks created and stored
- Content searchable in RAGFlow

✅ **Performance**:
- PDF extraction < 10 seconds for 10-page doc
- Chunking < 5 seconds

✅ **Error Handling**:
- Invalid formats rejected with clear message
- Large files (> 50 MB) rejected
- Extraction failures logged and reported

✅ **Data Quality**:
- Extracted text readable (not garbled)
- Chunks have appropriate size (500-1500 words)
- Metadata accurate (word count, page count)

---

## Next Steps (Phase 6b.3: Audio/Video Upload)

After document upload is working:
1. Add `POST /files/upload/media` for MP3, WAV, MP4, MOV
2. Integrate with Whisper for transcription
3. Wire to same chunking pipeline
4. Update UI to show all upload types

**Total MVP Progress After This**:
- ✅ Phase 1-6: Backend complete
- ✅ Phase 6b.2: Document upload (THIS)
- ⏳ Phase 6b.3: Audio/Video upload
- ⏳ Phase 7: Frontend wiring

---

**Estimated Completion**: 2-3 hours  
**Ready to Start**: YES  
**Blocking Issues**: NONE

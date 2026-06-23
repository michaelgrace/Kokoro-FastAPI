from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .db import Base, engine
from .routes import jobs, videos, health, knowledge_bases, files, transcript_check, yt_playlist, llm, content, marketer  
from .services.queue import InMemoryQueue
from .routes.jobs import queue_ref
from .services.ingest import IngestionService
from sqlalchemy.orm import Session
from .db import get_session
from .models import Job

app = FastAPI(title=settings.app_name)

# Configure CORS to allow requests from Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3500",  # composer-sandbox Next.js app
        "http://localhost:3000",  # fallback for direct Next.js
    ],
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],  # Allow all headers
)

# Tables now managed by Alembic migrations. Ensure migrations applied externally.

local_queue = InMemoryQueue(delay_seconds=settings.ingest_delay_seconds)
ingestor = IngestionService()
import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s [%(name)s] %(message)s')
logger = logging.getLogger(__name__)
# Ensure queue logger outputs at INFO
logging.getLogger('api.services.queue').setLevel(logging.INFO)

# Import after queue creation to set reference properly
from .routes import jobs
jobs.queue_ref = local_queue

@app.on_event("startup")
async def startup():
    def handler(item: dict):
        from sqlalchemy.orm import Session as Sess
        with engine.begin() as conn:  # ensure connectivity
            pass
        db: Sess = next(get_session())  # manual acquisition
        try:
            jid = item.get('job_id')
            if jid:
                logger.info("Dequeued job %s, starting ingestion", jid)
                try:
                    ingestor.run_job(db, jid)
                    logger.info("Job %s finished", jid)
                except Exception:
                    logger.exception("Error while running job %s", jid)
        finally:
            db.close()
    local_queue.start(handler)

@app.on_event("shutdown")
async def shutdown():
    local_queue.stop()

app.include_router(health.router)
app.include_router(jobs.router)
app.include_router(videos.router)
app.include_router(knowledge_bases.router)
app.include_router(files.router)
app.include_router(transcript_check.router)
app.include_router(yt_playlist.router)
app.include_router(llm.router)
app.include_router(content.router)
app.include_router(marketer.router)
# Also include an alias router for proxies that strip the /api prefix
app.include_router(marketer.alt_router)
# app.include_router(curator.router)  # Temporarily disabled - being refactored to yt_playlist

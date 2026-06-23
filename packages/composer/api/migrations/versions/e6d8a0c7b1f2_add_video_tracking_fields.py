"""Add video tracking fields.

Adds:
- videos.processing_status
- videos.failure_reason
- videos.whisper_source

These fields are required by API queries (e.g. GET /videos) and were previously
only available via an ad-hoc SQL script.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "e6d8a0c7b1f2"
down_revision = "c1d2e3f4a5b6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Keep it idempotent across dev/prod drift (e.g., emergency hotfixes applied manually).
    op.execute(
        "ALTER TABLE videos ADD COLUMN IF NOT EXISTS processing_status VARCHAR(32)"
    )
    op.execute(
        "ALTER TABLE videos ADD COLUMN IF NOT EXISTS failure_reason VARCHAR(128)"
    )
    op.execute(
        "ALTER TABLE videos ADD COLUMN IF NOT EXISTS whisper_source VARCHAR(32)"
    )

    # Keep it idempotent across dev/prod drift.
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_videos_processing_status ON videos (processing_status)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_videos_processing_status")
    op.execute("ALTER TABLE videos DROP COLUMN IF EXISTS whisper_source")
    op.execute("ALTER TABLE videos DROP COLUMN IF EXISTS failure_reason")
    op.execute("ALTER TABLE videos DROP COLUMN IF EXISTS processing_status")

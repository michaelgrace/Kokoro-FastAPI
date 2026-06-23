"""Add rate_limits and admin_queue tables (prod parity).

Production can lag behind dev when the Postgres volume persists across image
deployments. This migration is intentionally safe/idempotent: it creates the
missing tables and indexes only when absent.

It also normalizes `videos` tracking column types when they were hotfixed as
TEXT in production.
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "f3a9c2d1e7b4"
down_revision = "b7c9f3a1d2e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_tables = set(inspector.get_table_names(schema="public"))

    if "rate_limits" not in existing_tables:
        op.create_table(
            "rate_limits",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=255), nullable=True),
            sa.Column("resource_type", sa.String(length=50), nullable=False),
            sa.Column("resource_key", sa.String(length=255), nullable=True),
            sa.Column("count", sa.Integer(), nullable=False),
            sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
            sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
            sa.Column("window_type", sa.String(length=20), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )

    if "admin_queue" not in existing_tables:
        op.create_table(
            "admin_queue",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("user_id", sa.String(length=255), nullable=False),
            sa.Column("request_type", sa.String(length=50), nullable=False),
            sa.Column("request_url", sa.Text(), nullable=False),
            sa.Column("request_params", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False),
            sa.Column("priority", sa.Integer(), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("job_id", sa.String(length=36), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["job_id"], ["jobs.id"]),
            sa.PrimaryKeyConstraint("id"),
        )

    # Indexes (safe to re-run)
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_rate_limits_user ON rate_limits (user_id, resource_type, window_start)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_rate_limits_global ON rate_limits (resource_type, resource_key, window_start)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_admin_queue_status ON admin_queue (status, created_at)"
    )

    # Normalize hotfixed TEXT columns in `videos` to match dev schema when safe.
    # This MUST NOT block startup, so we only alter if existing values fit.
    op.execute(
        """
DO $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema='public' AND table_name='videos' AND column_name='processing_status' AND data_type='text'
  ) THEN
    IF (SELECT COALESCE(MAX(length(processing_status)), 0) FROM videos) <= 32 THEN
      ALTER TABLE videos ALTER COLUMN processing_status TYPE varchar(32);
    END IF;
  END IF;

  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema='public' AND table_name='videos' AND column_name='whisper_source' AND data_type='text'
  ) THEN
    IF (SELECT COALESCE(MAX(length(whisper_source)), 0) FROM videos) <= 32 THEN
      ALTER TABLE videos ALTER COLUMN whisper_source TYPE varchar(32);
    END IF;
  END IF;

  IF EXISTS (
    SELECT 1 FROM information_schema.columns
    WHERE table_schema='public' AND table_name='videos' AND column_name='failure_reason' AND data_type='text'
  ) THEN
    IF (SELECT COALESCE(MAX(length(failure_reason)), 0) FROM videos) <= 128 THEN
      ALTER TABLE videos ALTER COLUMN failure_reason TYPE varchar(128);
    END IF;
  END IF;
END $$;
"""
    )


def downgrade() -> None:
    # Keep downgrades safe in drifted environments.
    op.execute("DROP INDEX IF EXISTS ix_admin_queue_status")
    op.execute("DROP INDEX IF EXISTS ix_rate_limits_global")
    op.execute("DROP INDEX IF EXISTS ix_rate_limits_user")

    op.execute("DROP TABLE IF EXISTS admin_queue")
    op.execute("DROP TABLE IF EXISTS rate_limits")

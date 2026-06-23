"""User isolation: make created_by NOT NULL on knowledge_bases and content_items.

Revision ID: d4c1a9f2e8b5
Revises: f3a9c2d1e7b4
Create Date: 2026-04-22

Background
----------
Before multi-tenant support, created_by was nullable on both knowledge_bases and
content_items.  The rls-enable-composer.sql script was run as a one-off on VPS
(Jan 14, 2026) and manually on local dev (Apr 22, 2026) to enforce user isolation.
This migration tracks that change so every environment reaches parity via
`alembic upgrade head` with no manual intervention.

Idempotency
-----------
- The data backfill uses WHERE created_by IS NULL (no-op if already filled).
- ALTER COLUMN SET NOT NULL is a no-op in PostgreSQL if already NOT NULL.
- CREATE INDEX uses IF NOT EXISTS (no-op if already present).
- Downgrade drops the NOT NULL constraint and indexes (reversible).

Admin user UUID
---------------
The UUID below belongs to the "recursively11" admin user who owns all pre-isolation
data.  On a fresh database with no rows this UPDATE is a harmless no-op.
"""

from __future__ import annotations

from alembic import op

ADMIN_USER_ID = "a0f0cc52-60f0-41c9-8949-b5a88f4ee286"

revision = "d4c1a9f2e8b5"
down_revision = "f3a9c2d1e7b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Backfill any remaining NULLs so NOT NULL constraint can be applied.
    op.execute(
        f"UPDATE knowledge_bases SET created_by = '{ADMIN_USER_ID}' WHERE created_by IS NULL"
    )
    op.execute(
        f"UPDATE content_items SET created_by = '{ADMIN_USER_ID}' WHERE created_by IS NULL"
    )

    # 2. Enforce NOT NULL (no-op if already applied).
    op.alter_column("knowledge_bases", "created_by", nullable=False)
    op.alter_column("content_items", "created_by", nullable=False)

    # 3. Add indexes for user-scoped queries (IF NOT EXISTS = safe on already-migrated DBs).
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_knowledge_bases_created_by ON knowledge_bases(created_by)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_content_items_created_by ON content_items(created_by)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_content_items_created_by")
    op.execute("DROP INDEX IF EXISTS ix_knowledge_bases_created_by")
    op.alter_column("content_items", "created_by", nullable=True)
    op.alter_column("knowledge_bases", "created_by", nullable=True)

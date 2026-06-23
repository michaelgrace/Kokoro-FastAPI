"""Add videos.duration_seconds

Production was missing the `videos.duration_seconds` column, causing `/videos` to 500
when SQLAlchemy selected the column.

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "b7c9f3a1d2e4"
down_revision = "e6d8a0c7b1f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE videos ADD COLUMN IF NOT EXISTS duration_seconds INTEGER"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE videos DROP COLUMN IF EXISTS duration_seconds"
    )

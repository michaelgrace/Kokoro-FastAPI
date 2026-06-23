"""add channel name

Revision ID: 0005_add_channel_name
Revises: 0004_add_cost_tracking
Create Date: 2025-10-03 23:30:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0005_add_channel_name'
down_revision = '0004_add_cost_tracking'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('videos', sa.Column('channel_name', sa.String(length=256), nullable=True))


def downgrade() -> None:
    op.drop_column('videos', 'channel_name')

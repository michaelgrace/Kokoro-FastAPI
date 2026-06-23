"""add cost tracking fields

Revision ID: 0004_add_cost_tracking
Revises: 0003_add_processing_metadata
Create Date: 2025-10-03

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0004_add_cost_tracking'
down_revision = '0003_add_processing_metadata'
branch_labels = None
depends_on = None


def upgrade():
    # Add cost tracking columns
    op.add_column('videos', sa.Column('estimated_tokens', sa.Integer(), nullable=True))
    op.add_column('videos', sa.Column('estimated_cost_usd', sa.Float(), nullable=True))
    op.add_column('videos', sa.Column('actual_tokens_used', sa.Integer(), nullable=True))


def downgrade():
    op.drop_column('videos', 'actual_tokens_used')
    op.drop_column('videos', 'estimated_cost_usd')
    op.drop_column('videos', 'estimated_tokens')

"""add srt fields and job_subtype

Revision ID: 0002_add_srt_fields
Revises: 0001_initial
Create Date: 2025-09-29 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0002_add_srt_fields'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('videos', sa.Column('srt_path', sa.Text(), nullable=True))
    op.add_column('videos', sa.Column('srt_kind', sa.String(length=32), nullable=True))
    op.add_column('videos', sa.Column('srt_generated', sa.Boolean(), nullable=False, server_default=sa.text('false')))
    op.add_column('jobs', sa.Column('job_subtype', sa.String(length=32), nullable=True))


def downgrade():
    op.drop_column('jobs', 'job_subtype')
    op.drop_column('videos', 'srt_generated')
    op.drop_column('videos', 'srt_kind')
    op.drop_column('videos', 'srt_path')

"""add processing metadata fields

Revision ID: 0003_add_processing_metadata
Revises: 0002_add_srt_fields
Create Date: 2025-10-03

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0003_add_processing_metadata'
down_revision = '0002_add_srt_fields'
branch_labels = None
depends_on = None


def upgrade():
    # Add new columns to videos table
    op.add_column('videos', sa.Column('source_format', sa.String(16), nullable=True))
    op.add_column('videos', sa.Column('had_punctuation', sa.Boolean(), nullable=True))
    op.add_column('videos', sa.Column('gpt_enhanced', sa.Boolean(), default=False, nullable=False, server_default='false'))
    op.add_column('videos', sa.Column('processing_time_ms', sa.Integer(), nullable=True))
    op.add_column('videos', sa.Column('format_priority', sa.Integer(), nullable=True))
    op.add_column('videos', sa.Column('duplicate_group', sa.String(64), nullable=True))
    
    # Add index for duplicate detection
    op.create_index('ix_videos_duplicate_group', 'videos', ['duplicate_group'])


def downgrade():
    op.drop_index('ix_videos_duplicate_group', table_name='videos')
    op.drop_column('videos', 'duplicate_group')
    op.drop_column('videos', 'format_priority')
    op.drop_column('videos', 'processing_time_ms')
    op.drop_column('videos', 'gpt_enhanced')
    op.drop_column('videos', 'had_punctuation')
    op.drop_column('videos', 'source_format')

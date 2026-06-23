from __future__ import annotations
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        'videos',
        sa.Column('video_id', sa.String(length=32), primary_key=True),
        sa.Column('channel_id', sa.String(length=64), nullable=True, index=True),
        sa.Column('source_url', sa.Text(), nullable=False),
        sa.Column('playlist_id', sa.String(length=64), nullable=True),
        sa.Column('title', sa.Text(), nullable=True),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('manual_sub_available', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('auto_sub_available', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('selected_sub_kind', sa.Enum('manual', 'auto', 'whisper_future', name='subtitlekind'), nullable=True),
        sa.Column('transcript_hash', sa.String(length=64), nullable=True),
        sa.Column('transcript_text_clean', sa.Text(), nullable=True),
        sa.Column('transcript_text_enriched', sa.Text(), nullable=True),
        sa.Column('enrichment_enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('enrichment_version', sa.String(length=32), nullable=True),
        sa.Column('language', sa.String(length=16), nullable=False, server_default='en'),
        sa.Column('last_checked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('first_ingested_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_videos_channel_updated', 'videos', ['channel_id', 'updated_at'])
    op.create_index('ix_videos_transcript_hash', 'videos', ['transcript_hash'])

    op.create_table(
        'jobs',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('job_type', sa.Enum('video', 'playlist', 'channel', name='jobtype'), nullable=False),
        sa.Column('input_url', sa.Text(), nullable=False),
        sa.Column('status', sa.Enum('queued', 'running', 'success', 'error', 'partial', name='jobstatus'), nullable=False, server_default='queued'),
        sa.Column('requested_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('items_discovered', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('items_processed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('items_skipped', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('max_items', sa.Integer(), nullable=True),
        sa.Column('enrichment_enabled', sa.Boolean(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table('jobs')
    op.drop_index('ix_videos_transcript_hash', table_name='videos')
    op.drop_index('ix_videos_channel_updated', table_name='videos')
    op.drop_table('videos')
    op.execute('DROP TYPE IF EXISTS subtitlekind')
    op.execute('DROP TYPE IF EXISTS jobtype')
    op.execute('DROP TYPE IF EXISTS jobstatus')

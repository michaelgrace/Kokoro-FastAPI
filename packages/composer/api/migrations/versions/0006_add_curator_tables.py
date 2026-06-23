"""
Database migration: Add curator tables for playlist/channel video curation

Revision ID: 0006_add_curator_tables
Revises: ab67387d18b6
Create Date: 2025-11-15
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0006_add_curator_tables'
down_revision = '39350dcf878c'
branch_labels = None
depends_on = None


def upgrade():
    # Create curator_lists table
    op.create_table(
        'curator_lists',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('source_url', sa.String(length=255), nullable=False),
        sa.Column('source_type', sa.String(length=20), nullable=False),  # 'channel' or 'playlist'
        sa.Column('channel_id', sa.String(length=64), nullable=True),
        sa.Column('channel_name', sa.String(length=256), nullable=True),
        sa.Column('playlist_id', sa.String(length=64), nullable=True),
        sa.Column('playlist_name', sa.String(length=256), nullable=True),
        sa.Column('total_videos', sa.Integer(), nullable=True),
        sa.Column('last_refreshed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_curator_lists_source_url', 'curator_lists', ['source_url'])
    
    # Create curator_list_items table
    op.create_table(
        'curator_list_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('curator_list_id', sa.Integer(), nullable=False),
        sa.Column('video_id', sa.String(length=32), nullable=False),
        sa.Column('title', sa.Text(), nullable=True),
        sa.Column('duration_seconds', sa.Integer(), nullable=True),
        sa.Column('upload_date', sa.String(length=8), nullable=True),
        sa.Column('position_in_list', sa.Integer(), nullable=True),
        
        # Curation status
        sa.Column('already_downloaded', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('has_transcript', sa.Boolean(), nullable=True),  # NULL = not checked yet
        sa.Column('transcript_type', sa.String(length=20), nullable=True),  # 'manual', 'auto', 'none'
        sa.Column('user_selected', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('user_excluded', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        
        # Processing status
        sa.Column('queued_for_download', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('job_id', sa.String(length=64), nullable=True),  # Link to jobs table
        sa.Column('downloaded_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('error_message', sa.String(length=255), nullable=True),
        
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['curator_list_id'], ['curator_lists.id'], ondelete='CASCADE'),
        sa.UniqueConstraint('curator_list_id', 'video_id', name='uq_curator_list_video')
    )
    op.create_index('ix_curator_list_items_video_id', 'curator_list_items', ['video_id'])
    op.create_index('ix_curator_list_items_list_id', 'curator_list_items', ['curator_list_id'])
    op.create_index('ix_curator_list_items_user_selected', 'curator_list_items', ['user_selected'])
    
    # Create daily_quota table (track per-user download limits)
    op.create_table(
        'daily_download_quota',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.String(length=64), nullable=True),  # NULL = anonymous/default
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('videos_downloaded', sa.Integer(), server_default=sa.text('0'), nullable=False),
        sa.Column('quota_limit', sa.Integer(), server_default=sa.text('5'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'date', name='uq_user_date_quota')
    )
    op.create_index('ix_daily_quota_date', 'daily_download_quota', ['date'])


def downgrade():
    op.drop_index('ix_daily_quota_date', table_name='daily_download_quota')
    op.drop_table('daily_download_quota')
    
    op.drop_index('ix_curator_list_items_user_selected', table_name='curator_list_items')
    op.drop_index('ix_curator_list_items_list_id', table_name='curator_list_items')
    op.drop_index('ix_curator_list_items_video_id', table_name='curator_list_items')
    op.drop_table('curator_list_items')
    
    op.drop_index('ix_curator_lists_source_url', table_name='curator_lists')
    op.drop_table('curator_lists')

"""
Database migration: YouTube Playlist Curation System (V2 - FINAL)

Revision ID: 0007_yt_playlist_curation_v2
Revises: 0006_add_curator_tables
Create Date: 2025-11-15

Changes from V1:
- Rename curator_* → yt_playlist_* (avoid naming conflicts)
- Add queue_position for multi-day processing
- Add rejected_at/rejected_reason for soft delete
- Add is_new_upload flag for refresh detection
- Remove admin_settings table (use JSON config instead)
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0007_yt_playlist_curation_v2'
down_revision = '0006_add_curator_tables'
branch_labels = None
depends_on = None


def upgrade():
    # ========================================
    # 1. Rename tables
    # ========================================
    op.rename_table('curator_lists', 'yt_playlist_sources')
    op.rename_table('curator_list_items', 'yt_playlist_items')
    op.rename_table('daily_download_quota', 'yt_download_quota')
    
    # ========================================
    # 2. Update yt_playlist_sources
    # ========================================
    # Add KB link (VARCHAR to match knowledge_bases.id type)
    op.add_column('yt_playlist_sources', sa.Column('kb_id', sa.String(36), nullable=True))
    op.create_foreign_key(
        'fk_yt_playlist_sources_kb_id',
        'yt_playlist_sources',
        'knowledge_bases',
        ['kb_id'],
        ['id'],
        ondelete='CASCADE'
    )
    op.create_index('ix_yt_playlist_sources_kb_id', 'yt_playlist_sources', ['kb_id'])
    
    # Add auto-refresh config
    op.add_column('yt_playlist_sources', sa.Column('auto_refresh', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('yt_playlist_sources', sa.Column('refresh_interval_hours', sa.Integer(), server_default='168', nullable=False))
    
    # Add unique constraint on kb_id + source_url
    op.create_unique_constraint('uq_yt_playlist_kb_source', 'yt_playlist_sources', ['kb_id', 'source_url'])
    
    # ========================================
    # 3. Update yt_playlist_items
    # ========================================
    # Rename foreign key column
    op.alter_column('yt_playlist_items', 'curator_list_id', new_column_name='playlist_source_id')
    
    # Add status field (replaces multiple boolean flags)
    op.add_column('yt_playlist_items', sa.Column('status', sa.String(20), server_default='discovered', nullable=False))
    op.create_index('ix_yt_playlist_items_status', 'yt_playlist_items', ['status'])
    
    # Add in_kb flag (quick filter)
    op.add_column('yt_playlist_items', sa.Column('in_kb', sa.Boolean(), server_default='false', nullable=False))
    op.create_index('ix_yt_playlist_items_in_kb', 'yt_playlist_items', ['in_kb'])
    
    # Add link to videos table (video_id is VARCHAR primary key)
    op.add_column('yt_playlist_items', sa.Column('video_db_id', sa.String(32), nullable=True))
    op.create_foreign_key(
        'fk_yt_playlist_items_video_id',
        'yt_playlist_items',
        'videos',
        ['video_db_id'],
        ['video_id'],
        ondelete='SET NULL'
    )
    op.create_index('ix_yt_playlist_items_video_db_id', 'yt_playlist_items', ['video_db_id'])
    
    # Add transcript check timestamp
    op.add_column('yt_playlist_items', sa.Column('transcript_checked_at', sa.DateTime(timezone=True), nullable=True))
    
    # Add rejection tracking (soft delete)
    op.add_column('yt_playlist_items', sa.Column('rejected_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('yt_playlist_items', sa.Column('rejected_reason', sa.String(255), nullable=True))
    
    # Add new upload flag
    op.add_column('yt_playlist_items', sa.Column('is_new_upload', sa.Boolean(), server_default='false', nullable=False))
    op.create_index('ix_yt_playlist_items_is_new_upload', 'yt_playlist_items', ['is_new_upload'])
    
    # Add discovered_at timestamp
    op.add_column('yt_playlist_items', sa.Column('discovered_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    
    # Add updated_at timestamp
    op.add_column('yt_playlist_items', sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    
    # Add queue_position (for multi-day processing)
    op.add_column('yt_playlist_items', sa.Column('queue_position', sa.Integer(), nullable=True))
    op.create_index('ix_yt_playlist_items_queue_position', 'yt_playlist_items', ['queue_position'])
    
    # Add fail-fast transcript tracking
    op.add_column('yt_playlist_items', sa.Column('transcript_status', sa.String(20), server_default='pending', nullable=False))
    op.create_index('ix_yt_playlist_items_transcript_status', 'yt_playlist_items', ['transcript_status'])
    
    op.add_column('yt_playlist_items', sa.Column('transcript_attempt_failed', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('yt_playlist_items', sa.Column('video_download_fallback', sa.Boolean(), server_default='false', nullable=False))
    
    # Add queue status tracking
    op.add_column('yt_playlist_items', sa.Column('queue_status', sa.String(20), nullable=True))
    op.create_index('ix_yt_playlist_items_queue_status', 'yt_playlist_items', ['queue_status'])
    
    # Convert queued_for_download boolean to queued_at timestamp
    op.add_column('yt_playlist_items', sa.Column('queued_at', sa.DateTime(timezone=True), nullable=True))
    # Copy data: if queued_for_download=true, set queued_at=created_at
    op.execute("""
        UPDATE yt_playlist_items 
        SET queued_at = created_at 
        WHERE queued_for_download = true
    """)
    op.drop_column('yt_playlist_items', 'queued_for_download')
    
    # Migrate existing data to status field
    op.execute("""
        UPDATE yt_playlist_items 
        SET status = CASE
            WHEN already_downloaded THEN 'in_kb'
            WHEN queued_at IS NOT NULL THEN 'queued'
            WHEN user_excluded THEN 'rejected'
            ELSE 'discovered'
        END
    """)
    
    # Migrate already_downloaded to in_kb
    op.execute("""
        UPDATE yt_playlist_items 
        SET in_kb = already_downloaded
    """)
    
    # Drop old boolean flags (now replaced by status)
    op.drop_column('yt_playlist_items', 'already_downloaded')
    op.drop_column('yt_playlist_items', 'user_selected')
    op.drop_column('yt_playlist_items', 'user_excluded')
    
    # Update unique constraint
    op.drop_constraint('uq_curator_list_video', 'yt_playlist_items', type_='unique')
    op.create_unique_constraint('uq_yt_playlist_source_video', 'yt_playlist_items', ['playlist_source_id', 'video_id'])
    
    # ========================================
    # 4. Update yt_download_quota
    # ========================================
    # Add videos_queued column (separate from videos_downloaded)
    op.add_column('yt_download_quota', sa.Column('videos_queued', sa.Integer(), server_default='0', nullable=False))
    
    # Update unique constraint
    op.drop_constraint('uq_user_date_quota', 'yt_download_quota', type_='unique')
    op.create_unique_constraint('uq_yt_download_user_date', 'yt_download_quota', ['user_id', 'date'])


def downgrade():
    # Reverse all changes
    
    # yt_download_quota
    op.drop_constraint('uq_yt_download_user_date', 'yt_download_quota', type_='unique')
    op.create_unique_constraint('uq_user_date_quota', 'yt_download_quota', ['user_id', 'date'])
    op.drop_column('yt_download_quota', 'videos_queued')
    
    # yt_playlist_items
    op.add_column('yt_playlist_items', sa.Column('user_excluded', sa.Boolean(), server_default='false'))
    op.add_column('yt_playlist_items', sa.Column('user_selected', sa.Boolean(), server_default='false'))
    op.add_column('yt_playlist_items', sa.Column('already_downloaded', sa.Boolean(), server_default='false'))
    op.add_column('yt_playlist_items', sa.Column('queued_for_download', sa.Boolean(), server_default='false'))
    
    op.execute("""
        UPDATE yt_playlist_items 
        SET already_downloaded = (status = 'in_kb'),
            queued_for_download = (status = 'queued'),
            user_excluded = (status = 'rejected')
    """)
    
    op.drop_constraint('uq_yt_playlist_source_video', 'yt_playlist_items', type_='unique')
    op.create_unique_constraint('uq_curator_list_video', 'yt_playlist_items', ['playlist_source_id', 'video_id'])
    
    op.drop_index('ix_yt_playlist_items_queue_position', table_name='yt_playlist_items')
    op.drop_column('yt_playlist_items', 'queue_position')
    op.drop_index('ix_yt_playlist_items_queue_status', table_name='yt_playlist_items')
    op.drop_column('yt_playlist_items', 'queue_status')
    op.drop_column('yt_playlist_items', 'video_download_fallback')
    op.drop_column('yt_playlist_items', 'transcript_attempt_failed')
    op.drop_index('ix_yt_playlist_items_transcript_status', table_name='yt_playlist_items')
    op.drop_column('yt_playlist_items', 'transcript_status')
    op.drop_column('yt_playlist_items', 'updated_at')
    op.drop_column('yt_playlist_items', 'discovered_at')
    op.drop_index('ix_yt_playlist_items_is_new_upload', table_name='yt_playlist_items')
    op.drop_column('yt_playlist_items', 'is_new_upload')
    op.drop_column('yt_playlist_items', 'rejected_reason')
    op.drop_column('yt_playlist_items', 'rejected_at')
    op.drop_column('yt_playlist_items', 'transcript_checked_at')
    op.drop_index('ix_yt_playlist_items_video_db_id', table_name='yt_playlist_items')
    op.drop_constraint('fk_yt_playlist_items_video_id', 'yt_playlist_items', type_='foreignkey')
    op.drop_column('yt_playlist_items', 'video_db_id')
    op.drop_index('ix_yt_playlist_items_in_kb', table_name='yt_playlist_items')
    op.drop_column('yt_playlist_items', 'in_kb')
    op.drop_index('ix_yt_playlist_items_status', table_name='yt_playlist_items')
    op.drop_column('yt_playlist_items', 'status')
    op.drop_column('yt_playlist_items', 'queued_at')
    
    op.alter_column('yt_playlist_items', 'playlist_source_id', new_column_name='curator_list_id')
    
    # yt_playlist_sources
    op.drop_constraint('uq_yt_playlist_kb_source', 'yt_playlist_sources', type_='unique')
    op.drop_column('yt_playlist_sources', 'refresh_interval_hours')
    op.drop_column('yt_playlist_sources', 'auto_refresh')
    op.drop_index('ix_yt_playlist_sources_kb_id', table_name='yt_playlist_sources')
    op.drop_constraint('fk_yt_playlist_sources_kb_id', 'yt_playlist_sources', type_='foreignkey')
    op.drop_column('yt_playlist_sources', 'kb_id')
    
    # Rename tables back
    op.rename_table('yt_download_quota', 'daily_download_quota')
    op.rename_table('yt_playlist_items', 'curator_list_items')
    op.rename_table('yt_playlist_sources', 'curator_lists')

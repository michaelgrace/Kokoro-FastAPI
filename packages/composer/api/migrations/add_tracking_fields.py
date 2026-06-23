#!/usr/bin/env python3
"""
Migration: Add basic tracking fields to videos table

Adds:
- processing_status (success/failed/partial/skipped)
- failure_reason (details on failures)
- whisper_source (local_gpu/online_api/fallback)

Run: docker exec api-downloader python -m api.migrations.add_tracking_fields
"""

from sqlalchemy import text
from api.db import engine

def migrate():
    print("🔧 Adding tracking fields to videos table...")
    
    with engine.begin() as conn:
        # Add processing_status column
        conn.execute(text("""
            ALTER TABLE videos 
            ADD COLUMN IF NOT EXISTS processing_status VARCHAR(32);
        """))
        print("  ✅ Added processing_status column")
        
        # Add failure_reason column
        conn.execute(text("""
            ALTER TABLE videos 
            ADD COLUMN IF NOT EXISTS failure_reason VARCHAR(128);
        """))
        print("  ✅ Added failure_reason column")
        
        # Add whisper_source column
        conn.execute(text("""
            ALTER TABLE videos 
            ADD COLUMN IF NOT EXISTS whisper_source VARCHAR(32);
        """))
        print("  ✅ Added whisper_source column")
        
        # Create index on processing_status for admin queries
        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS ix_videos_processing_status 
            ON videos(processing_status);
        """))
        print("  ✅ Created index on processing_status")
        
        # Set existing videos to 'success' status (backward compatibility)
        result = conn.execute(text("""
            UPDATE videos 
            SET processing_status = 'success' 
            WHERE processing_status IS NULL;
        """))
        print(f"  ✅ Set {result.rowcount} existing videos to 'success' status")
    
    print("\n✅ Migration complete!")
    print("\nNew tracking capabilities:")
    print("  - Track processing success/failure per video")
    print("  - Capture failure reasons for debugging")
    print("  - Track Whisper source (local vs online)")
    print("\nNext steps:")
    print("  1. Restart api-downloader: docker compose restart api-yt-dlp")
    print("  2. Test with new video downloads")
    print("  3. Query failed videos: SELECT * FROM videos WHERE processing_status = 'failed';")

if __name__ == "__main__":
    migrate()

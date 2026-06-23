#!/usr/bin/env python3
"""
Migration: Add duration_seconds field to videos table

Adds:
- duration_seconds (integer) - Video duration from yt-dlp metadata

Run: docker exec api-downloader python -m api.migrations.add_duration_field
"""

from sqlalchemy import text
from api.db import engine

def migrate():
    print("🔧 Adding duration_seconds field to videos table...")
    
    with engine.begin() as conn:
        # Add duration_seconds column
        conn.execute(text("""
            ALTER TABLE videos 
            ADD COLUMN IF NOT EXISTS duration_seconds INTEGER;
        """))
        print("  ✅ Added duration_seconds column")
    
    print("\n✅ Migration complete!")
    print("\nNew capability:")
    print("  - Store video duration from yt-dlp (seconds)")
    print("  - Display as MM:SS in UI")
    print("\nNext steps:")
    print("  1. Restart api-downloader: docker compose restart api-yt-dlp")
    print("  2. Download new video → duration will be captured")
    print("  3. Query: SELECT video_id, title, duration_seconds FROM videos;")

if __name__ == "__main__":
    migrate()

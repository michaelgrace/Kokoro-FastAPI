"""
Migration script: Extract titles from existing content_items and update database.

Run from container:
    docker exec api-downloader python scripts/migrate_titles.py
"""
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from api.models import ContentItem
from datetime import datetime


def extract_title_from_content(content: str) -> str:
    """Extract title from LLM-generated content (matches backend logic)."""
    lines = content.split('\n')
    for line in lines:
        # Clean the line
        cleaned = line.strip().replace('**', '').replace('Title:', '').replace('TITLE:', '').strip()
        # Must be substantial (15-150 chars), not metadata
        if cleaned and len(cleaned) >= 15 and len(cleaned) <= 150:
            skip_words = ['speaker', 'duration', 'estimated', 'word count', 'tone:', 'framework:']
            if not any(skip in cleaned.lower() for skip in skip_words):
                return cleaned
    # Fallback: use first 100 chars of content
    return content[:100].replace('\n', ' ').strip() + '...'


def migrate_titles():
    """Migrate titles for all existing content_items."""
    # Connect to database
    DATABASE_URL = os.getenv(
        'DATABASE_URL',
        'postgresql+psycopg://postgres:postgres@db-yt-dlp:5432/subs'
    )
    
    engine = create_engine(DATABASE_URL)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # Get all content items with default titles
        items = session.query(ContentItem).filter(
            ContentItem.title.like('Generated Content -%')
        ).all()
        
        print(f"Found {len(items)} content items with default titles")
        
        updated_count = 0
        for item in items:
            if not item.content:
                print(f"⚠️  Skipping {item.id} - no content to extract from")
                continue
            
            # Extract title
            old_title = item.title
            new_title = extract_title_from_content(item.content)
            
            # Update if different
            if new_title != old_title:
                item.title = new_title
                item.updated_at = datetime.utcnow()
                updated_count += 1
                print(f"✅ Updated {item.id[:8]}...")
                print(f"   Old: {old_title}")
                print(f"   New: {new_title}")
        
        # Commit changes
        session.commit()
        print(f"\n✅ Migration complete! Updated {updated_count} of {len(items)} items")
        
    except Exception as e:
        session.rollback()
        print(f"❌ Error during migration: {e}")
        raise
    finally:
        session.close()


if __name__ == '__main__':
    migrate_titles()

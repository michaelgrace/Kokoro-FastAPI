#!/usr/bin/env python
"""
Database Migration: Add Rate Limiting Tables

Creates:
- rate_limits table (track per-user, per-URL, global limits)
- admin_queue table (queue admin requests that exceed limits)

Run: docker exec api-downloader python -m api.migrations.add_rate_limiting
"""

from api.db import engine
from api.models import Base

def migrate():
    print("🔧 Creating rate limiting tables...")
    
    # Create all tables (will skip existing ones)
    Base.metadata.create_all(engine)
    
    print("✅ Migration complete!")
    print("\nCreated tables:")
    print("  - rate_limits (per-user, per-URL, global tracking)")
    print("  - admin_queue (queued requests for admins)")
    print("\nRate limiting is now active with these limits:")
    print("  Per User: 5 queries/hour, 20 downloads/hour")
    print("  Per URL: 3 queries/hour, 10 queries/day")
    print("  Global: 200 enumerations/hour, 40 downloads/hour")

if __name__ == "__main__":
    migrate()

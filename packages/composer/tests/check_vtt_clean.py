#!/usr/bin/env python3
import requests
import re

# Get the video we just processed
r = requests.get('http://localhost:8000/videos/fNk_zzaMoSs')
v = r.json()

print("=" * 80)
print("VTT TAG CLEANING VERIFICATION")
print("=" * 80)

# Check first 2000 chars for VTT tags
text = v['transcript_text_clean']
tags = re.findall(r'<[^>]+>', text[:2000])

print(f"\nFirst 500 chars of transcript:")
print("-" * 80)
print(text[:500])
print("-" * 80)

print(f"\nVTT Tag Check (first 2000 chars):")
if tags:
    print(f"❌ Found {len(tags)} tags: {tags[:10]}")
else:
    print(f"✅ No VTT tags found - cleaning successful!")

print(f"\nQuality Metrics:")
print(f"  Had Punctuation: {v.get('had_punctuation')}")
print(f"  Source Format: {v.get('source_format')}")
print(f"  Transcript Length: {len(text)} chars")

print("=" * 80)

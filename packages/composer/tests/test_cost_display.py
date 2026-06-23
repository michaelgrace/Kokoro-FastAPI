#!/usr/bin/env python3
"""Quick test to display cost tracking for a processed video."""
import requests
import json

API_BASE = "http://localhost:58000"
video_id = "WnBJQ7hfDAw"

video = requests.get(f"{API_BASE}/videos/{video_id}").json()

print("\n📊 Video Information:")
print(json.dumps({
    'video_id': video['video_id'],
    'title': video['title'],
    'channel_name': video.get('channel_name', 'Unknown'),
    'channel_id': video['channel_id']
}, indent=2))

print("\n📊 Processing Metadata:")
print(f"   Format: {video['source_format'].upper()} (priority: {video['format_priority']})")
quality_status = "✅ Good" if video['had_punctuation'] else "⚠️  Poor"
print(f"   Quality: {quality_status}")
gpt_status = "🤖 GPT Enhanced" if video['gpt_enhanced'] else "📝 Original"
print(f"   Status: {gpt_status}")
print(f"   Processing Time: {video['processing_time_ms']}ms")
print(f"   Subtitle Kind: {video.get('selected_sub_kind', 'N/A')}")

if video.get('estimated_cost_usd'):
    print(f"\n💰 Cost Estimate:")
    print(f"   Estimated Tokens: {video['estimated_tokens']:,}")
    print(f"   Estimated Cost: ${video['estimated_cost_usd']:.6f}")
    if video.get('actual_tokens_used'):
        print(f"   Actual Tokens Used: {video['actual_tokens_used']:,}")
        actual_cost = (video['actual_tokens_used'] / video['estimated_tokens']) * video['estimated_cost_usd'] if video['estimated_tokens'] > 0 else 0
        print(f"   Actual Cost: ${actual_cost:.6f}")

if video.get('duplicate_group'):
    print(f"\n🔄 Duplicate Group: {video['duplicate_group']}")

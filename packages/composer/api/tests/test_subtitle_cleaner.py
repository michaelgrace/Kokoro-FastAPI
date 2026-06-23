from api.services.subtitle_cleaner import SubtitleCleaner

def test_clean_and_enrich_basic():
    raw = """1\n00:00:00,000 --> 00:00:01,000\nHello world\n2\n00:00:01,100 --> 00:00:02,000\nThis is a test.\n\n3\n00:00:02,100 --> 00:00:03,000\n[Music]\n"""
    cleaner = SubtitleCleaner(noise_tokens=["[Music]"])
    cleaned = cleaner.clean_srt(raw)
    assert 'Hello world' in cleaned
    assert '[Music]' not in cleaned
    enriched = cleaner.enrich(cleaned)
    assert 'Hello world' in enriched

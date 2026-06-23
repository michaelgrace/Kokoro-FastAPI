import re
from typing import List

TIMESTAMP_RE = re.compile(r"^\d{2}:\d{2}:\d{2}[,.]\d{3} --> ")
SRT_INDEX_RE = re.compile(r"^\d+\s*$")
WHITESPACE_RE = re.compile(r"\s+")
SENTENCE_END_RE = re.compile(r"([.!?])\s+")

class SubtitleCleaner:
    def __init__(self, noise_tokens: List[str] | None = None):
        self.noise_tokens = set(noise_tokens or [])

    def clean_srt(self, raw: str) -> str:
        lines = raw.splitlines()
        parts: List[str] = []
        for line in lines:
            if not line.strip():
                continue
            if SRT_INDEX_RE.match(line):
                continue
            if '-->' in line:
                continue
            text = line.strip()
            if text in self.noise_tokens:
                continue
            parts.append(text)
        merged = ' '.join(parts)
        
        # Clean up HTML entities and extra whitespace
        import html
        merged = html.unescape(merged)  # Convert &nbsp; → space, &amp; → &, etc.
        merged = WHITESPACE_RE.sub(' ', merged).strip()
        return merged

    def enrich(self, cleaned: str) -> str:
        # Basic heuristic enrichment: split on sentence end punctuation + space
        # Could be replaced with nltk or syntok for better segmentation
        sentences = re.split(r'(?<=[.!?])\s+', cleaned)
        sentences = [s.strip() for s in sentences if s.strip()]
        # Group sentences into paragraphs of reasonable length
        paras: List[str] = []
        current: List[str] = []
        char_limit = 600
        for s in sentences:
            tentative = ' '.join(current + [s])
            if len(tentative) > char_limit and current:
                paras.append(' '.join(current))
                current = [s]
            else:
                current.append(s)
        if current:
            paras.append(' '.join(current))
        return '\n\n'.join(paras)

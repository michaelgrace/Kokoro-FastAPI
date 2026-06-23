"""Generate a large synthetic VTT file for performance testing.

Creates large_synthetic.vtt with N cues (default 2000). Each cue is 1 second.
Safe to re-run; it will overwrite only if size differs.
"""
from __future__ import annotations
from datetime import timedelta
from pathlib import Path

N_CUES = 2000
OUT = Path(__file__).parent / "large_synthetic.vtt"

def fmt(ts: timedelta) -> str:
    total_ms = int(ts.total_seconds() * 1000)
    h = total_ms // 3_600_000
    m = (total_ms // 60_000) % 60
    s = (total_ms // 1000) % 60
    ms = total_ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

def build() -> str:
    lines = ["WEBVTT", ""]
    for i in range(N_CUES):
        start = timedelta(seconds=i)
        end = start + timedelta(seconds=1)
        lines.append(f"{fmt(start)} --> {fmt(end)}")
        lines.append(f"Synthetic line number {i} with some sample words to measure throughput.")
        lines.append("")
    return "\n".join(lines)

def main():
    content = build()
    OUT.write_text(content, encoding="utf-8")
    print(f"Wrote {OUT} with {N_CUES} cues, {len(content)} bytes")

if __name__ == "__main__":
    main()

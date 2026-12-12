"""Download the documents and video transcripts listed in data/.

Run from the project root:
    pip install youtube-transcript-api requests
    python scripts/fetch_sources.py

Documents that need a click (landing page, email form) are reported as MANUAL.
Each transcript is saved as data/videos/<video_id>.json: a list of
{"text", "start", "duration"} where start is seconds from the beginning.
"""
import json
import pathlib

import requests
from youtube_transcript_api import YouTubeTranscriptApi

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "data" / "docs"
VIDEOS = ROOT / "data" / "videos"
HEADERS = {"User-Agent": "Mozilla/5.0 (study-buddy fetch script)"}


def fetch_docs():
    for doc in json.loads((DOCS / "docs.json").read_text()):
        out = DOCS / doc["file"]
        if out.exists():
            print(f"SKIP    {out.name} (already there)")
            continue
        try:
            r = requests.get(doc["url"], headers=HEADERS, timeout=60)
            r.raise_for_status()
        except Exception as e:
            print(f"MANUAL  {out.name}: {e}  ->  open {doc['url']}")
            continue
        is_pdf = r.content[:4] == b"%PDF"
        if out.suffix == ".pdf" and not is_pdf:
            print(f"MANUAL  {out.name}: got a web page, not a PDF  ->  open {doc['url']}")
            continue
        out.write_bytes(r.content)
        print(f"OK      {out.name} ({len(r.content) // 1024} KB)")


def fetch_transcripts():
    api = YouTubeTranscriptApi()
    for v in json.loads((VIDEOS / "videos.json").read_text()):
        out = VIDEOS / f"{v['video_id']}.json"
        try:
            t = api.fetch(v["video_id"], languages=["en", "en-US", "en-GB"])
        except Exception as e:
            print(f"FAILED  {v['title']}: {type(e).__name__}")
            continue
        lines = t.to_raw_data()
        out.write_text(json.dumps(lines, indent=1))
        kind = "auto-generated" if t.is_generated else "human"
        last = lines[-1]["start"] if lines else 0
        print(f"OK      {v['title']}: {len(lines)} lines, {kind} captions, ends ~{int(last // 60)} min")


if __name__ == "__main__":
    fetch_docs()
    fetch_transcripts()

"""Build the public podcast site: RSS feeds, audio, covers and chapters for every released episode."""

from __future__ import annotations

import html
import json
import shutil
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

from rss_builder import FeedEpisodeItem, write_rss_feed

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "site"
BASE_URL = "https://rohin079.github.io/podcast-feeds"
AUDIO_URL = "https://github.com/rohin079/podcast-feeds/releases/download"
PAGES_LIMIT_BYTES = 1_000_000_000
# OP3 counts downloads and publishes them openly: https://op3.dev/terms
OP3_PREFIX = "https://op3.dev/e/"

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><style>body{{font:16px/1.5 system-ui,sans-serif;max-width:44rem;margin:2rem auto;padding:0 1rem;
background:#14161c;color:#eee}}a{{color:#f4b942}}img{{width:100%;max-width:16rem;border-radius:12px}}
audio{{width:100%}}summary{{cursor:pointer;color:#f4b942}}li{{margin:1rem 0}}ul{{list-style:none;padding:0}}</style></head><body>{body}</body></html>
"""


def fetch_audio(show: str, ep: dict, dest: Path) -> None:
    # Releases serve MP3s as application/octet-stream, so Pages re-serves them as audio/mpeg.
    with urllib.request.urlopen(f"{AUDIO_URL}/{show}/{ep['id']}.mp3", timeout=120) as r, dest.open("wb") as f:
        shutil.copyfileobj(r, f)
    if dest.stat().st_size != ep["bytes"]:
        raise SystemExit(f"{ep['id']}: downloaded {dest.stat().st_size} bytes, catalog says {ep['bytes']}")


def transcript_text(vtt: Path) -> str:
    """The spoken text of a WebVTT file, already HTML-escaped by the format."""
    cues = vtt.read_text(encoding="utf-8").split("\n\n")[1:]
    return "".join(f"<p>{c.strip().split(chr(10), 1)[1]}</p>" for c in cues if "-->" in c)


def build_show(catalog: dict) -> str:
    show, slug = catalog["show"], catalog["show"]["slug"]
    out = SITE / slug
    out.mkdir(parents=True)
    shutil.copyfile(ROOT / "art" / slug / "show.jpg", out / "cover.jpg")
    due = [e for e in catalog["episodes"] if e["publish_at"]]
    # The show GUID in the prefix lets OP3 tie downloads to the show.
    op3 = f"{OP3_PREFIX.rstrip('/')},pg={show['podcast_guid']}/"
    items, rows = [], []
    for ep in due:
        rid = ep["id"]
        fetch_audio(slug, ep, out / f"{rid}.mp3")
        shutil.copyfile(ROOT / "art" / slug / f"{rid}.jpg", out / f"{rid}.jpg")
        shutil.copyfile(ROOT / "chapters" / slug / f"{rid}.json", out / f"{rid}-chapters.json")
        shutil.copyfile(ROOT / "transcripts" / slug / f"{rid}.vtt", out / f"{rid}.vtt")
        items.append(FeedEpisodeItem(
            release_id=rid, guid=ep["guid"], episode_number=ep["number"], title=ep["title"],
            description=ep["description"], enclosure_url=f"{op3}{BASE_URL.removeprefix('https://')}/{slug}/{rid}.mp3",
            enclosure_length=ep["bytes"], duration_sec=ep["duration_sec"],
            pub_date=datetime.fromisoformat(ep["publish_at"]),
            chapters_url=f"{BASE_URL}/{slug}/{rid}-chapters.json", image_url=f"{BASE_URL}/{slug}/{rid}.jpg",
            transcript_url=f"{BASE_URL}/{slug}/{rid}.vtt",
        ))
        rows.append(f"<li id='{rid}'><strong>{f"{ep['number']}. " if ep['number'] else ''}{html.escape(ep['title'])}</strong>"
                    f"<br><audio controls preload=none src='{rid}.mp3'></audio>"
                    f"<details><summary>Read the transcript</summary>{transcript_text(out / f'{rid}.vtt')}"
                    f"<p><a href='{rid}.vtt'>Transcript file with timings</a></p></details></li>")
    _, errors = write_rss_feed({**show, "site_url": f"{BASE_URL}/{slug}/"}, items, out / "feed.xml",
                               feed_url=f"{BASE_URL}/{slug}/feed.xml", cover_url=f"{BASE_URL}/{slug}/cover.jpg")
    if errors:
        raise SystemExit(f"{slug}: invalid feed: {errors}")
    about = html.escape(show["show_description"]).replace("\n", "<br>")
    (out / "index.html").write_text(PAGE.format(title=html.escape(show["title"]), body=(
        f"<img src='cover.jpg' alt=''><h1>{html.escape(show['title'])}</h1><p>{about}</p>"
        f"<p><a href='feed.xml'>RSS feed</a></p><ul>{''.join(reversed(rows))}</ul>")), encoding="utf-8")
    print(f"{slug}: {len(due)} of {len(catalog['episodes'])} episodes live")
    return f"<li><a href='{slug}/'>{html.escape(show['title'])}</a><br>{html.escape(show['subtitle'])}</li>"


def main() -> int:
    shutil.rmtree(SITE, ignore_errors=True)
    links = [build_show(json.loads(p.read_text(encoding="utf-8"))) for p in sorted((ROOT / "catalog").glob("*.json"))]
    (SITE / "index.html").write_text(
        PAGE.format(title="Podcasts", body=f"<h1>Podcasts</h1><ul>{''.join(links)}</ul>"), encoding="utf-8")
    total = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file())
    print(f"Site size: {total / 1e6:.0f} MB")
    if total > PAGES_LIMIT_BYTES:
        raise SystemExit("Site is over the 1 GB GitHub Pages limit; move the audio to another host.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

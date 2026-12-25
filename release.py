"""Release waiting episodes whose YouTube video is now public, and report whether the site is out of date."""

from __future__ import annotations

import io
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent
BASE_URL = "https://rohin079.github.io/podcast-feeds"
OEMBED = "https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v="


def is_public(video_id: str) -> bool:
    try:
        with urllib.request.urlopen(OEMBED + video_id, timeout=30):
            return True
    except (urllib.error.URLError, TimeoutError) as exc:
        # YouTube answers 401 or 403 while a video is private or scheduled. The next run asks again.
        print(f"{video_id}: not public ({exc})")
        return False


def draw_cover(show: dict, episode: dict) -> bool:
    """Swap the stand-in show cover for the video's own thumbnail, which YouTube only serves once it is public."""
    from PIL import Image

    from cover_art import add_show_mark, fit_square

    url = f"https://i.ytimg.com/vi/{episode['youtube_id']}/maxresdefault.jpg"
    try:
        with urllib.request.urlopen(url, timeout=30) as r, Image.open(io.BytesIO(r.read())) as img:
            art = add_show_mark(fit_square(img.convert("RGB")), show["title"], show["accent"])
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"{episode['id']} keeps the show cover for now ({exc})")
        return False
    art.save(ROOT / "art" / show["slug"] / f"{episode['id']}.jpg", quality=90, optimize=True)
    del episode["cover_from_youtube"]
    return True


def release(catalog: dict, now: datetime, public: Callable[[str], bool] = is_public) -> list[str]:
    waiting = sorted((e for e in catalog["episodes"] if not e["publish_at"]), key=lambda e: e["number"] or 0)
    ready = [e for e in waiting if public(e["youtube_id"])]
    for i, e in enumerate(ready):
        # A second apart so apps keep episode order.
        e["publish_at"] = (now - timedelta(seconds=len(ready) - i)).replace(microsecond=0).isoformat()
    return [e["id"] for e in ready]


def site_is_behind(catalog: dict) -> bool:
    due = sum(bool(e["publish_at"]) for e in catalog["episodes"])
    with urllib.request.urlopen(f"{BASE_URL}/{catalog['show']['slug']}/feed.xml?check={due}", timeout=60) as r:
        return r.read().count(b"<item>") != due


def main() -> None:
    now = datetime.now(timezone.utc)
    build = False
    for path in sorted((ROOT / "catalog").glob("*.json")):
        catalog = json.loads(path.read_text(encoding="utf-8"))
        released = release(catalog, now)
        waiting = [e for e in catalog["episodes"] if e.get("cover_from_youtube") and e["publish_at"]]
        drawn = [e for e in waiting if draw_cover(catalog["show"], e)]
        if released or drawn:
            path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Released: {', '.join(released) or 'none'}")
        build = site_is_behind(catalog) or bool(drawn) or build
    print(f"build={str(build).lower()}")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"build={str(build).lower()}\n")


if __name__ == "__main__":
    main()

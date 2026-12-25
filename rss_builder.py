"""RSS 2.0 + iTunes + Podcasting 2.0 feed generator and validator."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import format_datetime, parsedate_to_datetime
from pathlib import Path
from typing import Any
from xml.dom import minidom


ITUNES_NS = "http://www.itunes.com/dtds/podcast-1.0.dtd"
PODCAST_NS = "https://podcastindex.org/namespace/1.0"
ATOM_NS = "http://www.w3.org/2005/Atom"


@dataclass(frozen=True)
class FeedEpisodeItem:
    release_id: str
    guid: str
    episode_number: int | None
    title: str
    description: str
    enclosure_url: str
    enclosure_length: int
    duration_sec: float
    pub_date: datetime
    chapters_url: str | None = None
    image_url: str | None = None
    transcript_url: str | None = None


def format_itunes_duration(seconds: float) -> str:
    total = max(1, int(round(seconds)))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def build_rss_xml(
    show_cfg: dict[str, Any],
    episodes: list[FeedEpisodeItem],
    feed_url: str,
    cover_url: str,
) -> str:
    """Build Apple Podcasts & Podcasting 2.0 compliant RSS 2.0 XML."""
    ET.register_namespace("itunes", ITUNES_NS)
    ET.register_namespace("podcast", PODCAST_NS)
    ET.register_namespace("atom", ATOM_NS)

    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = show_cfg["title"]
    ET.SubElement(channel, "link").text = show_cfg.get("site_url", "https://creators.spotify.com/")
    ET.SubElement(channel, "language").text = show_cfg.get("language", "en-us")
    ET.SubElement(channel, "description").text = show_cfg["show_description"]
    ET.SubElement(channel, "generator").text = "podcast-feeds-studio/0.1.0"
    ET.SubElement(channel, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))

    ET.SubElement(
        channel,
        f"{{{ATOM_NS}}}link",
        {"href": feed_url, "rel": "self", "type": "application/rss+xml"},
    )

    ET.SubElement(channel, f"{{{ITUNES_NS}}}author").text = show_cfg["author"]
    ET.SubElement(channel, f"{{{ITUNES_NS}}}subtitle").text = show_cfg["subtitle"]
    ET.SubElement(channel, f"{{{ITUNES_NS}}}type").text = show_cfg.get("podcast_type", "episodic")
    ET.SubElement(channel, f"{{{ITUNES_NS}}}explicit").text = "true" if show_cfg.get("explicit") else "false"
    ET.SubElement(channel, f"{{{ITUNES_NS}}}image", {"href": cover_url})

    owner = ET.SubElement(channel, f"{{{ITUNES_NS}}}owner")
    ET.SubElement(owner, f"{{{ITUNES_NS}}}name").text = show_cfg.get("owner_name", show_cfg["author"])
    if show_cfg.get("owner_email"):
        ET.SubElement(owner, f"{{{ITUNES_NS}}}email").text = show_cfg["owner_email"]

    cat = ET.SubElement(channel, f"{{{ITUNES_NS}}}category", {"text": show_cfg["itunes_category"]})
    if show_cfg.get("itunes_subcategory"):
        ET.SubElement(cat, f"{{{ITUNES_NS}}}category", {"text": show_cfg["itunes_subcategory"]})

    if show_cfg.get("podcast_guid"):
        ET.SubElement(channel, f"{{{PODCAST_NS}}}guid").text = show_cfg["podcast_guid"]

    # Podcasting 2.0 machine-readable AI disclosure tag
    ai_tag = ET.SubElement(channel, f"{{{PODCAST_NS}}}txt", {"purpose": "ai-content"})
    ai_tag.text = "true"

    for ep in sorted(episodes, key=lambda e: e.pub_date, reverse=True):
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = ep.title
        ET.SubElement(item, "description").text = ep.description
        ET.SubElement(item, "guid", {"isPermaLink": "false"}).text = ep.guid
        ET.SubElement(item, "pubDate").text = format_datetime(ep.pub_date.astimezone(timezone.utc))
        ET.SubElement(
            item,
            "enclosure",
            {
                "url": ep.enclosure_url,
                "length": str(ep.enclosure_length),
                "type": "audio/mpeg",
            },
        )
        ET.SubElement(item, f"{{{ITUNES_NS}}}title").text = ep.title
        if ep.episode_number is not None:
            ET.SubElement(item, f"{{{ITUNES_NS}}}episode").text = str(ep.episode_number)
        ET.SubElement(item, f"{{{ITUNES_NS}}}episodeType").text = "full"
        ET.SubElement(item, f"{{{ITUNES_NS}}}duration").text = format_itunes_duration(ep.duration_sec)
        ET.SubElement(item, f"{{{ITUNES_NS}}}explicit").text = "true" if show_cfg.get("explicit") else "false"
        if ep.image_url:
            ET.SubElement(item, f"{{{ITUNES_NS}}}image", {"href": ep.image_url})
        if ep.chapters_url:
            ET.SubElement(
                item,
                f"{{{PODCAST_NS}}}chapters",
                {"url": ep.chapters_url, "type": "application/json+chapters"},
            )
        if ep.transcript_url:
            ET.SubElement(item, f"{{{PODCAST_NS}}}transcript", {"url": ep.transcript_url, "type": "text/vtt"})
        ep_ai = ET.SubElement(item, f"{{{PODCAST_NS}}}txt", {"purpose": "ai-content"})
        ep_ai.text = "true"

    raw = ET.tostring(rss, encoding="utf-8", xml_declaration=True)
    pretty = minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8")
    return pretty.decode("utf-8")


def validate_rss_xml(xml_text: str) -> list[str]:
    """Validate Apple Podcasts & AI disclosure requirements; returns list of errors (empty = valid)."""
    errors: list[str] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        return [f"XML parse error: {exc}"]

    if root.tag != "rss" or root.attrib.get("version") != "2.0":
        errors.append("Root element must be <rss version=\"2.0\">.")

    channel = root.find("channel")
    if channel is None:
        return errors + ["Missing <channel> element."]

    for tag in ("title", "description", "language"):
        el = channel.find(tag)
        if el is None or not (el.text or "").strip():
            errors.append(f"Channel missing required <{tag}>.")

    ch_desc = (channel.findtext("description") or "").lower()
    if "ai" not in ch_desc:
        errors.append("Channel description must clearly disclose AI-generated stories/narration.")

    ch_ai = channel.find(f"{{{PODCAST_NS}}}txt[@purpose='ai-content']")
    if ch_ai is None or (ch_ai.text or "").strip().lower() != "true":
        errors.append("Channel missing <podcast:txt purpose=\"ai-content\">true</podcast:txt>.")

    seen_guids: set[str] = set()
    seen_enclosures: set[str] = set()
    for idx, item in enumerate(channel.findall("item"), start=1):
        guid = (item.findtext("guid") or "").strip()
        if not guid:
            errors.append(f"Item #{idx} missing <guid>.")
        elif guid in seen_guids:
            errors.append(f"Duplicate <guid>: {guid}")
        seen_guids.add(guid)

        enc = item.find("enclosure")
        if enc is None:
            errors.append(f"Item #{idx} missing <enclosure>.")
        else:
            url = enc.attrib.get("url", "")
            length = enc.attrib.get("length", "")
            mime = enc.attrib.get("type", "")
            if not url or not length.isdigit() or int(length) <= 0 or mime != "audio/mpeg":
                errors.append(f"Item #{idx} has invalid <enclosure> attributes.")
            if url in seen_enclosures:
                errors.append(f"Duplicate enclosure URL: {url}")
            seen_enclosures.add(url)
            if not url.isascii():
                errors.append(f"Item #{idx} enclosure URL contains non-ASCII characters: {url}")

        pub = (item.findtext("pubDate") or "").strip()
        try:
            parsedate_to_datetime(pub)
        except Exception:
            errors.append(f"Item #{idx} has invalid RFC 2822 <pubDate>: {pub!r}")

        desc = (item.findtext("description") or "").lower()
        if "ai" not in desc:
            errors.append(f"Item #{idx} description must clearly disclose AI-generated story/narration.")

    return errors


def write_rss_feed(
    show_cfg: dict[str, Any],
    episodes: list[FeedEpisodeItem],
    output_xml: Path,
    feed_url: str,
    cover_url: str,
) -> tuple[Path, list[str]]:
    xml_text = build_rss_xml(show_cfg, episodes, feed_url=feed_url, cover_url=cover_url)
    errors = validate_rss_xml(xml_text)
    output_xml.parent.mkdir(parents=True, exist_ok=True)
    output_xml.write_text(xml_text, encoding="utf-8")
    return output_xml, errors

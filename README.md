# Podcast feeds

Public RSS feeds for two podcasts. Stories and narration are AI-generated.

- 2AM Wealth: https://rohin079.github.io/podcast-feeds/2am-wealth/feed.xml
- One Small Impossible: https://rohin079.github.io/podcast-feeds/one-small-impossible/feed.xml

How an episode gets here, with no manual steps:

1. `.github/workflows/new-episodes.yml` finds a new YouTube episode, builds the podcast version with code from a private
   repo, stores the MP3 on this repo's Releases and adds the episode to `catalog/` with no `publish_at`.
2. `.github/workflows/publish.yml` runs `release.py`, which releases the episode once its video is public on YouTube, then
   `build_site.py`, which deploys the feeds to GitHub Pages.

`transcripts/` holds a timed WebVTT file for each episode.

Downloads are counted by [OP3](https://op3.dev/), which redirects to the audio file and publishes the counts openly.

Run locally: `python3 build_site.py`, then `python3 -m http.server -d site 8765`.
Episode files, the catalog, `rss_builder.py` and `cover_art.py` are written by the pipeline; don't edit them by hand.

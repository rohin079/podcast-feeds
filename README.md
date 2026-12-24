# Podcast feeds

Public RSS feeds for two podcasts. Stories and narration are AI-generated.

- 2AM Wealth: https://rohin079.github.io/podcast-feeds/2am-wealth/feed.xml
- One Small Impossible: https://rohin079.github.io/podcast-feeds/one-small-impossible/feed.xml

`catalog/` lists every episode, and `transcripts/` holds a timed WebVTT file for each. An episode with no
`publish_at` is waiting for its YouTube video. The GitHub Actions workflow (`.github/workflows/publish.yml`) runs
`release.py`, which releases it once that video is public, then `build_site.py`, which deploys the site to GitHub Pages. MP3s are stored on
this repo's Releases.

Downloads are counted by [OP3](https://op3.dev/), which redirects to the audio file and publishes the counts openly.

Run locally: `python3 build_site.py`, then `python3 -m http.server -d site 8765`.
Episode files and the catalog are written by a separate private production repo; don't edit them by hand.

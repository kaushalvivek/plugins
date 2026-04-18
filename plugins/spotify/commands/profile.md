---
description: Generate a magazine-style visual musical profile from your Spotify listening data
---

Generate a visual profile of the user's complete listening data as a single-file HTML artifact.

## Steps

1. Confirm setup is done — check that `~/.claude-spotify/token.json` exists. If not, tell the user to run `/spotify:setup` first and stop.

2. Gather data (this takes ~30 seconds for a library of a few thousand tracks):

   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/spotify/profile.py
   ```

   This pulls all liked tracks with timestamps, top artists/tracks across three time ranges, genres, decade spread, monthly activity, and the full artist tenure map.

3. Render the HTML:

   ```bash
   python3 ${CLAUDE_PLUGIN_ROOT}/skills/spotify/render.py
   ```

   Output lands at `~/.claude-spotify/profile-out/listening-life.html`.

4. Open it:

   ```bash
   open ~/.claude-spotify/profile-out/listening-life.html
   ```

5. Give the user the file path in case they want to save, move, or publish it.

## Notes

- The design is a magazine/zine aesthetic: warm cream background, Fraunces + EB Garamond typography, custom SVG visualizations. No external JS.
- No audio-feature data (valence/danceability/energy) — Spotify deprecated that endpoint for new apps. Tell the user if they ask.
- No total-minutes-per-artist — Spotify Web API doesn't expose playtime. Mention the Extended Streaming History dump if they want it.

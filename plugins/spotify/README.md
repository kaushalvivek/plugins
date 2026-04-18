# claude-spotify

A Claude Code plugin for Spotify. Control playback, query your listening
history, and generate a magazine-style visual profile of your musical taste —
from inside your terminal.

![Plugin version](https://img.shields.io/badge/plugin-0.1.0-1D2A3D?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-6B8E5A?style=flat-square)

## What you get

- **`/spotify:setup`** — guided one-time setup (creates dev app, captures creds, runs OAuth)
- **`/spotify:now-playing`** — what's playing right now
- **`/spotify:top [artists|tracks] [short|medium|long]`** — your top artists or tracks
- **`/spotify:profile`** — generate a magazine-style HTML visual profile of your library
- **The `spotify` skill** — Claude will invoke the API naturally when you ask things like _"pause the music"_, _"play my Discover Weekly"_, or _"who's my most-listened artist this year"_

## Install

From inside Claude Code:

```
/plugin marketplace add kaushalvivek/plugins
/plugin install spotify@kaushalvivek/plugins
```

Then run:

```
/spotify:setup
```

Claude walks you through creating a Spotify developer app and authorizing
access. Takes about two minutes.

## Requirements

- **Spotify Premium** — for playback control. Read-only features (top, recent, search, profile) work on any account.
- **A Spotify developer app** — the setup command creates one. Free, no waiting.
- **Python 3.9+** — ships with macOS and most Linux distros.

## How your credentials are handled

The plugin ships with **no credentials**. During setup, you create your own
Spotify developer app and paste the Client ID and Secret into
`~/.claude-spotify/.env` — a directory owned by you, with `chmod 600`. Tokens
land in `~/.claude-spotify/token.json` with the same permissions. Nothing leaves
your machine.

Override the location via the `CLAUDE_SPOTIFY_HOME` environment variable if you
want to park them somewhere else.

## The visual profile

`/spotify:profile` pulls:

- Every liked song in your library (with timestamps)
- Top 50 artists and tracks across three Spotify time ranges
- Genre weights, decade spread, monthly activity, artist tenure
- Recent plays

And renders a single-file HTML artifact with:

- Cream paper background, Fraunces + EB Garamond typography, film-grain texture
- Custom SVG timeline with your library's growth annotated
- Weighted typographic genre cloud
- Decade distribution
- Artist pantheon (circular portraits, grayscale-toned)
- Tenure chart — when each artist first and last earned a save
- Ranked tables, top tracks with album art, recent listens

No Chart.js, no React, no external JS. Portable single file.

## Known limitations

- **`/audio-features` is deprecated for new apps** (as of November 2024). If you
  want danceability / energy / valence / tempo data, you need either (a) a Spotify
  developer app created before that cutoff, or (b) the Extended Streaming History
  dump from [Spotify's Privacy Settings](https://www.spotify.com/account/privacy/).
- **Listening minutes by artist are not exposed** by the Web API. `/me/top/*`
  gives ranks, not play counts. Extended Streaming History is the only accurate
  source.
- Playback control **requires Spotify Premium** and an active device (desktop,
  mobile, or web player open somewhere).
- **Redirect URI must be exactly `http://127.0.0.1:8888/callback`** — Spotify
  rejects `localhost` for apps created after mid-2024.

## Scopes requested

- Playback: `user-read-playback-state`, `user-modify-playback-state`, `user-read-currently-playing`
- Listening data: `user-top-read`, `user-read-recently-played`
- Library: `user-library-read`, `user-library-modify`, `user-follow-read`, `user-follow-modify`
- Playlists: `playlist-read-private`, `playlist-read-collaborative`, `playlist-modify-private`, `playlist-modify-public`

## Uninstall

```
/plugin uninstall spotify
rm -rf ~/.claude-spotify
```

Also delete the app at https://developer.spotify.com/dashboard if you don't plan
to reuse it.

## License

MIT. See [LICENSE](./LICENSE).

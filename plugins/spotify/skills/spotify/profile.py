#!/usr/bin/env python3
"""Gather a rich musical profile snapshot from the Spotify Web API."""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from spotify import http_api, CONFIG_DIR, ensure_config_dir  # noqa: E402

OUT_DIR = CONFIG_DIR / "profile-out"


def log(msg: str) -> None:
    print(f"[profile] {msg}", file=sys.stderr, flush=True)


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i : i + n]


def pull_top(kind: str, time_range: str, limit: int = 50):
    return http_api("GET", f"/me/top/{kind}", params={"time_range": time_range, "limit": limit}).get("items", [])


def pull_all_liked():
    items = []
    offset = 0
    while True:
        data = http_api("GET", "/me/tracks", params={"limit": 50, "offset": offset})
        got = data.get("items") or []
        if not got:
            break
        items.extend(got)
        offset += len(got)
        if len(got) < 50:
            break
    return items


def pull_recent():
    return http_api("GET", "/me/player/recently-played", params={"limit": 50}).get("items", [])


def pull_followed():
    try:
        data = http_api("GET", "/me/following", params={"type": "artist", "limit": 1})
        return (data.get("artists") or {}).get("total")
    except SystemExit:
        return None


def pull_playlists_count():
    return http_api("GET", "/me/playlists", params={"limit": 1}).get("total")


def pull_saved_albums_count():
    return http_api("GET", "/me/albums", params={"limit": 1}).get("total")


def safe_mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else 0.0


def build_profile():
    ensure_config_dir()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    log("fetching user")
    user = http_api("GET", "/me")

    log("fetching top artists (3 ranges)")
    top_artists = {r: pull_top("artists", r) for r in ("short_term", "medium_term", "long_term")}

    log("fetching top tracks (3 ranges)")
    top_tracks = {r: pull_top("tracks", r) for r in ("short_term", "medium_term", "long_term")}

    log("fetching all liked tracks")
    liked = pull_all_liked()
    log(f"  {len(liked)} liked tracks")

    log("fetching recent plays")
    recent = pull_recent()

    log("fetching account summary counts")
    followed_artists = pull_followed()
    playlists_count = pull_playlists_count()
    saved_albums = pull_saved_albums_count()

    log("analyzing")

    genre_counter: Counter = Counter()
    for r in ("long_term", "medium_term", "short_term"):
        weight = {"long_term": 3, "medium_term": 2, "short_term": 1}[r]
        for i, a in enumerate(top_artists[r]):
            for g in a.get("genres") or []:
                genre_counter[g] += weight * max(1, (50 - i) // 10)

    decade_counter: Counter = Counter()
    year_counter: Counter = Counter()
    track_pop = []
    for it in liked:
        t = it.get("track") or {}
        album = t.get("album") or {}
        rd = album.get("release_date") or ""
        if len(rd) >= 4 and rd[:4].isdigit():
            y = int(rd[:4])
            year_counter[y] += 1
            decade_counter[(y // 10) * 10] += 1
        pop = t.get("popularity")
        if pop is not None:
            track_pop.append(pop)

    monthly: Counter = Counter()
    for it in liked:
        a = it.get("added_at") or ""
        if len(a) >= 7:
            monthly[a[:7]] += 1

    artist_counts: Counter = Counter()
    artist_first: dict[str, str] = {}
    artist_last: dict[str, str] = {}
    for it in liked:
        t = it.get("track") or {}
        added = it.get("added_at") or ""
        for a in t.get("artists") or []:
            name = a.get("name")
            if not name:
                continue
            artist_counts[name] += 1
            if name not in artist_first or added < artist_first[name]:
                artist_first[name] = added
            if name not in artist_last or added > artist_last[name]:
                artist_last[name] = added

    now = datetime.now(timezone.utc)
    earliest_overall = min((it.get("added_at") or "") for it in liked) if liked else ""
    library_age_years = 0.0
    if earliest_overall:
        try:
            earliest_dt = datetime.fromisoformat(earliest_overall.replace("Z", "+00:00"))
            library_age_years = (now - earliest_dt).days / 365.25
        except Exception:
            pass

    top_by_count = artist_counts.most_common(30)

    tenure = []
    for name, cnt in artist_counts.items():
        if cnt < 5:
            continue
        first = artist_first.get(name, "")
        last = artist_last.get(name, "")
        if first and last:
            try:
                f_dt = datetime.fromisoformat(first.replace("Z", "+00:00"))
                l_dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
                span_years = (l_dt - f_dt).days / 365.25
                still_active = (now - l_dt).days < 365
                tenure.append({
                    "name": name,
                    "count": cnt,
                    "first": first[:10],
                    "last": last[:10],
                    "span_years": round(span_years, 2),
                    "still_active": still_active,
                })
            except Exception:
                pass
    tenure.sort(key=lambda x: (-x["span_years"], -x["count"]))

    def short_artist(a):
        return {
            "name": a.get("name"),
            "genres": a.get("genres", []),
            "popularity": a.get("popularity"),
            "image": (a.get("images") or [{}])[0].get("url") if a.get("images") else None,
            "followers": (a.get("followers") or {}).get("total"),
            "uri": a.get("uri"),
        }

    def short_track(t):
        return {
            "name": t.get("name"),
            "artist": ", ".join(a["name"] for a in t.get("artists", [])),
            "album": (t.get("album") or {}).get("name"),
            "image": ((t.get("album") or {}).get("images") or [{}])[0].get("url") if (t.get("album") or {}).get("images") else None,
            "release_date": (t.get("album") or {}).get("release_date"),
            "popularity": t.get("popularity"),
            "uri": t.get("uri"),
            "duration_ms": t.get("duration_ms"),
        }

    data = {
        "generated_at": now.isoformat(),
        "user": {
            "display_name": user.get("display_name"),
            "country": user.get("country"),
            "image": (user.get("images") or [{}])[0].get("url") if user.get("images") else None,
        },
        "counts": {
            "liked_tracks": len(liked),
            "unique_artists_in_liked": len(artist_counts),
            "followed_artists": followed_artists,
            "playlists": playlists_count,
            "saved_albums": saved_albums,
            "library_age_years": round(library_age_years, 2),
            "earliest_liked": earliest_overall[:10] if earliest_overall else None,
        },
        "top_artists": {k: [short_artist(a) for a in v] for k, v in top_artists.items()},
        "top_tracks": {k: [short_track(t) for t in v] for k, v in top_tracks.items()},
        "genres_weighted": genre_counter.most_common(40),
        "decades": sorted(decade_counter.items()),
        "years": sorted(year_counter.items()),
        "monthly_added": sorted(monthly.items()),
        "artist_counts": top_by_count,
        "avg_popularity": safe_mean(track_pop),
        "tenure": tenure[:30],
        "recent_sample": [{
            "played_at": r.get("played_at"),
            "name": (r.get("track") or {}).get("name"),
            "artist": ", ".join(a["name"] for a in (r.get("track") or {}).get("artists", [])),
        } for r in recent[:25]],
    }

    out_path = OUT_DIR / "profile.json"
    out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    log(f"wrote {out_path}")
    return data


if __name__ == "__main__":
    build_profile()

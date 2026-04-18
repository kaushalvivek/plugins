#!/usr/bin/env python3
"""Spotify Web API client with OAuth auth, token refresh, and a CLI."""

from __future__ import annotations

import argparse
import base64
import http.server
import json
import os
import socketserver
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("CLAUDE_SPOTIFY_HOME") or (Path.home() / ".claude-spotify"))
ENV_PATH = CONFIG_DIR / ".env"
TOKEN_PATH = CONFIG_DIR / "token.json"

REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPES = " ".join([
    "user-read-playback-state",
    "user-modify-playback-state",
    "user-read-currently-playing",
    "user-top-read",
    "user-read-recently-played",
    "user-library-read",
    "user-library-modify",
    "user-follow-read",
    "user-follow-modify",
    "playlist-read-private",
    "playlist-read-collaborative",
    "playlist-modify-private",
    "playlist-modify-public",
])

API = "https://api.spotify.com/v1"
AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"


def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_env() -> dict:
    if not ENV_PATH.exists():
        die(f"Missing {ENV_PATH}. Run: spotify.py setup")
    env = {}
    for line in ENV_PATH.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        k, _, v = line.partition("=")
        env[k.strip()] = v.strip().strip('"').strip("'")
    for key in ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET"):
        if not env.get(key):
            die(f"{key} missing from {ENV_PATH}")
    return env


def die(msg: str, code: int = 1) -> None:
    print(msg, file=sys.stderr)
    sys.exit(code)


def http_post(url: str, data: dict, headers: dict | None = None) -> dict:
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers=headers or {}, method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        die(f"HTTP {e.code} on POST {url}: {e.read().decode()}")


def http_api(method: str, path: str, params: dict | None = None, body: dict | None = None) -> dict | None:
    token = get_access_token()
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as r:
            if r.status == 204 or not r.length:
                raw = r.read()
                if not raw:
                    return None
                return json.loads(raw)
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        payload = e.read().decode()
        die(f"HTTP {e.code} on {method} {path}: {payload}")


# ---------- OAuth ----------

class _CallbackHandler(http.server.BaseHTTPRequestHandler):
    code_holder: dict = {}

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        if "code" in qs:
            self.code_holder["code"] = qs["code"][0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h2>Spotify connected.</h2><p>You can close this window.</p>")
        elif "error" in qs:
            self.code_holder["error"] = qs["error"][0]
            self.send_response(400)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(f"<h2>Auth failed: {qs['error'][0]}</h2>".encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a, **k):
        pass


def cmd_auth(_args) -> None:
    env = load_env()
    params = {
        "client_id": env["SPOTIFY_CLIENT_ID"],
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "show_dialog": "true",
    }
    url = AUTH_URL + "?" + urllib.parse.urlencode(params)
    holder = _CallbackHandler.code_holder = {}

    class Server(socketserver.TCPServer):
        allow_reuse_address = True

    with Server(("127.0.0.1", 8888), _CallbackHandler) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        print(f"Opening browser for Spotify auth...\nIf it doesn't open: {url}")
        webbrowser.open(url)
        deadline = time.time() + 300
        while time.time() < deadline and "code" not in holder and "error" not in holder:
            time.sleep(0.25)
        httpd.shutdown()

    if "error" in holder:
        die(f"Auth error: {holder['error']}")
    if "code" not in holder:
        die("Timed out waiting for Spotify auth callback")

    basic = base64.b64encode(f"{env['SPOTIFY_CLIENT_ID']}:{env['SPOTIFY_CLIENT_SECRET']}".encode()).decode()
    tok = http_post(TOKEN_URL, {
        "grant_type": "authorization_code",
        "code": holder["code"],
        "redirect_uri": REDIRECT_URI,
    }, headers={"Authorization": f"Basic {basic}"})
    tok["expires_at"] = int(time.time()) + int(tok["expires_in"]) - 30
    ensure_config_dir()
    TOKEN_PATH.write_text(json.dumps(tok, indent=2))
    TOKEN_PATH.chmod(0o600)
    print(f"Saved tokens to {TOKEN_PATH}")


def get_access_token() -> str:
    if not TOKEN_PATH.exists():
        die("Not authenticated. Run: spotify.py auth  (or use /spotify:setup in Claude Code)")
    tok = json.loads(TOKEN_PATH.read_text())
    if tok.get("expires_at", 0) > int(time.time()):
        return tok["access_token"]
    env = load_env()
    basic = base64.b64encode(f"{env['SPOTIFY_CLIENT_ID']}:{env['SPOTIFY_CLIENT_SECRET']}".encode()).decode()
    refreshed = http_post(TOKEN_URL, {
        "grant_type": "refresh_token",
        "refresh_token": tok["refresh_token"],
    }, headers={"Authorization": f"Basic {basic}"})
    tok["access_token"] = refreshed["access_token"]
    tok["expires_at"] = int(time.time()) + int(refreshed["expires_in"]) - 30
    if "refresh_token" in refreshed:
        tok["refresh_token"] = refreshed["refresh_token"]
    TOKEN_PATH.write_text(json.dumps(tok, indent=2))
    return tok["access_token"]


# ---------- setup helper ----------

def cmd_setup(_args) -> None:
    ensure_config_dir()
    if ENV_PATH.exists():
        print(f"{ENV_PATH} already exists. Edit it directly if you need to change creds.")
        return
    template = (
        "# Spotify Web API credentials\n"
        "# Create an app at https://developer.spotify.com/dashboard\n"
        f"# Set the Redirect URI to: {REDIRECT_URI}\n"
        "SPOTIFY_CLIENT_ID=\n"
        "SPOTIFY_CLIENT_SECRET=\n"
    )
    ENV_PATH.write_text(template)
    ENV_PATH.chmod(0o600)
    print(f"Created {ENV_PATH}. Fill in CLIENT_ID and CLIENT_SECRET, then run: spotify.py auth")


# ---------- commands ----------

def out(data) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_status(_args) -> None:
    data = http_api("GET", "/me/player")
    if data is None:
        print(json.dumps({"playing": False, "reason": "no active device"}))
        return
    item = data.get("item") or {}
    out({
        "playing": data.get("is_playing"),
        "track": item.get("name"),
        "artist": ", ".join(a["name"] for a in item.get("artists", [])),
        "album": (item.get("album") or {}).get("name"),
        "uri": item.get("uri"),
        "progress_ms": data.get("progress_ms"),
        "duration_ms": item.get("duration_ms"),
        "device": (data.get("device") or {}).get("name"),
        "shuffle": data.get("shuffle_state"),
        "repeat": data.get("repeat_state"),
    })


def cmd_play(args) -> None:
    body = {}
    if args.uri:
        if args.uri.startswith("spotify:track:"):
            body["uris"] = [args.uri]
        else:
            body["context_uri"] = args.uri
    http_api("PUT", "/me/player/play", body=body or None)
    print("ok")


def cmd_pause(_args) -> None:
    http_api("PUT", "/me/player/pause")
    print("ok")


def cmd_next(_args) -> None:
    http_api("POST", "/me/player/next")
    print("ok")


def cmd_prev(_args) -> None:
    http_api("POST", "/me/player/previous")
    print("ok")


def cmd_queue(args) -> None:
    http_api("POST", "/me/player/queue", params={"uri": args.uri})
    print("ok")


def cmd_search(args) -> None:
    data = http_api("GET", "/search", params={
        "q": args.query,
        "type": args.type,
        "limit": args.limit,
    })
    key = args.type + "s"
    items = (data.get(key) or {}).get("items") or []
    result = []
    for it in items:
        entry = {"name": it.get("name"), "uri": it.get("uri")}
        if args.type == "track":
            entry["artist"] = ", ".join(a["name"] for a in it.get("artists", []))
            entry["album"] = (it.get("album") or {}).get("name")
        elif args.type == "album":
            entry["artist"] = ", ".join(a["name"] for a in it.get("artists", []))
        elif args.type == "artist":
            entry["genres"] = it.get("genres", [])
            entry["followers"] = (it.get("followers") or {}).get("total")
        elif args.type == "playlist":
            entry["owner"] = (it.get("owner") or {}).get("display_name")
            entry["tracks"] = (it.get("tracks") or {}).get("total")
        result.append(entry)
    out(result)


def cmd_top(args) -> None:
    data = http_api("GET", f"/me/top/{args.kind}", params={
        "time_range": args.range,
        "limit": args.limit,
    })
    items = data.get("items") or []
    result = []
    for i, it in enumerate(items, 1):
        if args.kind == "artists":
            result.append({
                "rank": i,
                "name": it.get("name"),
                "genres": it.get("genres", []),
                "popularity": it.get("popularity"),
                "followers": (it.get("followers") or {}).get("total"),
                "uri": it.get("uri"),
            })
        else:
            result.append({
                "rank": i,
                "name": it.get("name"),
                "artist": ", ".join(a["name"] for a in it.get("artists", [])),
                "album": (it.get("album") or {}).get("name"),
                "popularity": it.get("popularity"),
                "uri": it.get("uri"),
            })
    out(result)


def cmd_recent(args) -> None:
    data = http_api("GET", "/me/player/recently-played", params={"limit": args.limit})
    items = data.get("items") or []
    result = []
    for it in items:
        t = it.get("track") or {}
        result.append({
            "played_at": it.get("played_at"),
            "name": t.get("name"),
            "artist": ", ".join(a["name"] for a in t.get("artists", [])),
            "uri": t.get("uri"),
        })
    out(result)


def cmd_devices(_args) -> None:
    data = http_api("GET", "/me/player/devices")
    out(data.get("devices") or [])


def cmd_volume(args) -> None:
    http_api("PUT", "/me/player/volume", params={"volume_percent": args.level})
    print("ok")


def cmd_playlists(args) -> None:
    data = http_api("GET", "/me/playlists", params={"limit": args.limit})
    items = data.get("items") or []
    out([{
        "name": it.get("name"),
        "tracks": (it.get("tracks") or {}).get("total"),
        "owner": (it.get("owner") or {}).get("display_name"),
        "uri": it.get("uri"),
        "id": it.get("id"),
    } for it in items])


def cmd_liked(args) -> None:
    from collections import Counter
    counter: Counter = Counter()
    total = 0
    offset = 0
    while True:
        data = http_api("GET", "/me/tracks", params={"limit": 50, "offset": offset})
        items = data.get("items") or []
        if not items:
            break
        for it in items:
            t = it.get("track") or {}
            for a in t.get("artists", []):
                name = a.get("name")
                if name:
                    counter[name] += 1
        total += len(items)
        offset += len(items)
        if len(items) < 50:
            break
    ranked = counter.most_common(args.limit)
    result = [{"rank": i + 1, "artist": n, "liked_tracks": c} for i, (n, c) in enumerate(ranked)]
    out({"total_liked": total, "unique_artists": len(counter), "top": result})


def cmd_tenure(args) -> None:
    from datetime import datetime, timezone
    stats: dict[str, dict] = {}
    offset = 0
    while True:
        data = http_api("GET", "/me/tracks", params={"limit": 50, "offset": offset})
        items = data.get("items") or []
        if not items:
            break
        for it in items:
            added = it.get("added_at") or ""
            t = it.get("track") or {}
            for a in t.get("artists", []):
                name = a.get("name")
                if not name:
                    continue
                rec = stats.setdefault(name, {"earliest": added, "latest": added, "count": 0})
                if added < rec["earliest"]:
                    rec["earliest"] = added
                if added > rec["latest"]:
                    rec["latest"] = added
                rec["count"] += 1
        offset += len(items)
        if len(items) < 50:
            break
    filtered = [(n, s) for n, s in stats.items() if s["count"] >= args.min_tracks]
    filtered.sort(key=lambda x: x[1]["earliest"])
    now = datetime.now(timezone.utc)
    result = []
    for rank, (name, s) in enumerate(filtered[:args.limit], 1):
        earliest = datetime.fromisoformat(s["earliest"].replace("Z", "+00:00"))
        years = (now - earliest).days / 365.25
        result.append({
            "rank": rank,
            "artist": name,
            "first_liked": s["earliest"][:10],
            "years_in_library": round(years, 1),
            "liked_tracks": s["count"],
            "last_liked": s["latest"][:10],
        })
    out(result)


def cmd_raw(args) -> None:
    params = dict(p.split("=", 1) for p in args.params) if args.params else None
    body = json.loads(args.body) if args.body else None
    data = http_api(args.method.upper(), args.path, params=params, body=body)
    out(data)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Spotify Web API CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("setup").set_defaults(fn=cmd_setup)
    sub.add_parser("auth").set_defaults(fn=cmd_auth)
    sub.add_parser("status").set_defaults(fn=cmd_status)

    play = sub.add_parser("play")
    play.add_argument("uri", nargs="?")
    play.set_defaults(fn=cmd_play)

    sub.add_parser("pause").set_defaults(fn=cmd_pause)
    sub.add_parser("next").set_defaults(fn=cmd_next)
    sub.add_parser("prev").set_defaults(fn=cmd_prev)

    q = sub.add_parser("queue")
    q.add_argument("uri")
    q.set_defaults(fn=cmd_queue)

    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--type", choices=["track", "album", "artist", "playlist"], default="track")
    s.add_argument("--limit", type=int, default=10)
    s.set_defaults(fn=cmd_search)

    t = sub.add_parser("top", help="Top artists or tracks over a time range")
    t.add_argument("kind", choices=["artists", "tracks"])
    t.add_argument("--range", choices=["short_term", "medium_term", "long_term"], default="medium_term")
    t.add_argument("--limit", type=int, default=20)
    t.set_defaults(fn=cmd_top)

    r = sub.add_parser("recent")
    r.add_argument("--limit", type=int, default=20)
    r.set_defaults(fn=cmd_recent)

    sub.add_parser("devices").set_defaults(fn=cmd_devices)

    v = sub.add_parser("volume")
    v.add_argument("level", type=int)
    v.set_defaults(fn=cmd_volume)

    pl = sub.add_parser("playlists")
    pl.add_argument("--limit", type=int, default=50)
    pl.set_defaults(fn=cmd_playlists)

    lk = sub.add_parser("liked", help="Rank artists by # of tracks in Liked Songs")
    lk.add_argument("--limit", type=int, default=20)
    lk.set_defaults(fn=cmd_liked)

    tn = sub.add_parser("tenure", help="Rank artists by earliest Liked Songs add date")
    tn.add_argument("--limit", type=int, default=20)
    tn.add_argument("--min-tracks", type=int, default=3)
    tn.set_defaults(fn=cmd_tenure)

    raw = sub.add_parser("raw", help="Raw API call for anything not covered")
    raw.add_argument("method", choices=["GET", "POST", "PUT", "DELETE"])
    raw.add_argument("path")
    raw.add_argument("-p", "--params", action="append")
    raw.add_argument("-b", "--body")
    raw.set_defaults(fn=cmd_raw)

    return p


def main() -> None:
    args = build_parser().parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

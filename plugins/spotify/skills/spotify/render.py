#!/usr/bin/env python3
"""Render a visual musical profile from profile.json into a single HTML file."""

from __future__ import annotations

import html
import json
import sys as _sys
from datetime import datetime
from pathlib import Path

_sys.path.insert(0, str(Path(__file__).resolve().parent))
from spotify import CONFIG_DIR  # noqa: E402

OUT_DIR = CONFIG_DIR / "profile-out"
DATA = OUT_DIR / "profile.json"
OUT = OUT_DIR / "listening-life.html"


def esc(s):
    if s is None:
        return ""
    return html.escape(str(s))


def build():
    d = json.loads(DATA.read_text())

    name = d["user"]["display_name"] or "Anonymous"
    total = d["counts"]["liked_tracks"]
    unique_artists = d["counts"]["unique_artists_in_liked"]
    playlists = d["counts"]["playlists"]
    albums = d["counts"]["saved_albums"]
    years = d["counts"]["library_age_years"]
    earliest = d["counts"]["earliest_liked"]
    avg_pop = d["avg_popularity"]

    genres = d["genres_weighted"]
    decades = d["decades"]
    monthly = d["monthly_added"]
    artist_counts = d["artist_counts"]
    tenure = d["tenure"]
    top_artists_long = d["top_artists"]["long_term"]
    top_artists_med = d["top_artists"]["medium_term"]
    top_artists_short = d["top_artists"]["short_term"]
    top_tracks_long = d["top_tracks"]["long_term"]
    top_tracks_med = d["top_tracks"]["medium_term"]
    recent = d["recent_sample"]

    # ---- derived narrative bits ----
    first_month_count = next((c for m, c in monthly if m == "2020-03"), 0)
    steady_months = [c for m, c in monthly if m != "2020-03"]
    avg_steady = sum(steady_months) / max(1, len(steady_months))

    # decade split
    decade_total = sum(c for _, c in decades)
    decade_pct = {y: c / decade_total * 100 for y, c in decades}

    # obscurity
    obscure_note = (
        "populist" if avg_pop >= 55
        else "mainstream-adjacent" if avg_pop >= 45
        else "curious" if avg_pop >= 35
        else "off-grid"
    )

    # signature genres (simplify)
    rock_weight = sum(w for g, w in genres if "rock" in g)
    indian_weight = sum(w for g, w in genres if any(k in g for k in ("bollywood", "hindi", "desi", "sufi", "punjabi", "haryanvi", "tamil")))
    metal_weight = sum(w for g, w in genres if "metal" in g)
    indie_weight = sum(w for g, w in genres if "indie" in g)

    # ---- SVG builders ----

    def monthly_svg():
        data = monthly  # list of (YYYY-MM, count)
        w, h = 920, 200
        pad_l, pad_r, pad_t, pad_b = 40, 20, 20, 38
        inner_w = w - pad_l - pad_r
        inner_h = h - pad_t - pad_b
        n = len(data)
        if n == 0:
            return ""
        max_c = max(c for _, c in data)
        points = []
        for i, (m, c) in enumerate(data):
            x = pad_l + (i / max(1, n - 1)) * inner_w
            y = pad_t + inner_h - (c / max_c) * inner_h
            points.append((x, y, m, c))
        area = f"M{points[0][0]:.1f},{pad_t + inner_h:.1f} "
        for x, y, _, _ in points:
            area += f"L{x:.1f},{y:.1f} "
        area += f"L{points[-1][0]:.1f},{pad_t + inner_h:.1f} Z"
        line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in points)

        # year ticks
        year_marks = []
        last_year = None
        for x, y, m, c in points:
            yr = m[:4]
            if yr != last_year:
                year_marks.append((x, yr))
                last_year = yr
        ticks_html = "".join(
            f'<line x1="{x:.1f}" y1="{pad_t + inner_h}" x2="{x:.1f}" y2="{pad_t + inner_h + 4}" stroke="#1D2A3D" stroke-width="0.8"/>'
            f'<text x="{x:.1f}" y="{pad_t + inner_h + 18}" class="axis-tick">{yr}</text>'
            for x, yr in year_marks
        )
        # annotation for the spike
        spike = next(((x, y, m, c) for x, y, m, c in points if m == "2020-03"), None)
        ann = ""
        if spike:
            sx, sy, sm, sc = spike
            ann = (
                f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="3.5" fill="#C56049" stroke="#F4EFE2" stroke-width="1.5"/>'
                f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{sx+60:.1f}" y2="{sy-10:.1f}" stroke="#1D2A3D" stroke-width="0.7" stroke-dasharray="2 2"/>'
                f'<text x="{sx+64:.1f}" y="{sy-12:.1f}" class="ann-text">The Lockdown Import · 1,044 songs</text>'
            )
        return f'''
<svg viewBox="0 0 {w} {h}" class="timeline-svg" preserveAspectRatio="xMidYMid meet">
  <defs>
    <linearGradient id="tl-fill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#C56049" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#C56049" stop-opacity="0.02"/>
    </linearGradient>
  </defs>
  <path d="{area}" fill="url(#tl-fill)"/>
  <path d="{line}" fill="none" stroke="#1D2A3D" stroke-width="1.4" stroke-linejoin="round"/>
  <line x1="{pad_l}" y1="{pad_t + inner_h}" x2="{pad_l + inner_w}" y2="{pad_t + inner_h}" stroke="#1D2A3D" stroke-width="0.8"/>
  {ticks_html}
  {ann}
</svg>'''

    def decades_svg():
        items = [(y, c) for y, c in decades if y and y >= 1950]
        if not items:
            return ""
        w, h = 520, 48 + 34 * len(items)
        pad_l = 90
        max_c = max(c for _, c in items)
        bars = []
        for i, (y, c) in enumerate(items):
            yy = 48 + i * 34
            bw = (c / max_c) * (w - pad_l - 120)
            label = f"{y}s"
            bars.append(
                f'<text x="{pad_l - 12}" y="{yy + 6}" text-anchor="end" class="decade-label">{label}</text>'
                f'<rect x="{pad_l}" y="{yy - 10}" width="{bw:.1f}" height="20" fill="#1D2A3D"/>'
                f'<text x="{pad_l + bw + 8}" y="{yy + 6}" class="decade-count">{c:,}</text>'
            )
        return f'''
<svg viewBox="0 0 {w} {h}" class="decades-svg">
  <text x="{pad_l - 12}" y="28" text-anchor="end" class="decade-head">decade</text>
  <text x="{pad_l}" y="28" class="decade-head">liked tracks</text>
  {"".join(bars)}
</svg>'''

    def tenure_svg():
        items = tenure[:8]
        if not items:
            return ""
        w, h = 640, 60 + 34 * len(items)
        pad_l = 150
        # scale: 2020-03-22 to today
        start = datetime.fromisoformat("2020-03-22")
        end = datetime.now()
        span_days = (end - start).days

        def x_for(date_str):
            dt = datetime.fromisoformat(date_str)
            frac = (dt - start).days / span_days
            return pad_l + frac * (w - pad_l - 40)

        rows = []
        for i, t in enumerate(items):
            y = 60 + i * 34
            x1 = x_for(t["first"])
            x2 = x_for(t["last"])
            rows.append(
                f'<text x="{pad_l - 10}" y="{y + 6}" text-anchor="end" class="tenure-name">{esc(t["name"])}</text>'
                f'<line x1="{x1:.1f}" y1="{y}" x2="{x2:.1f}" y2="{y}" stroke="#1D2A3D" stroke-width="1.5" stroke-linecap="round"/>'
                f'<circle cx="{x1:.1f}" cy="{y}" r="3.5" fill="#C56049"/>'
                f'<circle cx="{x2:.1f}" cy="{y}" r="3" fill="#1D2A3D"/>'
                f'<text x="{x2+10:.1f}" y="{y + 4}" class="tenure-count">· {t["count"]} tracks</text>'
            )
        # year axis
        years_to_mark = [2020, 2021, 2022, 2023, 2024, 2025, 2026]
        axis = []
        for yr in years_to_mark:
            xdt = datetime(yr, 1, 1)
            if xdt < start: continue
            x = pad_l + ((xdt - start).days / span_days) * (w - pad_l - 40)
            axis.append(
                f'<line x1="{x:.1f}" y1="40" x2="{x:.1f}" y2="{h - 20}" stroke="#1D2A3D" stroke-width="0.3" stroke-dasharray="1 3"/>'
                f'<text x="{x:.1f}" y="32" class="axis-tick">{yr}</text>'
            )
        return f'''
<svg viewBox="0 0 {w} {h}" class="tenure-svg">
  {"".join(axis)}
  {"".join(rows)}
</svg>'''

    # Build genre cloud sizes
    max_g = max(w for _, w in genres[:30]) if genres else 1
    genre_items = []
    for g, w in genres[:30]:
        size = 0.85 + (w / max_g) * 1.75  # em
        weight = 400 + int((w / max_g) * 400)
        genre_items.append(f'<span class="genre-chip" style="font-size:{size:.2f}em;font-weight:{weight}">{esc(g)}</span>')

    def artist_card(a, rank=None):
        img = a.get("image") or ""
        name = esc(a.get("name"))
        genres_list = ", ".join(a.get("genres", [])[:2]) or ""
        pop = a.get("popularity") or 0
        img_tag = f'<img src="{esc(img)}" alt="{name}" loading="lazy"/>' if img else '<div class="no-img"></div>'
        rank_tag = f'<span class="rank">№ {rank:02d}</span>' if rank else ''
        return f'''
<div class="artist-card">
  <div class="artist-img">{img_tag}</div>
  <div class="artist-meta">
    {rank_tag}
    <div class="artist-name">{name}</div>
    <div class="artist-genres">{esc(genres_list)}</div>
    <div class="artist-pop">popularity {pop}</div>
  </div>
</div>'''

    def track_card(t, rank=None):
        img = t.get("image") or ""
        name = esc(t.get("name"))
        artist = esc(t.get("artist"))
        album = esc(t.get("album"))
        rd = (t.get("release_date") or "")[:4]
        img_tag = f'<img src="{esc(img)}" alt="{name}" loading="lazy"/>' if img else '<div class="no-img"></div>'
        rank_tag = f'<span class="rank">№ {rank:02d}</span>' if rank else ''
        return f'''
<div class="track-card">
  <div class="track-img">{img_tag}</div>
  <div class="track-meta">
    {rank_tag}
    <div class="track-name">{name}</div>
    <div class="track-artist">{artist} · <span class="year">{rd}</span></div>
    <div class="track-album">{album}</div>
  </div>
</div>'''

    # signature genre descriptors
    def pct(x, total):
        return round(100 * x / total) if total else 0

    genre_total = sum(w for _, w in genres) or 1

    # monthly summary for prose
    peak_months = sorted(monthly, key=lambda x: -x[1])[:3]
    peak_str = ", ".join(f"{m} ({c})" for m, c in peak_months)

    # pick an "outlier love": artist in top 20 with lowest popularity
    outlier = None
    for a in top_artists_med[:20]:
        pop = a.get("popularity") or 100
        if pop < 50 and (outlier is None or pop < (outlier.get("popularity") or 100)):
            outlier = a

    # decade prose
    deep_past = sum(c for y, c in decades if y and y < 2000)
    recent_era = sum(c for y, c in decades if y and y >= 2010)

    # generate HTML
    title = f"A Listening Life · {esc(name).title()} · {earliest} – {datetime.now().strftime('%Y-%m-%d')}"

    top_a_html = "".join(artist_card(a, i + 1) for i, a in enumerate(top_artists_long[:8]))
    short_a_html = "".join(artist_card(a, i + 1) for i, a in enumerate(top_artists_short[:6]))
    top_t_html = "".join(track_card(t, i + 1) for i, t in enumerate(top_tracks_long[:10]))
    recent_html = "".join(
        f'<li><span class="recent-time">{esc((r.get("played_at") or "")[:10])}</span> '
        f'<span class="recent-name">{esc(r.get("name"))}</span> '
        f'<span class="recent-artist">— {esc(r.get("artist"))}</span></li>'
        for r in recent[:20]
    )
    artist_table_rows = "".join(
        f'<tr><td class="rank-cell">{i+1:02d}</td><td>{esc(n)}</td><td class="num">{c}</td></tr>'
        for i, (n, c) in enumerate(artist_counts[:15])
    )

    outlier_block = ""
    if outlier:
        outlier_block = f'''
<section class="section outlier">
  <div class="label">Against The Algorithm</div>
  <h2>The one that doesn't belong on the charts.</h2>
  <p class="lead">
    <strong>{esc(outlier["name"])}</strong> has {outlier.get("followers") or 0:,} followers on Spotify.
    That's roughly the size of a small town. And yet they're on your top 20 list
    for the last six months — a signal that this taste isn't a copy of anyone else's.
  </p>
</section>'''

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,300;0,9..144,400;0,9..144,500;0,9..144,700;0,9..144,900;1,9..144,400;1,9..144,500&family=EB+Garamond:ital,wght@0,400;0,500;1,400&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root {{
  --paper: #F4EFE2;
  --paper-shadow: #E8E0CD;
  --ink: #1D2A3D;
  --ink-soft: #3E4C5F;
  --rust: #C56049;
  --ochre: #D4A245;
  --sage: #6B8E5A;
  --hair: rgba(29,42,61,0.14);
}}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; }}
body {{
  background: var(--paper);
  color: var(--ink);
  font-family: "EB Garamond", Georgia, serif;
  font-size: 17px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}}
body::before {{
  content: "";
  position: fixed; inset: 0;
  pointer-events: none;
  background-image:
    radial-gradient(rgba(29,42,61,0.035) 1px, transparent 1px),
    radial-gradient(rgba(29,42,61,0.025) 1px, transparent 1px);
  background-size: 3px 3px, 7px 7px;
  background-position: 0 0, 1.5px 1.5px;
  mix-blend-mode: multiply;
  z-index: 999;
}}
body::after {{
  content: "";
  position: fixed; inset: 0;
  pointer-events: none;
  background: radial-gradient(circle at 20% 10%, rgba(197,96,73,0.08), transparent 50%),
              radial-gradient(circle at 80% 90%, rgba(29,42,61,0.10), transparent 55%);
  z-index: 998;
}}

.wrap {{
  max-width: 1040px;
  margin: 0 auto;
  padding: 72px 48px 120px;
  position: relative;
}}

/* Masthead */
.masthead {{
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  border-bottom: 1px solid var(--ink);
  padding-bottom: 14px;
  margin-bottom: 70px;
  font-family: "JetBrains Mono", monospace;
  font-size: 10.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--ink-soft);
}}
.masthead .center {{ font-family: "Fraunces", serif; letter-spacing: 0.3em; font-weight: 500; font-size: 11px; color: var(--ink); }}

/* Cover */
.cover {{
  display: grid;
  grid-template-columns: 1fr;
  gap: 0;
  padding-bottom: 80px;
  border-bottom: 1px solid var(--hair);
  margin-bottom: 80px;
  position: relative;
}}
.cover-eyebrow {{
  font-family: "JetBrains Mono", monospace;
  font-size: 10.5px;
  letter-spacing: 0.32em;
  text-transform: uppercase;
  color: var(--rust);
  margin-bottom: 28px;
}}
.cover-title {{
  font-family: "Fraunces", serif;
  font-weight: 300;
  font-size: clamp(72px, 13vw, 180px);
  line-height: 0.92;
  letter-spacing: -0.025em;
  margin: 0 0 36px;
  color: var(--ink);
  font-variation-settings: "opsz" 144;
}}
.cover-title em {{
  font-style: italic;
  font-weight: 400;
  color: var(--rust);
}}
.cover-deck {{
  font-family: "Fraunces", serif;
  font-weight: 400;
  font-size: clamp(20px, 2.6vw, 28px);
  line-height: 1.35;
  max-width: 720px;
  color: var(--ink-soft);
  font-style: italic;
}}
.cover-byline {{
  margin-top: 48px;
  display: flex;
  gap: 40px;
  flex-wrap: wrap;
  font-family: "JetBrains Mono", monospace;
  font-size: 11px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--ink-soft);
}}
.cover-byline span strong {{ color: var(--ink); font-weight: 500; }}

/* Stat row */
.stat-row {{
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 0;
  border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--ink);
  margin: 0 0 96px;
  padding: 0;
}}
.stat {{
  padding: 28px 20px 22px;
  border-right: 1px solid var(--hair);
  text-align: left;
}}
.stat:last-child {{ border-right: none; }}
.stat-big {{
  font-family: "Fraunces", serif;
  font-weight: 400;
  font-size: 48px;
  line-height: 1;
  letter-spacing: -0.02em;
  color: var(--ink);
  font-variation-settings: "opsz" 144;
}}
.stat-label {{
  margin-top: 10px;
  font-family: "JetBrains Mono", monospace;
  font-size: 10px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  color: var(--ink-soft);
}}

/* Sections */
.section {{ margin-bottom: 112px; }}
.section > .label {{
  font-family: "JetBrains Mono", monospace;
  font-size: 10.5px;
  letter-spacing: 0.32em;
  text-transform: uppercase;
  color: var(--rust);
  margin-bottom: 14px;
}}
.section h2 {{
  font-family: "Fraunces", serif;
  font-weight: 400;
  font-size: clamp(34px, 4.4vw, 54px);
  line-height: 1.05;
  letter-spacing: -0.015em;
  margin: 0 0 24px;
  max-width: 840px;
  font-variation-settings: "opsz" 144;
}}
.section h2 em {{ font-style: italic; color: var(--rust); }}
.section .lead {{
  font-family: "EB Garamond", serif;
  font-size: 19px;
  line-height: 1.6;
  max-width: 680px;
  color: var(--ink-soft);
  margin: 0 0 36px;
}}
.section .lead strong {{ color: var(--ink); font-weight: 500; }}

.columns {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 48px;
}}
@media (max-width: 800px) {{ .columns {{ grid-template-columns: 1fr; }} }}

p.body {{ font-size: 17.5px; line-height: 1.65; max-width: 620px; color: var(--ink-soft); }}
p.body strong {{ color: var(--ink); font-weight: 500; }}
p.body::first-letter {{ font-family: "Fraunces", serif; font-weight: 400; font-size: 3.6em; float: left; line-height: 0.85; padding: 6px 10px 0 0; color: var(--rust); font-variation-settings: "opsz" 144; }}

.pull {{
  font-family: "Fraunces", serif;
  font-style: italic;
  font-weight: 400;
  font-size: clamp(22px, 2.6vw, 30px);
  line-height: 1.3;
  color: var(--ink);
  padding: 18px 0 18px 24px;
  border-left: 2px solid var(--rust);
  margin: 40px 0;
  max-width: 640px;
}}

/* Timeline */
.timeline-svg {{ width: 100%; height: auto; display: block; }}
.axis-tick {{ font-family: "JetBrains Mono", monospace; font-size: 9px; fill: var(--ink-soft); letter-spacing: 0.1em; text-anchor: middle; }}
.ann-text {{ font-family: "Fraunces", serif; font-style: italic; font-size: 12px; fill: var(--ink); }}

/* Genre cloud */
.genre-cloud {{
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 10px 24px;
  max-width: 920px;
  line-height: 1.25;
}}
.genre-chip {{
  font-family: "Fraunces", serif;
  color: var(--ink);
  letter-spacing: -0.005em;
  font-variation-settings: "opsz" 144;
}}
.genre-chip:nth-child(3n+1) {{ color: var(--ink); }}
.genre-chip:nth-child(3n+2) {{ color: var(--rust); }}
.genre-chip:nth-child(3n+3) {{ color: var(--ink-soft); font-style: italic; }}

/* Decades */
.decades-svg {{ max-width: 560px; }}
.decade-label, .decade-count, .decade-head {{ font-family: "JetBrains Mono", monospace; font-size: 11px; fill: var(--ink); }}
.decade-head {{ text-transform: uppercase; letter-spacing: 0.18em; fill: var(--ink-soft); font-size: 9px; }}
.decade-count {{ fill: var(--ink-soft); }}

/* Tenure */
.tenure-svg {{ width: 100%; height: auto; }}
.tenure-name {{ font-family: "Fraunces", serif; font-size: 14px; fill: var(--ink); font-style: italic; }}
.tenure-count {{ font-family: "JetBrains Mono", monospace; font-size: 10px; fill: var(--ink-soft); }}

/* Artist cards */
.artist-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 32px 24px; }}
@media (max-width: 800px) {{ .artist-grid {{ grid-template-columns: repeat(2, 1fr); }} }}
.artist-card {{ display: flex; flex-direction: column; gap: 12px; }}
.artist-img {{ aspect-ratio: 1 / 1; background: var(--paper-shadow); overflow: hidden; position: relative; border-radius: 1000px; }}
.artist-img img {{ width: 100%; height: 100%; object-fit: cover; filter: grayscale(0.15) contrast(1.02) saturate(0.88); }}
.artist-img::after {{ content: ""; position: absolute; inset: 0; background: radial-gradient(circle at 70% 30%, transparent 60%, rgba(29,42,61,0.15) 100%); border-radius: inherit; }}
.artist-meta .rank {{ font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 0.2em; color: var(--rust); }}
.artist-meta .artist-name {{ font-family: "Fraunces", serif; font-size: 20px; font-weight: 500; margin-top: 2px; line-height: 1.15; font-variation-settings: "opsz" 144; }}
.artist-meta .artist-genres {{ font-family: "EB Garamond", serif; font-style: italic; font-size: 13px; color: var(--ink-soft); margin-top: 4px; }}
.artist-meta .artist-pop {{ font-family: "JetBrains Mono", monospace; font-size: 9.5px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-soft); margin-top: 4px; opacity: 0.7; }}

/* Track cards */
.track-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 28px 40px; }}
@media (max-width: 800px) {{ .track-grid {{ grid-template-columns: 1fr; }} }}
.track-card {{ display: grid; grid-template-columns: 80px 1fr; gap: 18px; align-items: center; }}
.track-img {{ aspect-ratio: 1 / 1; background: var(--paper-shadow); overflow: hidden; }}
.track-img img {{ width: 100%; height: 100%; object-fit: cover; }}
.track-meta .rank {{ font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 0.2em; color: var(--rust); }}
.track-name {{ font-family: "Fraunces", serif; font-size: 18px; font-weight: 500; line-height: 1.15; font-variation-settings: "opsz" 144; }}
.track-artist {{ font-family: "EB Garamond", serif; font-size: 14px; color: var(--ink-soft); font-style: italic; margin-top: 2px; }}
.track-artist .year {{ font-family: "JetBrains Mono", monospace; font-style: normal; font-size: 11px; color: var(--rust); }}
.track-album {{ font-family: "JetBrains Mono", monospace; font-size: 9.5px; letter-spacing: 0.1em; text-transform: uppercase; color: var(--ink-soft); margin-top: 4px; opacity: 0.7; }}

/* Recent list */
.recent-list {{ list-style: none; padding: 0; margin: 0; columns: 2; column-gap: 48px; }}
@media (max-width: 700px) {{ .recent-list {{ columns: 1; }} }}
.recent-list li {{ break-inside: avoid; padding: 10px 0; border-top: 1px dashed var(--hair); font-size: 15px; line-height: 1.4; }}
.recent-time {{ font-family: "JetBrains Mono", monospace; font-size: 10px; color: var(--rust); letter-spacing: 0.1em; display: inline-block; width: 80px; }}
.recent-name {{ font-family: "Fraunces", serif; font-weight: 500; }}
.recent-artist {{ font-style: italic; color: var(--ink-soft); }}

/* Artist ranking table */
table.rank-table {{ width: 100%; border-collapse: collapse; font-size: 15px; max-width: 560px; }}
table.rank-table td {{ padding: 9px 12px; border-top: 1px solid var(--hair); }}
table.rank-table tr:first-child td {{ border-top: 1px solid var(--ink); }}
table.rank-table tr:last-child td {{ border-bottom: 1px solid var(--ink); }}
table.rank-table td.rank-cell {{ font-family: "JetBrains Mono", monospace; font-size: 11px; color: var(--rust); width: 44px; }}
table.rank-table td.num {{ font-family: "JetBrains Mono", monospace; font-size: 12px; text-align: right; color: var(--ink-soft); width: 60px; }}
table.rank-table tr td:nth-child(2) {{ font-family: "Fraunces", serif; font-size: 18px; font-weight: 400; }}

/* Colophon */
.colophon {{ margin-top: 120px; padding-top: 28px; border-top: 1px solid var(--ink); font-family: "JetBrains Mono", monospace; font-size: 10px; letter-spacing: 0.14em; text-transform: uppercase; color: var(--ink-soft); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 16px; }}

/* Section divider */
.divider {{ display: flex; align-items: center; gap: 18px; margin: 80px 0; }}
.divider hr {{ flex: 1; border: none; border-top: 1px solid var(--ink); }}
.divider .mark {{ font-family: "Fraunces", serif; font-style: italic; font-size: 18px; color: var(--rust); }}

/* Two-up layout for specific sections */
.grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 72px; align-items: start; }}
@media (max-width: 900px) {{ .grid-2 {{ grid-template-columns: 1fr; gap: 48px; }} }}

</style>
</head>
<body>
<div class="wrap">

  <div class="masthead">
    <span>Vol. I · No. 1</span>
    <span class="center">A Listening Life</span>
    <span>{datetime.now().strftime('%d %b %Y').upper()}</span>
  </div>

  <!-- COVER -->
  <section class="cover">
    <div class="cover-eyebrow">A private inventory · {esc(earliest)} — {datetime.now().strftime('%Y-%m-%d')}</div>
    <h1 class="cover-title">A Listening<br/>Life<em>.</em></h1>
    <div class="cover-deck">Three thousand, eight hundred and forty-six songs, pressed into memory across six years, two thousand artists, and eight decades of recorded sound.</div>
    <div class="cover-byline">
      <span>Subject · <strong>{esc(name).title()}</strong></span>
      <span>Source · <strong>Spotify Web API</strong></span>
      <span>Span · <strong>{years} years</strong></span>
    </div>
  </section>

  <!-- STATS -->
  <div class="stat-row">
    <div class="stat"><div class="stat-big">{total:,}</div><div class="stat-label">Songs saved</div></div>
    <div class="stat"><div class="stat-big">{unique_artists:,}</div><div class="stat-label">Distinct artists</div></div>
    <div class="stat"><div class="stat-big">{years}</div><div class="stat-label">Years indexed</div></div>
    <div class="stat"><div class="stat-big">{playlists}</div><div class="stat-label">Playlists curated</div></div>
    <div class="stat"><div class="stat-big">{albums}</div><div class="stat-label">Albums saved whole</div></div>
  </div>

  <!-- OPENING ESSAY -->
  <section class="section">
    <div class="label">Opening</div>
    <h2>The library opens on a Sunday<br/>in <em>lockdown</em>.</h2>
    <div class="columns">
      <p class="body">
        On March 22nd, 2020, one thousand and forty-four songs arrive in a single day — a migration, not
        a beginning. The archive that existed before this date is unknowable, locked
        in older accounts and other formats. What follows is everything the software
        remembers: six years and change of saving, skipping, returning.
      </p>
      <p class="body">
        From that opening week, the pace slows to something sustainable — an average of
        <strong>{int(avg_steady)}</strong> songs a month, steadily, for the next six years.
        No month is ever empty. The collection grows the way a garden does: new
        things added, old things quietly tended, rarely uprooted. Average popularity
        of a track in this library is <strong>{avg_pop:.0f} of 100</strong> — not mainstream, not
        willfully obscure. {obscure_note.title()}.
      </p>
    </div>
    <div style="margin-top:40px">
      {monthly_svg()}
    </div>
  </section>

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- GENRES -->
  <section class="section">
    <div class="label">Chapter I · The Weather</div>
    <h2>A taste that refuses<br/>a single <em>aesthetic</em>.</h2>
    <p class="lead">
      The top-line answer is <strong>rock</strong> — in every strain Spotify knows how to name:
      art, psychedelic, alternative, classic, progressive, garage, blues. But rock is
      only part of the story. Beneath it runs a persistent second current of
      <strong>Bollywood, Sufi, and Hindi pop</strong> — and a third of <strong>nu-metal, indie folk,
      and electronic</strong>. This is a library that doesn't pretend to one aesthetic.
    </p>
    <div class="genre-cloud">{"".join(genre_items)}</div>
  </section>

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- DECADES -->
  <section class="section">
    <div class="label">Chapter II · The Eras</div>
    <h2>Eight decades live in this library.</h2>
    <p class="lead">
      The 2010s dominate — that's when the saving started, and Spotify's catalog
      is richest there. But <strong>{deep_past:,}</strong> tracks come from before the year 2000,
      including <strong>{sum(c for y,c in decades if y==1970):,}</strong> from the 1970s alone. The past isn't decoration here. It's lived in.
    </p>
    <div class="grid-2">
      <div>{decades_svg()}</div>
      <div>
        <p class="body" style="margin-top:0">
          The <strong>1970s</strong> show up through Pink Floyd (60 tracks saved) and
          Porcupine Tree's later homage work. The <strong>1990s</strong> come in through grunge and
          post-grunge — Nirvana, Oasis, alt-rock. The <strong>2020s</strong> are where the present
          arrives — 650 tracks and counting, arriving at a rate of roughly a song
          every two days.
        </p>
      </div>
    </div>
  </section>

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- TOP ARTISTS LONG-TERM -->
  <section class="section">
    <div class="label">Chapter III · The Pantheon</div>
    <h2>The voices Spotify believes<br/>are <em>yours</em>.</h2>
    <p class="lead">
      Ranked by total listening time across the full history Spotify tracks.
      Nothing But Thieves sits at the top — an English alt-rock five-piece with
      1.4 million followers and, apparently, a standing appointment with your ears.
    </p>
    <div class="artist-grid">{top_a_html}</div>
  </section>

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- SHORT-TERM / RECENT OBSESSIONS -->
  <section class="section">
    <div class="label">Chapter IV · This Season</div>
    <h2>What the last four weeks <em>sound like</em>.</h2>
    <p class="lead">
      Where the all-time list is stable, the four-week list is volatile — a better read
      on who has your attention right now. Young the Giant leads, a through-line from
      years ago back into heavy rotation.
    </p>
    <div class="artist-grid">{short_a_html}</div>
  </section>

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- TENURE -->
  <section class="section">
    <div class="label">Chapter V · Cornerstones</div>
    <h2>The artists who came early<br/>and <em>stayed</em>.</h2>
    <p class="lead">
      Every bar below stretches from the day you first saved a song by this artist
      to the day you last did. Long bars mean a sustained relationship. The dot on the
      right tells you when they last earned a save.
    </p>
    {tenure_svg()}
  </section>

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- RANKING TABLE -->
  <section class="section">
    <div class="label">Chapter VI · By the Count</div>
    <h2>Ranked by how often<br/>you pressed <em>save</em>.</h2>
    <div class="grid-2">
      <div>
        <p class="body" style="margin-top:0">
          Not the same as listening minutes — Spotify hides those — but a close
          cousin: the artists you've consciously bookmarked. Coldplay edges out the
          field, but the field is wide. {unique_artists:,} distinct names, and the long tail
          runs for pages.
        </p>
        <div class="pull">
          "Thirty artists account for a quarter of the library. The other fifteen
          hundred are footnotes you loved once."
        </div>
      </div>
      <table class="rank-table">
        {artist_table_rows}
      </table>
    </div>
  </section>

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- TOP TRACKS -->
  <section class="section">
    <div class="label">Chapter VII · Signatures</div>
    <h2>Ten songs that know you best.</h2>
    <p class="lead">
      Spotify's own ranking of the tracks that have defined your listening across
      years. Half alt-rock, half anthemic — and one surprise (<em>If God is Dead</em>,
      Walden, folk, 40-popularity, deeply off-radar).
    </p>
    <div class="track-grid">{top_t_html}</div>
  </section>

  {outlier_block}

  <div class="divider"><hr/><span class="mark">§</span><hr/></div>

  <!-- RECENT -->
  <section class="section">
    <div class="label">Coda · The Last Twenty</div>
    <h2>Most recently played.</h2>
    <p class="lead">As of {datetime.now().strftime('%B %d, %Y')}. What has been in your ears lately.</p>
    <ul class="recent-list">{recent_html}</ul>
  </section>

  <!-- COLOPHON -->
  <div class="colophon">
    <span>Compiled from Spotify Web API · {datetime.now().strftime('%d %B %Y').upper()}</span>
    <span>Typeset in Fraunces &amp; EB Garamond</span>
    <span>Vol. I · No. 1</span>
  </div>
</div>
</body>
</html>
"""
    OUT.write_text(page)
    print(f"wrote {OUT}  ({len(page):,} bytes)")


if __name__ == "__main__":
    build()

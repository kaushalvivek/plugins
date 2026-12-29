#!/usr/bin/env python3
"""Build the gallery from review.json and the option folders next to this file.

    python3 build_gallery.py gallery.html
"""
import datetime
import html
import json
import pathlib
import re
import sys

root = pathlib.Path(__file__).resolve().parent
if len(sys.argv) != 2:
    sys.exit("usage: python3 build_gallery.py <output.html>")
out = pathlib.Path(sys.argv[1])
esc = lambda value: html.escape(str(value))


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        sys.exit(f"{path}: {error}")


review = read_json(root / "review.json")
options = []
for key in sorted(review["options"]):
    folder = root / key
    options.append({
        "key": key,
        "card": read_json(folder / "option.json"),
        "fragment": (folder / "fragment.html").read_text(encoding="utf-8"),
        "review": review["options"][key],
    })


def items(values):
    return "".join(f"<li>{esc(v)}</li>" for v in values)


def encodings(value):
    if isinstance(value, dict):
        return "".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in value.items())
    if isinstance(value, list):
        rows = []
        for entry in value:
            if isinstance(entry, dict):
                parts = list(entry.values())
                rows.append(f"<div><dt>{esc(parts[0])}</dt><dd>{esc(' · '.join(str(p) for p in parts[1:]))}</dd></div>")
            else:
                rows.append(f"<div><dd>{esc(entry)}</dd></div>")
        return "".join(rows)
    return f"<div><dd>{esc(value)}</dd></div>"


def split_source(source):
    """Return the label and the address of a source such as "Author 2010, https://... (abstract)"."""
    found = re.search(r"https?://[^\s<>\]]+", source)
    if not found:
        return source, ""
    address = found.group(0)
    # A closing bracket belongs to the address only when the address also opens it.
    while address[-1] in ".,;:" or (address[-1] == ")" and address.count(")") > address.count("(")):
        address = address[:-1]
    before = source[:found.start()].rstrip(" ,;:–-")
    after = source[found.start() + len(address):].lstrip(" ,;:.–-")
    pair = {"(": ")", "[": "]", "<": ">"}.get(before[-1:])
    if pair and after.startswith(pair):  # brackets that held only the address
        before = before[:-1].rstrip(" ,;:–-")
        after = after[1:].lstrip(" ,;:.–-")
    gap = "" if before.endswith(("(", "[")) or after.startswith((")", "]")) else " "
    label = (before + gap + after).strip()
    if label.startswith("[") and label.endswith("]"):
        label = label[1:-1]
    return label, address


def research(entries):
    rows = []
    for entry in entries:
        label, address = split_source(str(entry.get("source", "")))
        url = str(entry.get("url") or address)
        label = label or url
        link = f'<a href="{esc(url)}">{esc(label)}</a>' if url.startswith("http") else esc(label)
        rows.append(f'<li><p>{esc(entry.get("claim", ""))}</p><span>{link}</span><em>{esc(entry.get("howApplied", ""))}</em></li>')
    return "".join(rows)


def dots(score):
    return '<span class="dots" aria-label="%s of 5">%s</span>' % (score, "".join('<i class="on"></i>' if i < score else "<i></i>" for i in range(5)))


nav = "".join(f'<a href="#{o["key"]}" data-key="{o["key"]}"><b>{i + 1}</b>{esc(o["card"]["name"])}</a>' for i, o in enumerate(options))

sections = []
for i, o in enumerate(options):
    card, verdict = o["card"], o["review"]
    best = card["bestFor"] if isinstance(card["bestFor"], str) else ", ".join(card["bestFor"])
    scores = "".join(f"<div><dt>{esc(k)}</dt><dd>{dots(v)}</dd></div>" for k, v in verdict["scores"].items())
    sections.append(f'''
  <section class="opt" id="{o["key"]}">
    <header class="opt-head">
      <span class="opt-num">Option {i + 1}</span>
      <h2>{esc(card["name"])}</h2>
      <p class="opt-line">{esc(card["oneLine"])}</p>
      <p class="opt-lens">{esc(verdict["lens"])}</p>
    </header>
    <div class="opt-stage"><div class="opt-mount" data-key="{o["key"]}"><div class="opt-loading">loading…</div></div><button class="replay" type="button" data-key="{o["key"]}">↻ replay</button></div>
    <div class="opt-body">
      <div class="opt-col">
        <h3>How to read it</h3><p>{esc(card["howToRead"])}</p>
        <h3>In five seconds</h3><p class="five">{esc(card["fiveSecond"])}</p>
        <h3>What maps to what</h3><dl class="enc">{encodings(card["encodings"])}</dl>
        <h3>Best for</h3><p>{esc(best)}</p>
      </div>
      <div class="opt-col">
        <h3>Grounded in</h3><ol class="res">{research(card["research"])}</ol>
      </div>
      <div class="opt-col">
        <h3>Strengths</h3><ul class="plus">{items(card["strengths"])}</ul>
        <h3>Risks</h3><ul class="minus">{items(card["risks"])}</ul>
        <h3>Verdict</h3><p class="verdict">{esc(verdict["verdict"])}</p>
        <dl class="scores">{scores}</dl>
      </div>
    </div>
    <template id="tpl-{o["key"]}">{o["fragment"]}</template>
  </section>''')

matrix = "".join(
    f'<tr><th scope="row"><a href="#{o["key"]}">{i + 1} · {esc(o["card"]["name"])}</a></th>'
    + "".join(f"<td>{dots(v)}</td>" for v in o["review"]["scores"].values())
    + f'<td class="tot">{sum(o["review"]["scores"].values())}</td></tr>'
    for i, o in enumerate(options)
)

failures = ""
if review.get("failures"):
    rows = "".join(f'<li><b>{esc(f["name"])}</b><p>{esc(f["why"])}</p></li>' for f in review["failures"])
    failures = f'<div><h2 class="block-h">What failed before</h2><p class="block-sub">Each attempt taught one rule.</p><ul class="fails">{rows}</ul></div>'

def has_source(principle):
    """A source names a year or an address; "none" and the like do not."""
    return bool(re.search(r"\b(1[89]|20)\d\d\b|https?://", str(principle.get("source", ""))))


principles = review.get("principles") or []
read = any(has_source(p) for p in principles)
background = failures
if principles:
    heading, sub = (("What the research says", "From the designers' reading.") if read
                    else ("What the options rest on", "Design judgement. No source is named."))
    rows = "".join(
        f'<li><b>{esc(p["title"])}</b><p>{esc(p["body"])}</p>'
        + (f'<span>{esc(p["source"] if has_source(p) else "no source")}</span>' if read else "")
        + "</li>"
        for p in principles)
    background += f'<div><h2 class="block-h">{heading}</h2><p class="block-sub">{sub}</p><ul class="princ">{rows}</ul></div>'
if background:
    background = f'<section class="block two">{background}</section>'

values = {
    "TITLE": esc(review["title"]),
    "KICKER": esc(f'{len(options)} options · {review.get("date") or datetime.date.today().isoformat()}'),
    "LEDE": esc(review.get("lede") or "Designers took different routes to the same idea. Each picture below is live, and its last frame works as a screenshot."),
    "IDEA": review["idea"],  # HTML, written by the agent; <mark> highlights a word
    "DIMS": "".join(f'<li><b>{i + 1}. {esc(d["name"])}</b><p>{esc(d["body"])}</p></li>' for i, d in enumerate(review["dimensions"])),
    "BACKGROUND": background,
    "NAV": nav,
    "SECTIONS": "".join(sections),
    "CRITERIA": "".join(f'<th scope="col">{esc(k)}</th>' for k in options[0]["review"]["scores"]),
    "MATRIX": matrix,
    "RECOMMEND": review["recommendation"],  # HTML, written by the agent
}
template = (root / "gallery.template.html").read_text(encoding="utf-8")
page = re.sub(r"\{\{([A-Z]+)\}\}", lambda m: values[m.group(1)], template)
out.write_text(page, encoding="utf-8")
print("wrote", out, len(page), "characters,", len(options), "options")

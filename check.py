#!/usr/bin/env python3
"""Check the manifests, the install lines and the links between the files of this marketplace.

    python3 check.py

Run it before every push. It needs Python 3.9 or later and nothing else. When
the `claude` command is installed, it also runs `claude plugin validate`.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = "kaushalvivek/plugins"
problems: list[str] = []


def fail(message: str) -> None:
    problems.append(message)


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError) as error:
        fail(f"{path.relative_to(ROOT)}: {error}")
        return {}


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


market = load(ROOT / ".claude-plugin" / "marketplace.json")
name = market.get("name", "")
entries = {p.get("name"): p for p in market.get("plugins", [])}

# ---- manifests ----

for plugin, entry in entries.items():
    folder = ROOT / "plugins" / str(plugin)
    if entry.get("source") != f"./plugins/{plugin}":
        fail(f"{plugin}: source should be ./plugins/{plugin}")
    if "version" in entry:
        fail(f"{plugin}: set the version in plugin.json only")
    manifest = load(folder / ".claude-plugin" / "plugin.json")
    if manifest.get("name") != plugin:
        fail(f"{plugin}: plugin.json has another name")
    if manifest.get("description") != entry.get("description"):
        fail(f"{plugin}: plugin.json and marketplace.json describe it differently")
    for needed in ("LICENSE", "skills"):
        if not (folder / needed).exists():
            fail(f"{plugin}: {needed} is missing")
    for skill in folder.glob("skills/*"):
        text = (skill / "SKILL.md").read_text() if (skill / "SKILL.md").exists() else ""
        head = text.split("---")[1] if text.startswith("---") else ""
        for key in ("name:", "description:"):
            if not re.search(f"^{key}", head, re.M):
                fail(f"{skill.relative_to(ROOT)}: SKILL.md has no {key[:-1]}")

    # A plugin with a version reaches people only when the version changes.
    path = f"plugins/{plugin}"
    old = git("show", f"origin/main:{path}/.claude-plugin/plugin.json")
    if old.returncode == 0 and git("diff", "--quiet", "origin/main", "--", path).returncode == 1:
        if json.loads(old.stdout).get("version") == manifest.get("version"):
            fail(f"{plugin}: files changed since origin/main, so raise its version")

for folder in (ROOT / "plugins").iterdir():
    if folder.is_dir() and folder.name not in entries:
        fail(f"plugins/{folder.name} is not listed in marketplace.json")

# ---- install lines and links ----

documents = sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.parts)
readme = (ROOT / "README.md").read_text()

for document in documents:
    where = document.relative_to(ROOT)
    text = document.read_text()
    for target in re.findall(r"(?:plugin marketplace add|skills add) +([^\s`]+)", text):
        if target != REPO:
            fail(f"{where}: adds {target}, the repository is {REPO}")
    # An uninstall line may name a plugin that has since been removed.
    for command, target in re.findall(r"plugin (install|uninstall|add|update) +([^\s`]+)", text):
        plugin, _, market_name = target.partition("@")
        if market_name != name or (plugin not in entries and command != "uninstall"):
            fail(f"{where}: {target} does not name a plugin of the marketplace {name}")
    for link in re.findall(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)", text):
        if not (document.parent / link.split("#")[0]).exists():
            fail(f"{where}: broken link {link}")

for plugin in entries:
    if f"plugin install {plugin}@{name}" not in readme:
        fail(f"README.md: no install line for {plugin}")

# ---- the validator of Claude Code ----

if shutil.which("claude"):
    for target in [ROOT, *(ROOT / "plugins" / str(p) for p in entries)]:
        run = subprocess.run(["claude", "plugin", "validate", str(target)], capture_output=True, text=True)
        if run.returncode != 0:
            fail(f"claude plugin validate {target.name}: {run.stdout}{run.stderr}")

if problems:
    print("\n".join(problems))
    sys.exit(1)
print(f"ok: {name}, {len(entries)} plugins, {len(documents)} documents")

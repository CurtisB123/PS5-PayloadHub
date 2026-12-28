#!/usr/bin/env python3
"""Generate an ELF-only Payload Manager catalogue from approved GitHub releases."""
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "sources.json"
CATALOG = ROOT / "payloads.json"
UPDATER_CONFIG = ROOT / "updater-config.txt"

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def validate_sources(sources):
    ids = set()
    for s in sources:
        if not re.fullmatch(r"[a-z0-9._-]+", s["id"]) or s["id"] in ids:
            raise ValueError(f"Invalid or duplicate ID: {s['id']}")
        ids.add(s["id"])
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", s["repo"]):
            raise ValueError("Invalid GitHub owner/repo")
        if s["update_policy"] not in {"auto", "manual"}:
            raise ValueError("Invalid update policy")
        if s.get("pinned_tag") and s["update_policy"] != "manual":
            raise ValueError("Pinned release must be manually reviewed")
        if s.get("allow_preview") and s["update_policy"] != "manual":
            raise ValueError("Preview channels must be manually reviewed")
        re.compile(s["asset_pattern"])
        if s.get("notes_pattern"):
            re.compile(s["notes_pattern"])

def fetch_releases(repo, *, preview=False, pinned_tag=None):
    headers = {"Accept": "application/vnd.github+json",
               "User-Agent": "PS5-PayloadHub",
               "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    endpoint = ("releases/tags/" + quote(pinned_tag, safe="")) if pinned_tag else ("releases?per_page=20" if preview else "releases/latest")
    url = f"https://api.github.com/repos/{repo}/{endpoint}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)

def supports_target(release):
    """Require a positive, explicit firmware declaration, not a passing mention."""
    notes = release.get("body") or ""
    if re.search(r"(?i)(unsupported|incompatible|not supported|untested|not tested|broken|crash|does not support|except|excluding|not compatible|no support|no longer supports)", notes):
        return False
    label = r"(?:supported (?:firmwares?|fw)|(?:supports?|compatible with) (?:ps5 )?(?:firmwares?|fw)|(?:firmware|fw) support)"
    target = r"14\.(?:10|xx|x)|14\.00\s*(?:-|–|—|to)\s*14\.42"
    for line in notes.splitlines():
        line = line.strip(" \t-*#").replace("**", "").replace(chr(96), "")
        match = re.fullmatch(label + r"\s*:?\s+([0-9.xX, –—\-to]+)", line, re.I)
        if match and any(re.fullmatch(target, v.strip(), re.I) for v in match[1].split(",")):
            return True
    return False

def build_entry(source, release):
    if release.get("draft") or (release.get("prerelease") and not source.get("allow_preview")):
        raise ValueError("Not an approved release channel")
    tag = release["tag_name"]
    if source.get("pinned_tag") and tag != source["pinned_tag"]:
        raise ValueError("Release does not match approved pin")
    if not source.get("allow_preview") and re.search(r"(?i)(?:alpha|beta|nightly|preview|(?:^|[.-])rc\d*)", tag):
        raise ValueError("Unstable tag")
    if source.get("notes_pattern") and not re.search(
            source["notes_pattern"], release.get("body") or "", re.IGNORECASE):
        raise ValueError("Compatibility evidence missing; review release notes")
    if source.get("update_policy") == "auto":
        if not re.fullmatch(r"[vV]?\d+(?:\.\d+)*", tag) or re.search(
                r"(?i)alpha|beta|nightly|preview|experimental|test build|\brc\d*", release.get("name") or ""):
            raise ValueError("Expected stable release")
        if not supports_target(release):
            raise ValueError("No explicit firmware support")
    matches = [a for a in release["assets"]
               if re.fullmatch(source["asset_pattern"], a["name"], re.IGNORECASE)
               and a["name"].lower().endswith(".elf") and a.get("size", 0) > 0
               and a.get("state") == "uploaded"]
    if len(matches) != 1:
        raise ValueError(f"Expected one approved ELF, found {len(matches)}")
    asset = matches[0]
    digest = asset.get("digest") or ""
    if not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        raise ValueError("Missing or invalid GitHub asset SHA-256")
    url = asset["browser_download_url"]
    prefix = f"https://github.com/{source['repo']}/releases/download/"
    if not url.lower().startswith(prefix.lower()):
        raise ValueError("Unexpected download source")
    published = release["published_at"][:10]
    date.fromisoformat(published)
    return {
        "id": source["id"], "name": source["name"], "filename": asset["name"],
        "url": url, "description": source["description"], "version": tag,
        "last_update": published, "category": source["category"],
        "checksum": digest[7:].lower(), "author": source["repo"].split("/")[0],
        "source": f"https://github.com/{source['repo']}",
        "details_url": f"https://github.com/{source['repo']}#readme",
        "icon_key": source["id"],
    }

def select_release(source, response):
    if not isinstance(response, list):
        return response
    # Preview sources may publish a ZIP-only release: choose the newest eligible ELF.
    for release in sorted(response, key=lambda r: r.get("published_at") or "", reverse=True):
        try:
            build_entry(source, release)
            return release
        except (ValueError, KeyError, TypeError):
            continue
    raise ValueError("No eligible ELF in recent releases")

def choose_entry(source, release, existing):
    entry = build_entry(source, release)
    if existing:
        if source.get("update_policy") == "auto":
            def version(value):
                return tuple(map(int, value.lstrip("vV").split(".")))
            if version(entry["version"]) < version(existing["version"]):
                raise ValueError("Refusing version downgrade")
        if entry["last_update"] < existing["last_update"]:
            raise ValueError("Refusing an older published release")
        if entry["version"] == existing["version"] and entry["checksum"] != existing["checksum"]:
            raise ValueError("Existing release asset changed; manual review required")
    return entry

def write_text(path, content):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(content, encoding="utf-8")
    temp.replace(path)

def main():
    sources = read_json(CONFIG)
    validate_sources(sources)
    old = {item["id"]: item for item in read_json(CATALOG)["payloads"]} if CATALOG.exists() else {}
    entries = []
    missing = []
    for source in sources:
        key = source["id"]
        if source.get("hold") is True and key in old:
            entries.append(old[key])
            print(f"{key}: held at {old[key]['version']}")
            continue
        try:
            response = fetch_releases(source["repo"], preview=bool(source.get("allow_preview") or source["update_policy"] == "auto"), pinned_tag=source.get("pinned_tag"))
            entry = choose_entry(source, select_release(source, response), old.get(key))
            entries.append(entry)
            print(f"{key}: {entry['version']}")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"::warning::{key}: {type(exc).__name__}; retaining prior catalogue entry",
                  file=sys.stderr)
            if key in old:
                entries.append(old[key])
            else:
                missing.append(key)
    if missing:
        raise SystemExit("No last-known-good entry for: " + ", ".join(missing))
    write_text(CATALOG, json.dumps({"name": "PS5 PayloadHub", "icons_url": "icons.json", "payloads": entries},
                                  indent=2, ensure_ascii=False) + "\n")
    allowed = " ".join(s["id"] for s in sources if s["update_policy"] == "auto")
    write_text(UPDATER_CONFIG, "# Copy to /data/ps5-plmgr-autoupdate/config.txt after first run.\n"
               "# Only these explicitly approved utilities receive unattended updates.\n"
               "mode = only\nonly = " + allowed + "\n")

if __name__ == "__main__":
    main()

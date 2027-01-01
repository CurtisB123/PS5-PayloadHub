#!/usr/bin/env python3
"""Generate an ELF-only Payload Manager catalogue from approved GitHub releases."""
import json
import os
import re
import sys
from datetime import date, datetime, timezone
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
        if s.get("allow_beta") and not beta_channel(s):
            raise ValueError("Only upstream ShadowMountPlus can opt into betas")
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
    """Curated sources are eligible unless release metadata contradicts 14.10."""
    target = (14, 10)
    firmware = r"(\d{1,2})\.(\d{2})"
    family = r"\b14\.(?:10|xx?)\b"
    negative = r"(?:unsupported|not supported|incompatible|not compatible|broken|does not work|no longer supported|dropped support|does not support|except|excluding|no support)"
    for raw in (release.get("name") or "", *(release.get("body") or "").splitlines()):
        line = raw.lower().strip(" #-*|\t").replace("**", "").replace(chr(96), "")
        if re.search(negative + r".{0,32}" + family + "|" + family + r".{0,20}" + negative, line):
            return False
        bounds = re.search(r"(minimum|min\.?|requires?|maximum|max\.?|up to)\s*(?:ps5\s*)?(?:fw|firmware)\s*[:=]?\s*" + firmware, line)
        if bounds:
            limit = tuple(map(int, bounds.groups()[1:]))
            if bounds[1].startswith(("max", "up")):
                if target > limit:
                    return False
            elif target < limit:
                return False
        label = r"(?:supported (?:firmwares?|fw)|(?:firmware|fw) support|(?:supports?|compatible with) (?:ps5 )?(?:firmwares?|fw)|fw|firmware)"
        listing = re.fullmatch(label + r"\s*:?\s*([0-9.x, +–—\-to]+?)(?: only)?[.]?", line)
        if not listing:
            continue
        eligible = []
        for value in re.split(r"\s*,\s*", listing[1].strip()):
            span = re.fullmatch(firmware + r"\s*(?:-|–|—|to)\s*" + firmware, value)
            if span:
                a, b, c, d = map(int, span.groups())
                eligible.append((a, b) <= target <= (c, d))
            elif re.fullmatch(firmware + r"\+?", value):
                number = tuple(map(int, value.rstrip("+").split(".")))
                eligible.append(number <= target if value.endswith("+") else number == target)
            elif re.fullmatch(r"\d{1,2}\.xx?", value):
                eligible.append(value.startswith("14."))
            else:
                break
        else:
            if eligible and not any(eligible):
                return False
    return True

def beta_channel(source):
    return (source.get("allow_beta") is True and source["id"] == "shadowmountplus"
            and source["repo"].lower() == "drakmor/shadowmountplus")

def version(source, tag):
    if beta_channel(source):
        # Upstream titled the 1.17beta13b tag 1.7beta13b.
        normalized = "1.7beta13b" if tag == "1.17beta13b" else tag
        match = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.(\d+))?(?:-?beta[.-]?(\d+)([a-z]?))?", normalized, re.I)
        if not match:
            raise ValueError("Expected stable or numbered beta")
        return (int(match[1]), int(match[2]), int(match[3] or 0),
                int(match[4] is None), int(match[4] or 0), (match[5] or "").lower())

    prefix = r"elnino-" if source["id"] == "elnino-autoloader" else ""
    suffix = r"(?:-p2k\.\d+)?" if source["id"] == "kstuff-ng-p2k" else ""
    if source["id"] == "openleonida":
        suffix = "-menu"  # Unsuffixed releases are for developers.
    if not re.fullmatch(prefix + r"v?\d+(?:\.\d+)*" + suffix, tag, re.I):
        raise ValueError("Expected stable version")
    return tuple(map(int, re.findall(r"\d+", tag.lower().replace("p2k", ""))))

def build_entry(source, release):
    beta = beta_channel(source) and "beta" in release["tag_name"].lower()
    if release.get("draft") or (release.get("prerelease") and not beta and not source.get("allow_preview")):
        raise ValueError("Not an approved release channel")
    tag = release["tag_name"]
    if source.get("pinned_tag") and tag != source["pinned_tag"]:
        raise ValueError("Release does not match approved pin")
    if not beta and not source.get("allow_preview") and re.search(r"(?i)(?:alpha|beta|nightly|preview|(?:^|[.-])rc\d*)", tag):
        raise ValueError("Unstable tag")
    if source.get("notes_pattern") and not re.search(
            source["notes_pattern"], release.get("body") or "", re.IGNORECASE):
        raise ValueError("Compatibility evidence missing; review release notes")
    if source.get("update_policy") == "auto":
        version(source, tag)
        title = release.get("name") or ""
        if beta:
            title = re.sub(r"(?i)beta", "", title)
        if re.search(
                r"(?i)alpha|beta|nightly|preview|experimental|test build|\brc\d*", title):
            raise ValueError("Expected stable release")
        if not supports_target(release):
            raise ValueError("Firmware conflict")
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
        "url": url, "description": ("[Target 14.10] " if source["update_policy"] == "auto" else "") + source["description"], "version": tag,
        "last_update": published, "category": source["category"],
        "checksum": digest[7:].lower(), "author": source["repo"].split("/")[0],
        "source": f"https://github.com/{source['repo']}",
        "details_url": f"https://github.com/{source['repo']}#readme",
        "icon_key": source["id"],
    }

def select_release(source, response):
    if not isinstance(response, list):
        return response
    # Stable and preview sources may publish a ZIP-only release: choose the newest eligible ELF.
    for release in sorted(response, key=lambda r: r.get("published_at") or "", reverse=True):
        try:
            build_entry(source, release)
            return release
        except (ValueError, KeyError, TypeError) as exc:
            if beta_channel(source):
                names = [a.get("name") for a in release.get("assets", []) if isinstance(a, dict)]
                tag = release.get("tag_name")
                if (not release.get("draft") and isinstance(tag, str)
                        and re.fullmatch(r"[A-Za-z0-9_.-]+", tag)
                        and names == [f"ShadowMountPlus_{tag}.zip"]):
                    print(f"::warning::ShadowMountPlus {tag} is ZIP-only. "
                          f"No standalone ELF for Payload Manager. Review "
                          f"https://github.com/drakmor/ShadowMountPlus/releases/tag/{tag}")
                print(f"ShadowMountPlus {tag!r}: {exc!r}, assets={names!r}")
            continue
    raise ValueError("No eligible ELF in recent releases")

def shadow_display_version(release):
    # Payload Manager compares numeric tokens before dates. Upstream's
    # 1.17beta13b sorts above 1.7beta14a despite being published earlier.
    published = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
    if published.tzinfo is None:
        raise ValueError("Missing release timezone")
    stamp = published.astimezone(timezone.utc).strftime("%Y%m%d.%H%M%S")
    return stamp + "-" + release["tag_name"]


def choose_entry(source, release, existing):
    entry = build_entry(source, release)
    if beta_channel(source):
        prior = existing["version"] if existing else ""
        stamp, _, previous_tag = prior.partition("-")
        dated = bool(re.fullmatch(r"\d{8}\.\d{6}", stamp))
        if not dated:
            previous_tag = prior
        tag = entry["version"]
        if previous_tag and version(source, tag) < version(source, previous_tag):
            raise ValueError("Refusing version downgrade")
        entry["version"] = prior if tag == previous_tag else shadow_display_version(release)
        if dated and entry["version"][:15] < stamp:
            raise ValueError("Refusing an older ShadowMountPlus release")
    if existing:
        if source.get("update_policy") == "auto" and not beta_channel(source):
            if version(source, entry["version"]) < version(source, existing["version"]):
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
    baseline = {p["id"]: p for p in read_json(ROOT / "legacy.json")["payloads"]}
    entries = []

    for source in sources:
        key = source["id"]
        if source["update_policy"] != "auto":
            continue
        verified = key in old and old[key]["description"].startswith("[Target 14.10] ")
        if source.get("hold") is True:
            if verified:
                entries.append(old[key])
            print(f"{key}: held")
            continue
        try:
            response = fetch_releases(source["repo"], preview=bool(source.get("allow_preview") or source["update_policy"] == "auto"), pinned_tag=source.get("pinned_tag"))
            entry = choose_entry(source, select_release(source, response), old.get(key, baseline.get(key)))
            entries.append(entry)
            print(f"{key}: {entry['version']}")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"::warning::{key}: {type(exc).__name__}; no new release selected",
                  file=sys.stderr)
            if verified:
                entries.append(old[key])
            else:
                print(f"{key}: waiting for a qualifying release")
    if not entries:
        raise SystemExit("No qualifying releases. Retaining previous catalogue and console config together.")
    write_text(CATALOG, json.dumps({"name": "PS5 PayloadHub", "icons_url": "icons.json", "payloads": entries},
                                  indent=2, ensure_ascii=False) + "\n")
    allowed = " ".join(s["id"] for s in sources if s["update_policy"] == "auto" and s["id"] != "ps5-payload-manager")
    write_text(UPDATER_CONFIG, "# Installed catalogue IDs only. Payload Manager handles its own updates.\n"
               "mode = only\nonly = " + allowed + "\n")

if __name__ == "__main__":
    main()

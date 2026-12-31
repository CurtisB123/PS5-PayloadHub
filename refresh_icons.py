"""Refresh developer-published icons; preserve local fallback icons on errors."""
import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from generate import write_text

ROOT = Path(__file__).resolve().parent
UPSTREAM = [
    ("xXBneutzerNameXx/PS5-Cleanup", "icons.json", "e3f302ebbe55d69beec9bbd9adc161cfe23ebd5d271b2b1ebf2d23ea98bef30b", ("ps5cleanup",)),
    ("HSgod/ViceTuner", "icons.json", "vicetuner", ("vicetuner",)),
]

def valid_png_icon(value):
    if not isinstance(value, str) or len(value.encode("utf-8")) > 12288:
        return False
    prefix = "data:image/png;base64,"
    if not value.startswith(prefix):
        return False
    try:
        data = base64.b64decode(value[len(prefix):], validate=True)
    except ValueError:
        return False
    return data.startswith(b"\x89PNG\r\n\x1a\n") and data[12:16] == b"IHDR"

def valid_cleanup_icon(value):
    prefix = "data:image/jpeg;base64,"
    if not isinstance(value, str) or not value.startswith(prefix) or len(value) > 12288:
        return False
    try:
        data = base64.b64decode(value[len(prefix):], validate=True)
    except ValueError:
        return False
    return data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9")


def fetch_icons(repo, path):
    headers = {"Accept": "application/vnd.github.raw+json", "User-Agent": "PS5-PayloadHub"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    url = f"https://api.github.com/repos/{repo}/contents/{path}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.loads(response.read(4 * 1024 * 1024))["icons"]

PNG_FILES = {
    "patchdl": "assets/icon0.png",
    "debrid-manager": "title/ps5/sce_sys/icon0.png",
    "prosperodrop": "assets/launcher/icon0.png",
    "shadowmountplus": "smp_icon.png",
    "ps5-dump-forge": "ps5/icon0.png",
    "ps5-payload-manager": "assets/icon0.png",
    "elnino-autoloader": "assets/icon0.png",
}


def upstream_png(repo, path):
    url = f"https://raw.githubusercontent.com/{repo}/main/{path}"
    with urlopen(Request(url, headers={"User-Agent": "PS5-PayloadHub"}), timeout=20) as response:
        data = response.read(2097153)
    if len(data) > 2097152 or len(data) < 33 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Invalid PNG or over 2 MiB")
    if any(not 0 < int.from_bytes(data[n:n+4], "big") <= 4096 for n in (16, 20)):
        raise ValueError("Invalid dimensions")
    result = subprocess.run(
        ["java", "-Djava.awt.headless=true", "-Xmx256m", str(ROOT / "IconThumbnail.java")],
        input=data, stdout=subprocess.PIPE, check=True, timeout=20)
    value = "data:image/png;base64," + base64.b64encode(result.stdout).decode("ascii")
    if not valid_png_icon(value):
        raise ValueError("Invalid thumbnail")
    return value


def main():
    file = ROOT / "icons.json"
    icons = json.loads(file.read_text(encoding="utf-8"))["icons"]
    sources = json.loads((ROOT / "sources.json").read_text())
    for source in sources:
        key = source["id"]
        if key not in PNG_FILES:
            continue
        try:
            icons[key] = upstream_png(source["repo"], PNG_FILES[key])
            print(f"Updated {key} PNG")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"::warning::{key}: {exc}; using cached icon")
    for repo, path, upstream_id, local_ids in UPSTREAM:
        try:
            value = fetch_icons(repo, path)[upstream_id]
            if not valid_png_icon(value) and not (local_ids == ("ps5cleanup",) and valid_cleanup_icon(value)):
                raise ValueError("Invalid or oversized icon")
            for local_id in local_ids:
                icons[local_id] = value
            print(f"Refreshed icons: {repo}")
        except (ValueError, OSError, KeyError, TypeError):
            print(f"::warning::Could not refresh icon from {repo}; retaining previous image", file=sys.stderr)
    write_text(file, json.dumps({"icons": icons}, indent=2) + "\n")

if __name__ == "__main__":
    main()

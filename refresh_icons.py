"""Refresh developer-published icons; preserve local fallback icons on errors."""
import base64
import json
import os
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from generate import write_text

ROOT = Path(__file__).resolve().parent
UPSTREAM = [
    ("HSgod/ViceTuner", "icons.json", "vicetuner", ("vicetuner",)),
    ("windystrife/ps5-vicefx", "icons.json", "ps5-mvfg-fsr4", ("vicefx", "vicefx-14xx-test1")),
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

def fetch_icons(repo, path):
    headers = {"Accept": "application/vnd.github.raw+json", "User-Agent": "PS5-PayloadHub"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    url = f"https://api.github.com/repos/{repo}/contents/{path}"
    with urlopen(Request(url, headers=headers), timeout=30) as response:
        return json.loads(response.read(4 * 1024 * 1024))["icons"]

def main():
    file = ROOT / "icons.json"
    icons = json.loads(file.read_text(encoding="utf-8"))["icons"]
    for repo, path, upstream_id, local_ids in UPSTREAM:
        try:
            value = fetch_icons(repo, path)[upstream_id]
            if not valid_png_icon(value):
                raise ValueError("Invalid or oversized PNG")
            for local_id in local_ids:
                icons[local_id] = value
            print(f"Refreshed icons: {repo}")
        except (ValueError, OSError, KeyError, TypeError):
            print(f"::warning::Could not refresh icon from {repo}; retaining previous image", file=sys.stderr)
    write_text(file, json.dumps({"icons": icons}, indent=2) + "\n")

if __name__ == "__main__":
    main()

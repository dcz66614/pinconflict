"""Modrinth API fetch with rate-limit respect (300/min documented header)."""
from __future__ import annotations
import json, time, urllib.parse, urllib.request, urllib.error

BASE = "https://api.modrinth.com/v2"
UA = "pin-conflict/0.1 (research; github dcz66614)"

class FetchError(RuntimeError):
    pass

def get(path, params=None, retries=3):
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                remaining = r.headers.get("X-Ratelimit-Remaining")
                data = json.load(r)
            # stay well under limit
            time.sleep(0.22)
            if remaining is not None and int(remaining) < 20:
                time.sleep(5)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 429:
                raise FetchError("HTTP 429 rate limited; hard stop") from e
            if e.code == 404:
                raise FetchError(f"HTTP 404 {path}") from e
            if attempt == retries - 1:
                raise FetchError(f"HTTP {e.code} {path}") from e
            time.sleep(2 * (attempt + 1))
        except Exception as e:
            if attempt == retries - 1:
                raise FetchError(str(e)) from e
            time.sleep(2 * (attempt + 1))

def batch(path, ids, chunk=100):
    out = []
    ids = list(dict.fromkeys([i for i in ids if i]))
    for i in range(0, len(ids), chunk):
        out.extend(get(path, {"ids": json.dumps(ids[i:i+chunk])}))
    return out

def formal_game_versions():
    tags = get("/tag/game_version")
    return sorted([t["version"] for t in tags if t.get("version_type") == "release"])

def search_mods(offset, limit=100):
    facets = json.dumps([["project_type:mod"]])
    return get("/search", {"facets": facets, "limit": limit, "offset": offset, "index": "downloads"})

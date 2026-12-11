"""API-Football (v3.football.api-sports.io) client for the v2 soccer team-model study.

- Key: API_SPORTS_KEY from the environment; never printed, logged or written out.
- Every response is cached under cache/api/ (git-ignored); a cached request costs no call.
- 0.25 s pause after every real call; a running call count is kept in cache/api_calls.log and the client refuses to
  go past BUDGET (1,500 calls for this study).
- No odds endpoints: the client refuses any path containing "odds".
"""
import os
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache" / "api"
CALL_LOG = HERE / "cache" / "api_calls.log"
BASE = "https://v3.football.api-sports.io"
BUDGET = 1500
PAUSE = 0.25


def _key():
    k = os.environ.get("API_SPORTS_KEY", "").strip()
    if not k:
        raise RuntimeError("set API_SPORTS_KEY in the environment")
    return k


def calls_used():
    if not CALL_LOG.exists():
        return 0
    return sum(1 for _ in CALL_LOG.read_text().splitlines() if _.strip())


def _cache_path(path, params):
    tag = path.strip("/").replace("/", "_") + "__" + "&".join(f"{k}={params[k]}" for k in sorted(params))
    if len(tag) > 150:
        tag = tag[:100] + "__" + hashlib.sha1(tag.encode()).hexdigest()[:16]
    return CACHE / f"{tag}.json"


def get(path, **params):
    """Return the parsed JSON body (cached)."""
    assert "odds" not in path.lower(), "odds endpoints are not used in this study"
    p = _cache_path(path, params)
    if p.exists():
        return json.loads(p.read_text())
    n = calls_used()
    if n >= BUDGET:
        raise RuntimeError(f"call budget reached ({n} >= {BUDGET})")
    r = requests.get(BASE + path, params=params, headers={"x-apisports-key": _key()}, timeout=60)
    CALL_LOG.parent.mkdir(parents=True, exist_ok=True)
    with CALL_LOG.open("a") as f:
        f.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} {path} {json.dumps(params, sort_keys=True)} "
                f"HTTP {r.status_code}\n")
    time.sleep(PAUSE)
    r.raise_for_status()
    body = r.json()
    errs = body.get("errors")
    if errs and (isinstance(errs, dict) and errs or isinstance(errs, list) and len(errs)):
        raise RuntimeError(f"API error for {path} {params}: {errs}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(body))
    return body

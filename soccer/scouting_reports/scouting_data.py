"""scouting_data.py -- data access for the Premier League scouting reports (research/soccer/build_scouting_reports.py).

API-Football v3 (league 39), header x-apisports-key (API_SPORTS_KEY from the environment only; never printed).
  /status                               1 call a run (not counted against the daily quota by API-Football; logged anyway)
  /fixtures?league=39&season=Y          1 call a run (the season's fixture list: results, rounds, kickoffs, status)
  /fixtures?ids=<up to 20 ids>          the finished matches' detail in one response each: events, lineups, team
                                        statistics and per-player statistics (= fixtures/events, fixtures/lineups,
                                        fixtures/statistics, fixtures/players in one call per 20 matches)
Finished matches are cached for good once their detail is complete (cache/fixture_<id>.json); a match finished within the
last REFETCH_DAYS is fetched again on the next run (the provider fills in late corrections). A normal matchday run =
2 + ceil(new matches / 20) calls (~3); an empty cache ~10 for a half season. Hard cap MAX_CALLS.
Second source (no API call): football-data.co.uk E0.csv for the current season (team shots, shots on target, corners,
fouls, yellow and red cards per match), cached per run.
Cache: $PE_SOCCER_CACHE (default $PE_RESEARCH_DATA/cache/soccer, outside git), sub-folder scouting/.
Python 3.9-safe.
"""
import datetime as dt
import io
import json
import os
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
DATA_ROOT = Path(os.path.expanduser(os.environ.get("PE_RESEARCH_DATA") or str(REPO / "data" / "research"))).resolve()
CACHE = Path(os.path.expanduser(os.environ.get("PE_SOCCER_CACHE") or str(DATA_ROOT / "cache" / "soccer"))).resolve() / "scouting"
BASE = "https://v3.football.api-sports.io"
LEAGUE_ID = 39
MAX_CALLS = 40
PAUSE = 0.4
REFETCH_DAYS = 2
DONE = {"FT", "AET", "PEN"}
FD_URL = "https://football-data.co.uk/mmz4281/{code}/E0.csv"


class Fail(Exception):
    """Stops the run before anything is written (exit 1; the last good files stay)."""


def api_key():
    k = os.environ.get("API_SPORTS_KEY", "").strip()
    if k:
        return k
    raise Fail("set API_SPORTS_KEY in the environment")


class Api:
    def __init__(self, max_calls=MAX_CALLS, offline=False):
        self.calls = 0
        self.max_calls = max_calls
        self.offline = offline
        self.log = []

    def get(self, path, **params):
        assert "odds" not in path.lower(), "odds endpoints are never used"
        if self.offline:
            raise Fail(f"--offline: {path} {params} is not cached")
        if self.calls >= self.max_calls:
            raise Fail(f"API call cap reached ({self.max_calls}); refusing {path}")
        self.calls += 1
        try:
            r = requests.get(BASE + path, params=params, headers={"x-apisports-key": api_key()}, timeout=60)
        except requests.RequestException as e:
            raise Fail(f"API request failed: {path}: {type(e).__name__}")
        time.sleep(PAUSE)
        self.log.append(f"{path} {json.dumps(params, sort_keys=True)[:120]} HTTP {r.status_code}")
        if r.status_code != 200:
            raise Fail(f"API HTTP {r.status_code} for {path}")
        try:
            body = r.json()
        except ValueError:
            raise Fail(f"API answer is not JSON for {path}")
        errs = body.get("errors")
        if errs and (isinstance(errs, dict) or (isinstance(errs, list) and len(errs))):
            raise Fail(f"API error for {path}: {errs}")
        return body


def _write(f, body):
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(body))
    os.replace(tmp, f)


def status(api):
    """Plan, end date and today's request counter (account name/email dropped). None offline."""
    if api.offline:
        return None
    b = api.get("/status")["response"]
    return {"plan": (b.get("subscription") or {}).get("plan"), "end": (b.get("subscription") or {}).get("end"),
            "requests_today": (b.get("requests") or {}).get("current"), "limit_day": (b.get("requests") or {}).get("limit_day")}


def fixture_list(api, season):
    f = CACHE / f"fixtures_league{LEAGUE_ID}_season{season}.json"
    if api.offline:
        if not f.exists():
            raise Fail("--offline: no cached fixture list")
        return json.loads(f.read_text())["response"]
    body = api.get("/fixtures", league=LEAGUE_ID, season=season)
    if not body.get("response"):
        raise Fail("API returned no fixtures for the season")
    _write(f, body)
    return body["response"]


def detail_complete(fx):
    """A finished match's detail is usable when it has two teams of statistics, two lineups, two player lists."""
    return (len(fx.get("statistics") or []) == 2 and len(fx.get("lineups") or []) == 2
            and len(fx.get("players") or []) == 2 and isinstance(fx.get("events"), list))


def fixture_details(api, finished, today, force=()):
    """finished: fixture-list rows (status FT/AET/PEN). Returns {fixture_id: detail json} (from the cache, or fetched in
    batches of 20). A match finished within REFETCH_DAYS of `today`, cached incomplete, or in `force` (a cached match
    that failed a validation check: the provider may have corrected it) is fetched again."""
    out, need = {}, []
    for fx in finished:
        fid = fx["fixture"]["id"]
        f = CACHE / f"fixture_{fid}.json"
        recent = (today - dt.date.fromisoformat(fx["fixture"]["date"][:10])).days <= REFETCH_DAYS
        if f.exists():
            d = json.loads(f.read_text())
            if detail_complete(d) and not ((recent or fid in force) and not api.offline):
                out[fid] = d
                continue
            if api.offline:
                out[fid] = d
                continue
        need.append(fid)
    for i in range(0, len(need), 20):
        ids = need[i:i + 20]
        body = api.get("/fixtures", ids="-".join(str(x) for x in ids))
        got = {r["fixture"]["id"]: r for r in body.get("response") or []}
        missing = [x for x in ids if x not in got]
        if missing:
            raise Fail(f"/fixtures?ids returned no row for {missing}")
        for fid, d in got.items():
            _write(CACHE / f"fixture_{fid}.json", d)
            out[fid] = d
    return out


def football_data_csv(season, offline=False):
    """football-data.co.uk Premier League CSV for the season (e.g. 2026 -> 2627/E0.csv) as text; cached copy offline."""
    code = f"{season % 100:02d}{(season + 1) % 100:02d}"
    f = CACHE / f"football_data_E0_{code}.csv"
    if not offline:
        try:
            r = requests.get(FD_URL.format(code=code), timeout=60, headers={"User-Agent": "research-scouting/1"})
            if r.status_code == 200 and r.content.lstrip(b"\xef\xbb\xbf").startswith(b"Div"):  # file starts with a UTF-8 BOM
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(r.content)
        except requests.RequestException:
            pass
    if not f.exists():
        raise Fail(f"football-data.co.uk E0.csv for {code} not available (and no cached copy)")
    return f.read_bytes().decode("utf-8-sig", errors="replace")


def read_csv_text(txt):
    import pandas as pd
    return pd.read_csv(io.StringIO(txt))

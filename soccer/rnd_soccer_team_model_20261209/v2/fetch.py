#!/usr/bin/env python3
"""Fetch + build the match table for the v2 soccer team-model study from API-Football (PREREG.md).

Calls (all cached in cache/api/, git-ignored; budget 1,500 for the study, 0.25 s pause; no odds endpoints):
  /fixtures?league=<id>&season=<y>     one call per league-season: results, dates, rounds, team ids
  /fixtures?ids=<20 ids>               batches of 20 finished fixtures, seasons 2022+ only: per-team statistics incl.
                                       `expected_goals` (the only field used from these; shots are counted for the log)
Leagues: EPL 39, MLS 253 (main); La Liga 140, Bundesliga 78, Serie A 135, Ligue 1 61 (extra test data).
Kept: "Regular Season" rounds, status FT/AET/PEN. MLS 2020 "Group Stage" (MLS is Back, neutral site) is not a regular
season round and is left out with the other knockout rounds. Match date = UTC date, minus one day when the UTC kickoff
hour is before 08:00 (v1 rule for US evening games).

Output: cache/matches.csv.gz  (league, season, date, fixture_id, home_id, away_id, home, away, hg, ag, hxg, axg)
        out/fetch.txt         counts per league-season and xG coverage (no outcomes), calls used
Usage: python fetch.py [--no-xg]
"""
import argparse
import gzip
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import api  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
LEAGUES = {"EPL": 39, "MLS": 253, "LaLiga": 140, "Bundesliga": 78, "SerieA": 135, "Ligue1": 61}
SEASONS = {lg: list(range(2010, 2026)) for lg in LEAGUES}
SEASONS["MLS"] = list(range(2012, 2027))
SEASONS["EPL"] = list(range(2010, 2027))  # 2026-27 partial: fresh reported-only check
XG_FROM = 2022  # first season probed with xG (EPL 2022-23 end-of-season batch had it; earlier seasons none)
DONE = {"FT", "AET", "PEN"}  # "AWD" (awarded / technical loss) is left out: no result was played
# Corrections found by validate.py (documented in PREREG.md / out/validate.txt). fixture -> fields to overwrite.
# 128190 (MLS 2019-03-10): API home team "Los Angeles Galaxy"; ASA (v1 source) has Los Angeles FC v Portland 4-1, and
# without the fix LAFC has 16 home / 18 away games and the Galaxy 18 / 16 in 2019. Score agrees (4-1).
CORRECTIONS = {128190: {"home_id": 1616, "home": "Los Angeles FC"}}
LOG = []


def log(s):
    print(s, flush=True)
    LOG.append(str(s))


def season_label(lg, y):
    return str(y) if lg == "MLS" else f"{y}-{(y + 1) % 100:02d}"


def local_date(iso):
    t = pd.Timestamp(iso).tz_convert("UTC")
    d = t.tz_localize(None).normalize()
    return d - pd.Timedelta(days=1) if t.hour < 8 else d


def xg_value(stats, team_id):
    for t in stats:
        if t["team"]["id"] == team_id:
            for s in t["statistics"]:
                if s["type"] == "expected_goals" and s["value"] not in (None, ""):
                    return float(s["value"])
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-xg", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    log(f"fetch.py run {datetime.now(timezone.utc).isoformat(timespec='seconds')}; API calls used before: {api.calls_used()}")
    rows = []
    for lg, lid in LEAGUES.items():
        for y in SEASONS[lg]:
            fx = api.get("/fixtures", league=lid, season=y)["response"]
            keep = [f for f in fx if f["league"]["round"].startswith("Regular Season")
                    and f["fixture"]["status"]["short"] in DONE]
            n_other = sum(1 for f in fx if not f["league"]["round"].startswith("Regular Season"))
            n_notdone = sum(1 for f in fx if f["league"]["round"].startswith("Regular Season")
                            and f["fixture"]["status"]["short"] not in DONE)
            xg = {}
            if y >= XG_FROM and not a.no_xg:
                ids = sorted(f["fixture"]["id"] for f in fx if f["fixture"]["status"]["short"] in DONE)
                for i in range(0, len(ids), 20):  # same batching as the probes (cached batches reused)
                    for f in api.get("/fixtures", ids="-".join(map(str, ids[i:i + 20])))["response"]:
                        h, w = f["teams"]["home"]["id"], f["teams"]["away"]["id"]
                        xg[f["fixture"]["id"]] = (xg_value(f["statistics"], h), xg_value(f["statistics"], w))
            n_xg = 0
            for f in keep:
                fid = f["fixture"]["id"]
                hx, ax = xg.get(fid, (None, None))
                if hx is not None and ax is not None:
                    n_xg += 1
                rows.append({"league": lg, "season": season_label(lg, y), "date": local_date(f["fixture"]["date"]),
                             "fixture_id": fid, "home_id": f["teams"]["home"]["id"], "away_id": f["teams"]["away"]["id"],
                             "home": f["teams"]["home"]["name"], "away": f["teams"]["away"]["name"],
                             "hg": f["goals"]["home"], "ag": f["goals"]["away"], "hxg": hx, "axg": ax})
            for r in rows:
                if r["fixture_id"] in CORRECTIONS and not r.get("corrected"):
                    r.update(CORRECTIONS[r["fixture_id"]], corrected=True)
                    log(f"  correction applied to fixture {r['fixture_id']}: {CORRECTIONS[r['fixture_id']]}")
            log(f"  {lg:10s} {season_label(lg, y):8s} regular-season finished {len(keep):4d}  (other rounds {n_other}, "
                f"regular not finished {n_notdone})  with xG {n_xg}")
    df = pd.DataFrame(rows).drop(columns="corrected", errors="ignore").sort_values(["league", "date", "home"]).reset_index(drop=True)
    assert df[["hg", "ag"]].notna().all().all()
    df["hg"] = df["hg"].astype(int)
    df["ag"] = df["ag"].astype(int)
    dup = df.duplicated(["league", "date", "home_id"]).sum()
    log(f"duplicate (league, date, home) rows: {dup}; duplicate fixture ids: {df.fixture_id.duplicated().sum()}")
    with gzip.open(HERE / "cache" / "matches.csv.gz", "wt") as f:
        df.to_csv(f, index=False)
    log(f"wrote cache/matches.csv.gz: {len(df)} matches; API calls used after: {api.calls_used()}")
    (OUT / "fetch.txt").write_text("\n".join(LOG) + "\n")


if __name__ == "__main__":
    sys.exit(main())

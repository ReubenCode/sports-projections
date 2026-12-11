#!/usr/bin/env python3
"""Fetch + build the match table for the soccer team-model study (PREREG.md).

Sources (free, cached in cache/, git-ignored):
  football-data.co.uk  mmz4281/<season>/<code>.csv   E0 SP1 D1 I1 F1, 2005-06 .. 2025-26 (results only are kept;
                                                      odds columns are dropped at load time and never written out)
  football-data.co.uk  new/USA.csv                   MLS 2012-2026 (only for a game-count cross-check)
  ASA public API       mls/games, mls/games/xgoals, mls/teams   2013-2026 (regular season kept)
  Understat            league pages / getLeagueData   2014-15 .. 2025-26 xG (attempted; logged if unreachable)

Output: cache/matches.csv.gz  (league, season, date, home, away, hg, ag, hxg, axg)
        out/fetch.txt         counts per league-season (no outcomes), source notes, Understat attempt log
Usage: python fetch.py [--refresh]
"""
import argparse
import codecs
import gzip
import io
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
OUT = HERE / "out"
UA = {"User-Agent": "Mozilla/5.0 (research data client; cached, polite)"}
EU = {"E0": "EPL", "SP1": "La_liga", "D1": "Bundesliga", "I1": "Serie_A", "F1": "Ligue_1"}
EU_NAME = {"E0": "EPL", "SP1": "LaLiga", "D1": "Bundesliga", "I1": "SerieA", "F1": "Ligue1"}
SEASONS = [f"{y % 100:02d}{(y + 1) % 100:02d}" for y in range(2005, 2026)]  # 0506 .. 2526
ASA = "https://app.americansocceranalysis.com/api/v1/mls"
MLS_YEARS = list(range(2013, 2027))
LOG = []


def log(s):
    print(s, flush=True)
    LOG.append(s)


def get_cached(url, path, refresh=False, sleep=1.0):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not refresh:
        return path.read_bytes()
    r = requests.get(url, headers=UA, timeout=60)
    r.raise_for_status()
    path.write_bytes(r.content)
    time.sleep(sleep)
    return r.content


def season_label(code):
    return f"20{code[:2]}-{code[2:]}"


def load_fd(code, season, refresh):
    raw = get_cached(f"https://football-data.co.uk/mmz4281/{season}/{code}.csv",
                     CACHE / "fd" / f"{code}_{season}.csv", refresh)
    txt = raw.decode("latin-1")
    df = pd.read_csv(io.StringIO(txt), usecols=lambda c: c in {"Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"},
                     on_bad_lines="skip")
    df = df.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    d = pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce")
    d2 = pd.to_datetime(df["Date"], format="%d/%m/%y", errors="coerce")
    df["date"] = d.fillna(d2)
    assert df["date"].notna().all(), (code, season)
    return pd.DataFrame({"league": EU_NAME[code], "season": season_label(season), "date": df["date"],
                         "home": df["HomeTeam"].str.strip(), "away": df["AwayTeam"].str.strip(),
                         "hg": df["FTHG"].astype(int), "ag": df["FTAG"].astype(int)})


def load_asa(refresh):
    teams = json.loads(get_cached(f"{ASA}/teams", CACHE / "asa" / "teams.json", refresh))
    tname = {t["team_id"]: t["team_name"] for t in teams}
    rows = []
    for y in MLS_YEARS:
        g = json.loads(get_cached(f"{ASA}/games?season_name={y}", CACHE / "asa" / f"games_{y}.json", refresh))
        x = json.loads(get_cached(f"{ASA}/games/xgoals?season_name={y}", CACHE / "asa" / f"xgoals_{y}.json", refresh))
        xi = {a["game_id"]: a for a in x}
        n_ko = n_bubble = n_noxg = 0
        for a in g:
            if a.get("status") != "FullTime":
                continue
            if a["knockout_game"]:
                n_ko += 1
                continue
            date = pd.Timestamp(a["date_time_utc"][:10])
            # match date in local US time: kickoffs after 00:00 UTC up to ~05:00 UTC are the previous evening
            hh = int(a["date_time_utc"][11:13])
            if hh < 8:
                date = date - pd.Timedelta(days=1)
            if y == 2020 and pd.Timestamp("2020-07-08") <= date <= pd.Timestamp("2020-08-11"):
                n_bubble += 1
                continue
            xg = xi.get(a["game_id"])
            hx = xg.get("home_team_xgoals") if xg else None
            ax = xg.get("away_team_xgoals") if xg else None
            if hx is None or ax is None:
                n_noxg += 1
            rows.append({"league": "MLS", "season": str(y), "date": date,
                         "home": tname.get(a["home_team_id"], a["home_team_id"]),
                         "away": tname.get(a["away_team_id"], a["away_team_id"]),
                         "hg": int(a["home_score"]), "ag": int(a["away_score"]), "hxg": hx, "axg": ax})
        log(f"  ASA {y}: kept {sum(1 for r in rows if r['season'] == str(y))} regular-season games; "
            f"dropped {n_ko} knockout, {n_bubble} MLS-is-Back neutral-site; {n_noxg} without xG")
    return pd.DataFrame(rows)


def mls_crosscheck(asa, refresh):
    raw = get_cached("https://football-data.co.uk/new/USA.csv", CACHE / "fd" / "USA.csv", refresh)
    usa = pd.read_csv(io.StringIO(raw.decode("utf-8-sig", errors="replace")),
                      usecols=["Season", "Date", "Home", "Away"])
    log("  MLS game counts per season: ASA regular season (after drops) vs football-data USA.csv (all games incl. playoffs)")
    for y in MLS_YEARS:
        log(f"    {y}: ASA {int((asa['season'] == str(y)).sum())}  football-data {int((usa['Season'] == y).sum())}")


# ---------------------------------------------------------------- Understat
def understat_try(league_us, year, refresh):
    """Return list of match dicts or None if unreachable / maintenance."""
    p = CACHE / "understat" / f"{league_us}_{year}.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text())
    try:
        r = requests.get(f"https://understat.com/getLeagueData/{league_us}/{year}",
                         headers={**UA, "X-Requested-With": "XMLHttpRequest",
                                  "Referer": f"https://understat.com/league/{league_us}/{year}"}, timeout=60)
        data = None
        if r.ok and r.text.lstrip().startswith("{"):
            data = r.json().get("dates")
        if data is None:
            r = requests.get(f"https://understat.com/league/{league_us}/{year}", headers=UA, timeout=60)
            m = re.search(r"datesData\s*=\s*JSON\.parse\('(.+?)'\)", r.text)
            if m:
                data = json.loads(codecs.decode(m.group(1), "unicode_escape"))
        time.sleep(2)
        if not data:
            return None
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data))
        return data
    except Exception as e:  # noqa: BLE001
        log(f"    understat error {league_us} {year}: {e}")
        return None


def understat_join(eu, refresh):
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    probe = understat_try("EPL", 2023, refresh)
    att = CACHE / "understat_attempts.log"
    att.parent.mkdir(parents=True, exist_ok=True)
    with att.open("a") as f:
        f.write(f"{stamp} {'reachable' if probe else 'unreachable (maintenance page)'}\n")
    log(f"  Understat attempts so far:\n    " + "\n    ".join(att.read_text().strip().splitlines()))
    eu["hxg"] = float("nan")
    eu["axg"] = float("nan")
    if not probe:
        log("  Understat unreachable: no European xG (model d = not tested in Europe unless a later attempt succeeds)")
        return eu
    for code, lus in EU.items():
        for y in range(2014, 2026):
            data = understat_try(lus, y, refresh)
            if not data:
                log(f"    understat missing {lus} {y}")
                continue
            us = pd.DataFrame([{"date": pd.Timestamp(d["datetime"][:10]), "uh": d["h"]["title"], "ua": d["a"]["title"],
                                "hg": int(d["goals"]["h"]), "ag": int(d["goals"]["a"]),
                                "hxg": float(d["xG"]["h"]), "axg": float(d["xG"]["a"])}
                               for d in data if d.get("isResult")])
            sea = f"{y}-{(y + 1) % 100:02d}"
            m = (eu["league"] == EU_NAME[code]) & (eu["season"] == sea)
            fd = eu[m]
            # name map: for each Understat team, the football-data team it shares most (date+-1, score, side) with
            votes = {}
            for _, u in us.iterrows():
                c = fd[(abs((fd["date"] - u["date"]).dt.days) <= 1) & (fd["hg"] == u["hg"]) & (fd["ag"] == u["ag"])]
                for _, f in c.iterrows():
                    votes.setdefault(u["uh"], {}).setdefault(f["home"], 0)
                    votes[u["uh"]][f["home"]] += 1
            nm = {k: max(v, key=v.get) for k, v in votes.items()}
            us["home"] = us["uh"].map(nm)
            nm_a = dict(nm)
            us["away"] = us["ua"].map(nm_a)
            j = 0
            for i in fd.index:
                r = fd.loc[i]
                c = us[(us["home"] == r["home"]) & (us["away"] == r["away"]) & (abs((us["date"] - r["date"]).dt.days) <= 1)]
                if len(c) == 1:
                    eu.loc[i, "hxg"] = c["hxg"].iloc[0]
                    eu.loc[i, "axg"] = c["axg"].iloc[0]
                    j += 1
            log(f"    understat {EU_NAME[code]} {sea}: joined {j}/{len(fd)} ({100 * j / max(len(fd), 1):.1f}%)")
    return eu


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    log(f"fetch.py run {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    parts = []
    for code in EU:
        for s in SEASONS:
            parts.append(load_fd(code, s, a.refresh))
    eu = pd.concat(parts, ignore_index=True)
    log("football-data European league files (matches per season; no outcomes read here):")
    tab = eu.groupby(["league", "season"]).size().unstack(0)
    log(tab.to_string())
    eu = understat_join(eu, a.refresh)
    log("ASA MLS:")
    mls = load_asa(a.refresh)
    mls_crosscheck(mls, a.refresh)
    allm = pd.concat([eu, mls], ignore_index=True).sort_values(["league", "date", "home"]).reset_index(drop=True)
    dup = allm.duplicated(["league", "date", "home"]).sum()
    log(f"duplicate (league, date, home) rows: {dup}")
    xg_cov = allm.assign(has=allm["hxg"].notna()).groupby("league")["has"].mean()
    log("share of matches with xG by league:\n" + xg_cov.round(3).to_string())
    with gzip.open(CACHE / "matches.csv.gz", "wt") as f:
        allm.to_csv(f, index=False)
    log(f"wrote cache/matches.csv.gz: {len(allm)} matches")
    (OUT / "fetch.txt").write_text("\n".join(LOG) + "\n")


if __name__ == "__main__":
    sys.exit(main())

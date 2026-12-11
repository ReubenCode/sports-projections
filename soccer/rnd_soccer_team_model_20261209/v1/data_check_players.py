#!/usr/bin/env python3
"""Player-data availability + reliability sample (DATA_CHECK_PLAYERS.md). No outcome testing, no models.

Samples a few match dates per season and cross-checks free player-level box data:
  EPL: ESPN player box (goals, assists, shots, shots on target, starter/sub) vs ESPN team box vs football-data team
       shots / shots on target (HS, AS, HST, AST) and the final score.
  MLS: ESPN player box vs ASA per-player per-game data (minutes, shots, shots on target, goals, primary assists, xG).
Cache: cache/datacheck/ (git-ignored). Output: out/data_check_players.txt
"""
import gzip
import io
import json
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
C = HERE / "cache" / "datacheck"
C.mkdir(parents=True, exist_ok=True)
OUT = HERE / "out"
LINES = []


def say(s=""):
    print(s, flush=True)
    LINES.append(str(s))


def get(url, name):
    p = C / name
    if p.exists():
        return json.loads(p.read_text())
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data client)", "Accept-Encoding": "gzip"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    try:
        raw = gzip.decompress(raw)
    except OSError:
        pass
    p.write_bytes(raw)
    time.sleep(1.0)
    return json.loads(raw)


def espn_game(lg, ev):
    d = get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/summary?event={ev}", f"espn_{lg}_{ev}.json")
    comp = d["header"]["competitions"][0]["competitors"]
    sides = {}
    for c in comp:
        sides[c["team"]["id"]] = {"name": c["team"]["displayName"], "home": c["homeAway"] == "home",
                                  "score": int(c.get("score") or 0)}
    for t in d["boxscore"].get("teams", []):
        st = {s["name"]: s["displayValue"] for s in t.get("statistics", [])}
        tid = t["team"]["id"]
        sides[tid]["team_shots"] = int(float(st.get("totalShots") or 0))
        sides[tid]["team_sot"] = int(float(st.get("shotsOnTarget") or 0))
    for r in d.get("rosters", []):
        tid = r["team"]["id"]
        agg = defaultdict(float)
        players = []
        for p in r.get("roster", []):
            st = {s["name"]: s.get("value") or 0 for s in p.get("stats", [])}
            for k in ("totalShots", "shotsOnTarget", "totalGoals", "goalAssists", "ownGoals", "appearances"):
                agg[k] += st.get(k, 0)
            agg["starters"] += bool(p.get("starter"))
            players.append({"name": p["athlete"]["displayName"], "shots": st.get("totalShots", 0),
                            "sot": st.get("shotsOnTarget", 0), "goals": st.get("totalGoals", 0),
                            "ast": st.get("goalAssists", 0), "app": st.get("appearances", 0)})
        sides[tid]["p"] = dict(agg)
        sides[tid]["players"] = players
    subs = [k for k in d.get("keyEvents", []) if k["type"].get("type") == "substitution"]
    return sides, len(subs)


def espn_events(lg, day):
    sb = get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/scoreboard?dates={day}", f"sb_{lg}_{day}.json")
    return [e["id"] for e in sb.get("events", []) if e["status"]["type"].get("completed")]


def epl():
    say("EPL: ESPN player box vs ESPN team box vs football-data team shots (sample of match dates)")
    days = {"1011": ["20101106", "20110226"], "1516": ["20151107", "20160227"], "2021": ["20201107", "20210227"],
            "2425": ["20241109", "20250301"]}
    for sea, ds in days.items():
        fd = pd.read_csv(HERE / "cache" / "fd" / f"E0_{sea}.csv", encoding="latin-1",
                         usecols=["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "HS", "AS", "HST", "AST"])
        fd["d"] = pd.to_datetime(fd["Date"], dayfirst=True, format="mixed").dt.strftime("%Y%m%d")
        n = shots_ok = sot_ok = fd_shots = fd_sot = goals_ok = n_team = ast_tot = goals_tot = 0
        fd_n = fd_gap = fd_sgap = 0
        sum_shot_gap = 0
        for day in ds:
            for ev in espn_events("eng.1", day):
                sides, nsub = espn_game("eng.1", ev)
                h = [v for v in sides.values() if v["home"]][0]
                a = [v for v in sides.values() if not v["home"]][0]
                n += 1
                for s in (h, a):
                    n_team += 1
                    shots_ok += int(s["p"]["totalShots"] == s.get("team_shots", -1))
                    sot_ok += int(s["p"]["shotsOnTarget"] == s.get("team_sot", -1))
                    sum_shot_gap += abs(s["p"]["totalShots"] - s.get("team_shots", 0))
                    ast_tot += s["p"]["goalAssists"]
                    goals_tot += s["score"]
                # player goals (+ opponent own goals) = score
                goals_ok += int(h["p"]["totalGoals"] + a["p"].get("ownGoals", 0) == h["score"] and
                                a["p"]["totalGoals"] + h["p"].get("ownGoals", 0) == a["score"])
                # football-data row with same date + score; compare team shots
                cand = fd[(fd["d"] == day) & (fd["FTHG"] == h["score"]) & (fd["FTAG"] == a["score"])]
                cand = cand[[str(t).lower()[:4] in h["name"].lower() for t in cand["HomeTeam"]]]
                if len(cand) == 1:
                    r = cand.iloc[0]
                    fd_n += 1
                    fd_shots += int(r["HS"] == h.get("team_shots") and r["AS"] == a.get("team_shots"))
                    fd_sot += int(r["HST"] == h.get("team_sot") and r["AST"] == a.get("team_sot"))
                    fd_gap += (abs(r["HS"] - h.get("team_shots", 0)) + abs(r["AS"] - a.get("team_shots", 0))) / 2
                    fd_sgap += (abs(r["HST"] - h.get("team_sot", 0)) + abs(r["AST"] - a.get("team_sot", 0))) / 2
        say(f"  20{sea[:2]}-{sea[2:]}: {n} games | player shots sum = ESPN team shots in {shots_ok}/{n_team} team-games "
            f"(mean abs gap {sum_shot_gap / max(n_team, 1):.2f}); player SOT sum = team SOT {sot_ok}/{n_team} | "
            f"player goals (+opp own goals) = score {goals_ok}/{n} | ESPN vs football-data team box ({fd_n} games joined "
            f"by date, score, home name): shots equal {fd_shots}/{fd_n} (mean abs gap {fd_gap / max(fd_n, 1):.2f} per "
            f"team), SOT equal {fd_sot}/{fd_n} (gap {fd_sgap / max(fd_n, 1):.2f}) | assists recorded {int(ast_tot)} for {goals_tot} goals")


def mls():
    say("\nMLS: ESPN player box vs ASA per-player per-game data (sample of match dates)")
    asa_teams = {t["team_id"]: t["team_name"] for t in get("https://app.americansocceranalysis.com/api/v1/mls/teams",
                                                           "asa_teams.json")}
    days = {"2014": ["20140517", "20140913"], "2019": ["20190518", "20190914"], "2024": ["20240518", "20240914"]}
    for sea, ds in days.items():
        tot = defaultdict(int)
        for day in ds:
            iso = f"{day[:4]}-{day[4:6]}-{day[6:]}"
            nxt = (pd.Timestamp(iso) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            ap = get(f"https://app.americansocceranalysis.com/api/v1/mls/players/xgoals?split_by_games=true&"
                     f"start_date={iso}&end_date={nxt}", f"asa_pl_{day}.json")
            ag = get(f"https://app.americansocceranalysis.com/api/v1/mls/games?start_date={iso}&end_date={nxt}",
                     f"asa_g_{day}.json")
            # ASA team-game sums
            tg = defaultdict(lambda: defaultdict(float))
            for r in ap:
                k = (r["game_id"], r["team_id"])
                for f in ("shots", "shots_on_target", "goals", "primary_assists", "minutes_played"):
                    tg[k][f] += r[f]
                tg[k]["n"] += 1
            games = {(g["home_score"], g["away_score"], asa_teams.get(g["home_team_id"], "?")): g for g in ag}
            for ev in espn_events("usa.1", day):
                sides, nsub = espn_game("usa.1", ev)
                h = [v for v in sides.values() if v["home"]][0]
                a = [v for v in sides.values() if not v["home"]][0]
                tot["espn_games"] += 1
                g = [v for (hs, as_, hn), v in games.items() if hs == h["score"] and as_ == a["score"] and
                     (hn.split()[0].lower() in h["name"].lower() or h["name"].split()[0].lower() in hn.lower())]
                if len(g) != 1:
                    continue
                g = g[0]
                tot["matched"] += 1
                for s, tid in ((h, g["home_team_id"]), (a, g["away_team_id"])):
                    x = tg[(g["game_id"], tid)]
                    tot["team_games"] += 1
                    tot["shots_eq"] += int(round(x["shots"]) == s["p"]["totalShots"])
                    tot["sot_eq"] += int(round(x["shots_on_target"]) == s["p"]["shotsOnTarget"])
                    tot["goals_eq"] += int(round(x["goals"]) == s["p"]["totalGoals"])
                    tot["espn_team_shots_eq"] += int(s.get("team_shots", -1) == s["p"]["totalShots"])
                    tot["shot_gap"] += abs(round(x["shots"]) - s["p"]["totalShots"])
                    tot["asa_minutes"] += x["minutes_played"]
                    tot["asa_players"] += x["n"]
                    tot["espn_app"] += s["p"]["appearances"]
                    tot["espn_ast"] += s["p"]["goalAssists"]
                    tot["asa_ast"] += x["primary_assists"]
        tg_n = max(tot["team_games"], 1)
        say(f"  {sea}: ESPN games {tot['espn_games']}, joined to ASA {tot['matched']} | per team-game: shots ESPN-players = "
            f"ASA {tot['shots_eq']}/{tot['team_games']} (mean abs gap {tot['shot_gap'] / tg_n:.2f}), SOT {tot['sot_eq']}/"
            f"{tot['team_games']}, goals {tot['goals_eq']}/{tot['team_games']}; ESPN player sum = ESPN team shots "
            f"{tot['espn_team_shots_eq']}/{tot['team_games']} | players used: ESPN {tot['espn_app'] / tg_n:.1f}, ASA "
            f"{tot['asa_players'] / tg_n:.1f} per team-game; ASA minutes per team-game {tot['asa_minutes'] / tg_n:.0f} | "
            f"assists ESPN {tot['espn_ast']:.0f} vs ASA primary {tot['asa_ast']:.0f}")


def asa_coverage():
    say("\nASA per-player per-game coverage (rows, games, mean minutes per team-game) by season")
    for y in (2013, 2016, 2020, 2023, 2026):
        # the API caps responses at 10,000 rows: page by month
        rows = []
        biggest = 0
        for mth in range(1, 13):
            s = f"{y}-{mth:02d}-01"
            e = (pd.Timestamp(s) + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
            part = get(f"https://app.americansocceranalysis.com/api/v1/mls/players/xgoals?split_by_games=true&"
                       f"start_date={s}&end_date={e}", f"asa_pl_{y}_{mth:02d}.json")
            if isinstance(part, list):
                rows += part
                biggest = max(biggest, len(part))
        games = {r["game_id"] for r in rows}
        mins = sum(r["minutes_played"] for r in rows)
        say(f"  {y}: {len(rows)} player-game rows, {len(games)} games, {mins / max(2 * len(games), 1):.0f} minutes per "
            f"team-game, largest month page {biggest} rows (cap 10,000)")


def main():
    epl()
    mls()
    asa_coverage()
    (OUT / "data_check_players.txt").write_text("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()

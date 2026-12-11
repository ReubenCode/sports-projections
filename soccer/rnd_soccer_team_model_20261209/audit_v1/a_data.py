"""Audit: independent rebuild of the match table from the raw cached files (not using the study's code)."""
import glob, json, os, sys
import numpy as np, pandas as pd
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v1", "cache")
CODES = {"E0": "EPL", "SP1": "LaLiga", "D1": "Bundesliga", "I1": "SerieA", "F1": "Ligue1"}


def build():
    rows = []
    for code, lg in CODES.items():
        for f in sorted(glob.glob(f"{C}/fd/{code}_*.csv")):
            ss = os.path.basename(f).split("_")[1][:4]
            season = f"20{ss[:2]}-{ss[2:]}"
            d = pd.read_csv(f, encoding="latin-1", on_bad_lines="skip")
            d = d.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
            dt = pd.to_datetime(d["Date"], format="%d/%m/%Y", errors="coerce").fillna(
                pd.to_datetime(d["Date"], format="%d/%m/%y", errors="coerce"))
            for h, a, hg, ag, t in zip(d.HomeTeam, d.AwayTeam, d.FTHG, d.FTAG, dt):
                rows.append((lg, season, t, h.strip(), a.strip(), int(hg), int(ag), np.nan, np.nan))
    teams = {t["team_id"]: t["team_name"] for t in json.load(open(f"{C}/asa/teams.json"))}
    for y in range(2013, 2027):
        g = json.load(open(f"{C}/asa/games_{y}.json"))
        x = {a["game_id"]: a for a in json.load(open(f"{C}/asa/xgoals_{y}.json"))}
        for a in g:
            if a["status"] != "FullTime" or a["knockout_game"]:
                continue
            ts = pd.Timestamp(a["date_time_utc"].replace(" UTC", ""))
            local = (ts - pd.Timedelta(hours=8)).normalize()  # independent rule: UTC-8 calendar date
            if y == 2020 and pd.Timestamp("2020-07-08") <= local <= pd.Timestamp("2020-08-11"):
                continue
            xx = x[a["game_id"]]
            rows.append(("MLS", str(y), local, teams[a["home_team_id"]], teams[a["away_team_id"]], a["home_score"],
                         a["away_score"], xx["home_team_xgoals"], xx["away_team_xgoals"]))
    df = pd.DataFrame(rows, columns=["league", "season", "date", "home", "away", "hg", "ag", "hxg", "axg"])
    return df.sort_values(["league", "date", "home"]).reset_index(drop=True)


if __name__ == "__main__":
    mine = build()
    th = pd.read_csv(f"{C}/matches.csv.gz", parse_dates=["date"], dtype={"season": str})
    print("mine", len(mine), "theirs", len(th))
    print(mine.groupby("league").size().to_dict(), th.groupby("league").size().to_dict())
    k = ["league", "season", "home", "away", "hg", "ag"]
    m = mine.merge(th, on=k, how="outer", suffixes=("_m", "_t"), indicator=True)
    print(m["_merge"].value_counts().to_dict())
    both = m[m["_merge"] == "both"]
    dd = (both.date_m - both.date_t).dt.days
    print("date diffs (days):", dd.value_counts().to_dict())
    print(m[m["_merge"] != "both"].head(10))

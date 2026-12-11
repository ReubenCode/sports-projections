"""Audit: independent spot-check of the ASA vs ESPN MLS player-data claim on 10+ games (cached raw files).
Compares, per team-game, ESPN roster player stats with ASA per-player rows as SORTED VECTORS (name-free join), plus sums,
and checks ASA's goals against the game score from the games endpoint."""
import glob, json, os
import numpy as np, pandas as pd
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "v1", "cache")
D = f"{C}/datacheck"
teams = {t["team_id"]: t["team_name"] for t in json.load(open(f"{C}/asa/teams.json"))}
games = {}
for f in glob.glob(f"{C}/asa/games_*.json"):
    for g in json.load(open(f)):
        games[g["game_id"]] = g
pl = {}
for f in glob.glob(f"{D}/asa_pl_*.json"):
    for r in json.load(open(f)):
        pl[(r["game_id"], r["player_id"])] = r
by_game = {}
for (gid, pid), r in pl.items():
    by_game.setdefault(gid, []).append(r)


def norm(s):
    return set(w for w in s.lower().replace(".", "").split() if w not in ("fc", "sc", "cf", "city", "united"))


rows = []
for f in sorted(glob.glob(f"{D}/espn_usa.1_*.json")):
    e = json.load(open(f))
    comp = e["header"]["competitions"][0]
    dt = pd.Timestamp(comp["date"].replace("Z", "")).tz_localize(None)
    sc = {c["homeAway"]: (c["team"]["displayName"], int(c.get("score") or 0)) for c in comp["competitors"]}
    cand = [g for g in games.values() if abs((pd.Timestamp(g["date_time_utc"].replace(" UTC", "")) - dt).total_seconds()) < 3 * 3600
            and g["home_score"] == sc["home"][1] and g["away_score"] == sc["away"][1]
            and norm(teams[g["home_team_id"]]) & norm(sc["home"][0])]
    if len(cand) != 1:
        rows.append(dict(file=os.path.basename(f), note=f"no unique ASA game ({len(cand)})"))
        continue
    g = cand[0]
    if g["game_id"] not in by_game:
        rows.append(dict(file=os.path.basename(f), note="ASA player rows not cached for this game"))
        continue
    res = dict(file=os.path.basename(f), date=str(dt.date()), match=f"{sc['home'][0]} {sc['home'][1]}-{sc['away'][1]} {sc['away'][0]}", ok_all=True)
    for side, tid in (("home", g["home_team_id"]), ("away", g["away_team_id"])):
        ro = [r for r in e["rosters"] if r["homeAway"] == side][0]["roster"]
        es = [{k: {s["name"]: s.get("value") or 0 for s in p.get("stats", [])}.get(k, 0) for k in ("totalShots", "shotsOnTarget", "totalGoals", "appearances")} for p in ro]
        es = [x for x in es if x["appearances"]]
        ap = [r for r in by_game[g["game_id"]] if r["team_id"] == tid]
        ap = [r for r in ap if r["minutes_played"] > 0]
        sh_e = sorted([x["totalShots"] for x in es], reverse=True)
        sh_a = sorted([r["shots"] for r in ap], reverse=True)
        go_e = sum(x["totalGoals"] for x in es)
        go_a = sum(r["goals"] for r in ap)
        n = max(len(sh_e), len(sh_a))
        same_vec = sh_e + [0] * (n - len(sh_e)) == sh_a + [0] * (n - len(sh_a))
        sot_same = sorted([x["shotsOnTarget"] for x in es]) == sorted([r["shots_on_target"] for r in ap])
        res[f"{side}_shots E/A"] = f"{sum(sh_e)}/{sum(sh_a)}"
        res[f"{side}_vec_same"] = same_vec
        res[f"{side}_sot_vec_same"] = sot_same
        res[f"{side}_goals E/A/score"] = f"{go_e}/{go_a}/{g[side + '_score']}"
        res[f"{side}_players E/A"] = f"{len(es)}/{len(ap)}"
        res[f"{side}_minutes_A"] = int(sum(r["minutes_played"] for r in ap))
        res[f"{side}_goals_same"] = bool(go_e == go_a)
        res["ok_all"] &= bool(same_vec and sot_same and go_e == go_a)
    rows.append(res)
df = pd.DataFrame(rows)
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 60)
usable = df[df.get("ok_all").notna()] if "ok_all" in df else df
print(f"ESPN games cached: {len(df)}; with a unique ASA game and cached ASA player rows: {len(usable)}")
print("games where every check agrees (shot vector, SOT vector, ESPN goals = ASA goals):", int(usable.ok_all.sum()), "of", len(usable))
sel = usable.sort_values("date").groupby(usable.date.str[:4]).head(2)  # 2 per season
print(sel.drop(columns=["file"]).to_string(index=False))
usable = usable.assign(season=usable.date.str[:4])
tab = usable.groupby("season").agg(games=("ok_all", "size"), all_agree=("ok_all", "sum"),
    shots_vec_diff=("home_vec_same", lambda x: 0), )
sv = usable.assign(team_games=2, sv=lambda d: (~d.home_vec_same.astype(bool)).astype(int) + (~d.away_vec_same.astype(bool)).astype(int),
                   so=lambda d: (~d.home_sot_vec_same.astype(bool)).astype(int) + (~d.away_sot_vec_same.astype(bool)).astype(int),
                   gl=lambda d: (~d.home_goals_same.astype(bool)).astype(int) + (~d.away_goals_same.astype(bool)).astype(int)).groupby("season")[["team_games", "sv", "so", "gl"]].sum()
sv["games"] = usable.groupby("season").size()
print("\nBy season (team-games): shot vector differs / SOT vector differs / goals differ")
print(sv.to_string())
print("\nDisagreements:")
print(usable[~usable.ok_all.astype(bool)].drop(columns=["file"]).to_string(index=False))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out/players_spotcheck.txt"), "w").write(
    f"ESPN games cached: {len(df)}; usable {len(usable)}; all-agree {int(usable.ok_all.sum())}\nBy season (team-games): shot vector differs / SOT vector differs / goals differ\n" + sv.to_string() + "\n" + sel.drop(columns=["file"]).to_string(index=False) +
    "\n\nDisagreements:\n" + usable[~usable.ok_all.astype(bool)].drop(columns=["file"]).to_string(index=False) + "\n")

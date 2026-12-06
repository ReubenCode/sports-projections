"""Shared bits for build_2027_hitters.py / build_2027_pitchers.py: team of record, missed-2026 list, JSON writer."""
import csv, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(REPO, "mlb-app", "src", "app", "research", "mlb", "_data")


def team_abbr():
    return {r["name"]: r["abbr"] for r in csv.DictReader(open(os.path.join(HERE, "teams_2026.csv")))}


def multi_team(group):
    """player_id -> (last team abbr, stints string, set of team abbrs) for 2026 multi-team players (fetch_2026_teams.py)."""
    out = {}
    for r in csv.DictReader(open(os.path.join(HERE, "multi_team_2026.csv"))):
        if r["group"] == group:
            teams = {s.split(":")[0] for s in r["stints"].split(";") if s}
            out[int(r["player_id"])] = (r["last_team"], r["stints"].replace(";", ", ").replace(":", " "), teams)
    return out


def missed_2026(group):
    """player_id set: active players who missed all of 2026 after a real 2025 (fetch_missed_2026.py)."""
    return {int(r["player_id"]) for r in csv.DictReader(open(os.path.join(HERE, "missed_2026_active.csv")))
            if r["group"] == group and r["active"] == "True"}


def team_of_record(pid, csv_team, abbr, multi):
    """(2026 team abbr, stints text or '', set of 2026 teams)."""
    if re.fullmatch(r"\dTM", str(csv_team)):
        last, stints, teams = multi[pid]
        return last, stints, teams
    a = abbr[csv_team]
    return a, "", {a}


def r(x, n):
    return None if x is None or x != x else round(float(x), n)


def write(name, payload):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    with open(path, "w") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print("wrote", path, os.path.getsize(path), "bytes")

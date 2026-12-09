"""Extract PA-ending rows from the raw per-day Statcast files (~/sql_practice/statcast/<year>/*.csv.gz) into one file per season:
~/sql_practice/statcast_events/<year>.csv.gz (outside the repo; never committed). Usage: extract.py first_year last_year
Keeps only rows with a non-blank `events` (the pitch that ended the PA). No statistic is computed here."""
import glob, os, sys
import pandas as pd

SRC = os.path.expanduser("~/sql_practice/statcast")
DST = os.path.expanduser("~/sql_practice/statcast_events")
COLS = ["game_date", "game_pk", "at_bat_number", "batter", "stand", "events", "des", "bb_type", "hit_location", "launch_speed",
        "launch_angle", "hc_x", "hc_y", "estimated_ba_using_speedangle", "estimated_woba_using_speedangle", "woba_value", "woba_denom",
        "babip_value", "launch_speed_angle", "if_fielding_alignment", "game_type"]
clean = lambda c: c.lstrip("﻿").strip('"')


def main():
    y0, y1 = int(sys.argv[1]), int(sys.argv[2])
    os.makedirs(DST, exist_ok=True)
    for y in range(y0, y1 + 1):
        parts = []
        for f in sorted(glob.glob(os.path.join(SRC, str(y), "*.csv.gz"))):
            d = pd.read_csv(f, usecols=lambda c: clean(c) in COLS, low_memory=False)
            d.columns = [clean(c) for c in d.columns]
            parts.append(d[d.events.notna()])
        e = pd.concat(parts, ignore_index=True)
        n0 = len(e)
        e = e.drop_duplicates(["game_pk", "at_bat_number"])           # one row per PA
        e["bunt"] = e.des.fillna("").str.contains("bunt", case=False)
        e = e.drop(columns=["des"])
        e.to_csv(os.path.join(DST, "%d.csv.gz" % y), index=False)
        print(y, "days", len(parts), "PA rows", len(e), "dupes dropped", n0 - len(e), "game types", e.game_type.value_counts().to_dict(),
              flush=True)


if __name__ == "__main__":
    main()

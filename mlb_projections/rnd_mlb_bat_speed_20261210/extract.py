"""Slim the raw per-day Statcast pitch files (~/sql_practice/statcast/<year>/*.csv.gz) for the bat-tracking seasons into one
parquet per season: ~/sql_practice/statcast_slim/<year>.parquet (outside the repo; never committed). Regular season only,
one row per pitch (deduplicated on game_pk + at_bat_number + pitch_number). No statistic is computed here.

Usage:
  nice -n 10 python extract.py 2023 2026          # build the slim files (DuckDB, 2 threads)
  nice -n 10 python extract.py --coverage          # structural coverage of the bat-tracking columns (counts only)
"""
import glob, os, sys
import duckdb

SRC = os.path.expanduser("~/sql_practice/statcast")
DST = os.path.expanduser("~/sql_practice/statcast_slim")
COLS = ["game_date", "game_pk", "at_bat_number", "pitch_number", "batter", "stand", "events", "description", "des", "type",
        "bb_type", "game_type", "launch_speed", "launch_angle", "launch_speed_angle", "estimated_woba_using_speedangle",
        "woba_value", "woba_denom", "bat_speed", "swing_length", "attack_angle", "attack_direction", "swing_path_tilt", "age_bat"]
NUM = {"game_pk": "BIGINT", "at_bat_number": "INTEGER", "pitch_number": "INTEGER", "batter": "BIGINT", "launch_speed": "DOUBLE",
       "launch_angle": "DOUBLE", "launch_speed_angle": "INTEGER", "estimated_woba_using_speedangle": "DOUBLE", "woba_value": "DOUBLE",
       "woba_denom": "DOUBLE", "bat_speed": "DOUBLE", "swing_length": "DOUBLE", "attack_angle": "DOUBLE",
       "attack_direction": "DOUBLE", "swing_path_tilt": "DOUBLE", "age_bat": "DOUBLE"}


def con():
    c = duckdb.connect()
    c.execute("SET threads=2; SET memory_limit='2GB'; SET preserve_insertion_order=false; SET temp_directory='" + os.environ.get("DUCKDB_TMP", "duckdb_tmp") + "';")
    return c


def build(y0, y1):
    os.makedirs(DST, exist_ok=True)
    c = con()
    for y in range(y0, y1 + 1):
        src = os.path.join(SRC, str(y), "*.csv.gz")
        # all_varchar + union_by_name: the day files' column sets drift a little across seasons; cast explicitly below.
        # The first header cell carries a UTF-8 BOM ("﻿pitch_type"); pitch_type is not used.
        sel = ", ".join(("TRY_CAST(NULLIF(%s, '') AS %s) AS %s" % (k, NUM[k], k)) if k in NUM else ("NULLIF(%s, '') AS %s" % (k, k))
                        for k in COLS)
        out = os.path.join(DST, "%d.parquet" % y)
        # One day file at a time into a table (a single read_csv over ~180 files with union_by_name ran out of the 2 GB cap),
        # then dedupe + write. Day files with no games are stored as <date>.empty and are not matched by the glob.
        files = sorted(glob.glob(src))
        c.execute("DROP TABLE IF EXISTS p")
        for i, fn in enumerate(files):
            q = f"SELECT {sel} FROM read_csv('{fn}', all_varchar=true, header=true) WHERE game_type = 'R'"
            c.execute(("CREATE TABLE p AS " if i == 0 else "INSERT INTO p ") + q)
        c.execute(f"""
            COPY (SELECT * EXCLUDE (rn) FROM (
                    SELECT *, ROW_NUMBER() OVER (PARTITION BY game_pk, at_bat_number, pitch_number ORDER BY game_date) AS rn FROM p
                  ) WHERE rn = 1) TO '{out}' (FORMAT parquet)""")
        dup = c.execute("SELECT COUNT(*) FROM p").fetchone()[0]
        n = c.execute(f"SELECT COUNT(*), COUNT(DISTINCT game_date), MIN(game_date), MAX(game_date) FROM '{out}'").fetchone()
        print(y, "files", len(files), "pitches", n[0], "duplicates dropped", dup - n[0], "days", n[1], n[2], "->", n[3], flush=True)


SWING = ("'swinging_strike','swinging_strike_blocked','foul','foul_tip','hit_into_play','foul_bunt','missed_bunt','bunt_foul_tip',"
         "'swinging_pitchout','foul_pitchout'")


def coverage():
    """Counts only: how many swings carry bat tracking, by season and month; columns present by season. No outcomes."""
    c = con()
    for y in range(2023, 2027):
        f = os.path.join(DST, "%d.parquet" % y)
        r = c.execute(f"""
            SELECT COUNT(*) FILTER (WHERE description IN ({SWING})) AS swings,
                   COUNT(*) FILTER (WHERE description IN ({SWING}) AND bat_speed IS NOT NULL) AS swings_bs,
                   COUNT(*) FILTER (WHERE description NOT IN ({SWING}) AND bat_speed IS NOT NULL) AS nonswing_bs,
                   COUNT(*) FILTER (WHERE swing_length IS NOT NULL) AS sl,
                   COUNT(*) FILTER (WHERE attack_angle IS NOT NULL) AS aa,
                   COUNT(*) FILTER (WHERE swing_path_tilt IS NOT NULL) AS tilt,
                   MIN(game_date) FILTER (WHERE bat_speed IS NOT NULL) AS first_bs
            FROM '{f}'""").fetchone()
        print(y, dict(zip(["swings", "swings_with_bat_speed", "non_swings_with_bat_speed", "swing_length", "attack_angle",
                           "swing_path_tilt", "first_date_bat_speed"], r)))
        rows = c.execute(f"""
            SELECT substr(game_date, 1, 7) AS m, COUNT(*) AS swings, ROUND(AVG((bat_speed IS NOT NULL)::INT), 3) AS share_bs,
                   ROUND(AVG((attack_angle IS NOT NULL)::INT), 3) AS share_aa
            FROM '{f}' WHERE description IN ({SWING}) GROUP BY 1 ORDER BY 1""").fetchall()
        print("   by month (month, swings, share with bat_speed, share with attack_angle):", rows)
        rows = c.execute(f"""SELECT description, COUNT(*) FROM '{f}' WHERE bat_speed IS NOT NULL GROUP BY 1 ORDER BY 2 DESC""").fetchall()
        print("   rows with bat_speed by description:", rows)


if __name__ == "__main__":
    if sys.argv[1] == "--coverage":
        coverage()
    else:
        build(int(sys.argv[1]), int(sys.argv[2]))

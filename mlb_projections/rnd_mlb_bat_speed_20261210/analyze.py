"""MLB bat speed study (PREREG.md, hash in PREREG.sha256). Every statistic in RESULTS.md comes from this file.

Inputs (outside the repo): ~/sql_practice/statcast_slim/<2023..2026>.parquet (extract.py), ~/sql_practice/mlb/mlb_hitting.csv.
Outputs: out/player_seasons.csv, out/q1_r.csv, out/q1_cutoffs.csv, out/q2_test.csv, out/q3.csv, out/results.txt (full printout).

Usage: nice -n 10 python analyze.py            # the real run
       nice -n 10 python analyze.py --smoke    # every player-season row's stats permuted within season (no real result visible)
"""
import os, sys
import duckdb
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SLIM = os.path.expanduser("~/sql_practice/statcast_slim")
HIT = os.path.expanduser("~/sql_practice/mlb/mlb_hitting.csv")
SEASONS = [2023, 2024, 2025, 2026]
B = 2000
SEED = 7
SMOKE = "--smoke" in sys.argv
LINES = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LINES.append(s)


# ---------------------------------------------------------------- player-season table
SWING = ("'swinging_strike','swinging_strike_blocked','foul','foul_tip','hit_into_play','swinging_pitchout','foul_pitchout'")


def build_player_seasons():
    c = duckdb.connect()
    c.execute("SET threads=2; SET memory_limit='2GB';")
    files = ", ".join("'%s'" % os.path.join(SLIM, "%d.parquet" % y) for y in SEASONS)
    c.execute(f"""
      CREATE TEMP VIEW p AS SELECT *, CAST(substr(game_date, 1, 4) AS INTEGER) AS season FROM read_parquet([{files}]);
      CREATE TEMP VIEW sw AS                       -- tracked, non-bunt swings (bunt descriptions are not in SWING)
        SELECT season, batter, bat_speed, swing_length, attack_angle, swing_path_tilt, launch_speed
        FROM p WHERE description IN ({SWING}) AND bat_speed IS NOT NULL
          AND NOT (description = 'hit_into_play' AND coalesce(des, '') ILIKE '%bunt%');
      CREATE TEMP VIEW q10 AS SELECT season, batter, quantile_cont(bat_speed, 0.10) AS q10, COUNT(*) AS n_tracked
        FROM sw GROUP BY ALL;
      CREATE TEMP VIEW comp AS                     -- Savant: fastest 90% of swings, plus any 60+ mph swing with 90+ mph EV
        SELECT sw.* FROM sw JOIN q10 USING (season, batter)
        WHERE sw.bat_speed >= q10.q10 OR (sw.bat_speed >= 60 AND coalesce(sw.launch_speed, 0) >= 90);
    """)
    bs = c.execute("""
      SELECT season, batter AS player_id, COUNT(*) AS n_comp, AVG(bat_speed) AS bs,
             VAR_SAMP(bat_speed) / COUNT(*) AS e2, AVG((bat_speed >= 75)::INT) AS fast_rate,
             AVG(swing_length) AS swing_length, AVG(attack_angle) AS attack_angle, AVG(swing_path_tilt) AS tilt
      FROM comp GROUP BY ALL""").df()
    nt = c.execute("SELECT season, batter AS player_id, n_tracked FROM q10").df()
    bbe = c.execute("""
      SELECT season, batter AS player_id, COUNT(*) AS n_bbe, AVG(launch_speed) AS ev, quantile_cont(launch_speed, 0.9) AS ev90,
             AVG((launch_speed >= 95)::INT) AS hard_hit, AVG(coalesce(launch_speed_angle = 6, false)::INT) AS barrel,
             AVG(estimated_woba_using_speedangle) AS xwobacon
      FROM p WHERE type = 'X' AND launch_speed IS NOT NULL GROUP BY ALL""").df()
    h = pd.read_csv(HIT)
    h = h[h.season.isin(SEASONS) & (h.level == "MLB")]
    assert not h.duplicated(["season", "player_id"]).any(), "duplicate player-season in mlb_hitting.csv"
    h = h.assign(iso=(h.doubles + 2 * h.triples + 3 * h.hr) / h.ab.where(h.ab > 0), hr_pa=h.hr / h.pa.where(h.pa > 0))
    h = h[["season", "player_id", "name", "age", "pa", "ab", "iso", "hr_pa"]]
    d = h.merge(bs, on=["season", "player_id"], how="left").merge(nt, on=["season", "player_id"], how="left") \
         .merge(bbe, on=["season", "player_id"], how="left")
    d[["n_comp", "n_tracked", "n_bbe"]] = d[["n_comp", "n_tracked", "n_bbe"]].fillna(0).astype(int)
    unmatched = len(bs) - len(bs.merge(h, on=["season", "player_id"]))
    say("player-season rows (MLB season lines 2023-26):", len(d), "| bat-speed player-seasons with no season line:", unmatched)
    for y in SEASONS:
        s = d[d.season == y]
        say("  %d: hitters with PA>=300 %d, of them n_comp>=150 %d; median n_comp (PA>=300) %d, median BBE %d" % (
            y, (s.pa >= 300).sum(), ((s.pa >= 300) & (s.n_comp >= 150)).sum(), s[s.pa >= 300].n_comp.median(),
            s[s.pa >= 300].n_bbe.median()))
    return d


STATS = ["bs", "ev", "hard_hit", "barrel", "iso", "ev90", "hr_pa", "xwobacon", "fast_rate", "swing_length", "attack_angle", "tilt"]


def smoke_permute(d):
    rng = np.random.default_rng(99)
    d = d.copy()
    for y in SEASONS:
        m = (d.season == y).values
        idx = np.where(m)[0]
        perm = rng.permutation(idx)
        for col in STATS + ["e2"]:
            d.loc[idx, col] = d.loc[perm, col].values
    return d


# ---------------------------------------------------------------- bootstrap helper
def boot_groups(ids):
    """For a player-id array, return a function giving resampled row indices (all of a player's rows move together)."""
    ids = np.asarray(ids)
    uniq, inv = np.unique(ids, return_inverse=True)
    rows = [np.where(inv == k)[0] for k in range(len(uniq))]
    rng = np.random.default_rng(SEED)

    def draw():
        pick = rng.integers(0, len(uniq), len(uniq))
        return np.concatenate([rows[k] for k in pick])
    return draw


def ci(a):
    a = np.asarray(a, float)
    a = a[~np.isnan(a)]
    return np.percentile(a, 2.5), np.percentile(a, 97.5)


def rcorr(a, b):
    """Pearson r over rows where both values are present (same rule as pandas .corr)."""
    m = ~(np.isnan(a) | np.isnan(b))
    return np.corrcoef(a[m], b[m])[0, 1] if m.sum() > 2 else np.nan


def pairs(d, y1, gap=1):
    a = d[d.season == y1]
    b = d[d.season == y1 + gap]
    return a.merge(b, on="player_id", suffixes=("_1", "_2"))


# ---------------------------------------------------------------- Q1
def q1(d):
    say("\n== Q1 year-to-year r (Pearson, year one vs year two) ==")
    P = {y: pairs(d, y) for y in (2023, 2024, 2025)}
    out = []

    def pop(df, pa, nc):
        return df[(df.pa_1 >= pa) & (df.pa_2 >= pa) & (df.n_comp_1 >= nc) & (df.n_comp_2 >= nc)]

    sets = {"2024-25+2025-26 (primary)": pd.concat([P[2024], P[2025]]), "2023-24": P[2023], "2024-25": P[2024], "2025-26": P[2025],
            "all three pooled": pd.concat([P[2023], P[2024], P[2025]])}
    main = ["bs", "ev", "hard_hit", "barrel", "iso"]
    for name, df in sets.items():
        x = pop(df, 300, 150).reset_index(drop=True)
        rs = {s: x["%s_1" % s].corr(x["%s_2" % s]) for s in STATS}
        draw = boot_groups(x.player_id)
        bt = {s: [] for s in STATS}
        bd = {s: [] for s in main[1:]}
        for _ in range(B):
            i = draw()
            xx = x.iloc[i]
            r = {s: rcorr(xx["%s_1" % s].values, xx["%s_2" % s].values) for s in STATS}
            for s in STATS:
                bt[s].append(r[s])
            for s in main[1:]:
                bd[s].append(r["bs"] - r[s])
        say("\n%s: PA>=300 and n_comp>=150 both seasons, pairs %d, players %d" % (name, len(x), x.player_id.nunique()))
        for s in STATS:
            lo, hi = ci(bt[s])
            row = dict(set=name, stat=s, pairs=len(x), r=rs[s], lo=lo, hi=hi)
            if s in bd:
                dl, dh = ci(bd[s])
                row.update(r_bs_minus=rs["bs"] - rs[s], diff_lo=dl, diff_hi=dh)
            out.append(row)
            say("  %-13s r %.3f [%.3f, %.3f]%s" % (s, rs[s], lo, hi, (
                "   r(BS) - r = %+.3f [%+.3f, %+.3f]" % (row["r_bs_minus"], row["diff_lo"], row["diff_hi"]) if s in bd else "")))
    pd.DataFrame(out).to_csv(os.path.join(OUT, "q1_r.csv"), index=False)

    # cutoff tables (primary pairs)
    df = sets["2024-25+2025-26 (primary)"]
    cut = []
    say("\nCutoffs (primary pairs): PA both seasons, with n_comp >= 100 both seasons as a floor")
    for pa in (200, 300, 400, 500):
        x = pop(df, pa, 100)
        r = {s: x["%s_1" % s].corr(x["%s_2" % s]) for s in STATS}
        cut.append(dict(rule="PA>=%d" % pa, pairs=len(x), **r))
        say("  PA>=%d pairs %4d | " % (pa, len(x)) + " ".join("%s %.2f" % (s, r[s]) for s in STATS))
    say("Bat speed alone by competitive swings both seasons (no PA rule)")
    for nc in (100, 200, 300, 400):
        x = pop(df, 0, nc)
        r = x.bs_1.corr(x.bs_2)
        cut.append(dict(rule="n_comp>=%d" % nc, pairs=len(x), bs=r))
        say("  n_comp>=%d pairs %4d | bs r %.3f" % (nc, len(x), r))
    pd.DataFrame(cut).to_csv(os.path.join(OUT, "q1_cutoffs.csv"), index=False)
    x = pop(df, 300, 150)
    say("Primary population means (year one): bs %.2f mph (sd %.2f), ev %.2f (sd %.2f), sqrt(mean e2) %.3f mph, n_comp median %d, n_bbe median %d"
        % (x.bs_1.mean(), x.bs_1.std(), x.ev_1.mean(), x.ev_1.std(), np.sqrt(x.e2_1.mean()), x.n_comp_1.median(), x.n_bbe_1.median()))


# ---------------------------------------------------------------- Q2
MODELS = {"A": ["ev"], "B": ["bs"], "C": ["ev", "bs"], "D": ["@"], "E": ["@", "ev"], "F": ["@", "ev", "bs"], "G": ["ev90"],
          "H": ["barrel"], "I": ["ev90", "bs"]}
COMPARE = [("B", "A", "bat speed vs EV (PRIMARY for ISO)"), ("C", "A", "EV + bat speed vs EV"),
           ("F", "E", "own stat + EV + bat speed vs own stat + EV"), ("I", "G", "EV90 + bat speed vs EV90")]
TARGETS = ["iso", "hr_pa", "xwobacon"]


def q2_pop(d, y):
    x = pairs(d, y)
    x = x[(x.pa_1 >= 300) & (x.pa_2 >= 300) & (x.n_comp_1 >= 150)]
    return x.reset_index(drop=True)


def design(x, cols, target):
    cols = [target if c == "@" else c for c in cols]
    return np.column_stack([np.ones(len(x))] + [x["%s_1" % c].values for c in cols])


def fit(train, cols, target):
    m = train.dropna(subset=["%s_1" % (target if c == "@" else c) for c in cols] + ["%s_2" % target])
    beta, *_ = np.linalg.lstsq(design(m, cols, target), m["%s_2" % target].values, rcond=None)
    return beta, len(m)


def q2(d):
    say("\n== Q2 next-year power: bat speed vs exit velocity (fit 2024->25, test 2025->26 once) ==")
    tr = q2_pop(d, 2024)
    te = q2_pop(d, 2025)
    old = q2_pop(d, 2023)
    trpool = pd.concat([q2_pop(d, 2023), tr]).reset_index(drop=True)
    say("pairs: train 2024->25 %d, test 2025->26 %d, secondary 2023->24 %d, pooled train 2023-25 %d" % (len(tr), len(te), len(old), len(trpool)))
    rows = []
    for setname, train, test in [("primary: fit 24->25, test 25->26", tr, te), ("secondary: fit 24->25, test 23->24", tr, old),
                                 ("secondary: fit 23->24+24->25, test 25->26", trpool, te), ("in-sample: fit+eval 24->25", tr, tr)]:
        say("\n[%s]" % setname)
        for t in TARGETS:
            cols_all = sorted({("%s_1" % (t if c == "@" else c)) for m in MODELS.values() for c in m}) + ["%s_2" % t]
            tt = test.dropna(subset=cols_all).reset_index(drop=True)
            trn = train.dropna(subset=cols_all)
            pred, err = {}, {}
            for k, cols in MODELS.items():
                beta, _ = fit(trn, cols, t)
                pred[k] = design(tt, cols, t) @ beta
                err[k] = pred[k] - tt["%s_2" % t].values
            y = tt["%s_2" % t].values

            def brm(e):
                return np.sqrt(np.mean((e - e.mean()) ** 2))
            say("  target %s (n test %d): " % (t, len(tt)) + "; ".join(
                "%s bias-rm RMSE %.5f raw %.5f r %.3f" % (k, brm(err[k]), np.sqrt(np.mean(err[k] ** 2)), np.corrcoef(pred[k], y)[0, 1])
                for k in MODELS))
            rng = np.random.default_rng(SEED)
            n = len(tt)
            draws = [rng.integers(0, n, n) for _ in range(B)]
            for a, b, label in COMPARE:
                diff = brm(err[a]) - brm(err[b])
                bt = np.array([brm(err[a][i]) - brm(err[b][i]) for i in draws])
                lo, hi = ci(bt)
                rel = diff / brm(err[b])
                verdict = "PASS" if hi < 0 else ("worse" if lo > 0 else "tie")
                say("    %s - %s (%s): RMSE diff %+.5f [%+.5f, %+.5f] (%+.1f%% of %s) -> %s" % (a, b, label, diff, lo, hi, 100 * rel, b, verdict))
                rows.append(dict(set=setname, target=t, n=n, new=a, base=b, label=label, rmse_new=brm(err[a]), rmse_base=brm(err[b]),
                                 diff=diff, lo=lo, hi=hi, rel_pct=100 * rel, verdict=verdict,
                                 r_new=np.corrcoef(pred[a], y)[0, 1], r_base=np.corrcoef(pred[b], y)[0, 1]))
            if setname.startswith("primary"):
                for k in ("A", "B"):
                    beta, nn = fit(trn, MODELS[k], t)
                    say("    fit %s on train (n %d): intercept %.4f slope %.5f" % (k, nn, beta[0], beta[1]))
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "q2_test.csv"), index=False)
    x = te
    say("\nTest pair context: r(BS_t, EV_t) %.3f; r(BS_t, ISO_t) %.3f; r(EV_t, ISO_t) %.3f" % (
        x.bs_1.corr(x.ev_1), x.bs_1.corr(x.iso_1), x.ev_1.corr(x.iso_1)))


# ---------------------------------------------------------------- Q3
def q3_stats(x, agegroup=False):
    x = x.copy()
    x["d1"] = x.bs_t - x.bs_p
    x["d2"] = x.bs_n - x.bs_t
    keys = ["trip"] + (["ageg"] if agegroup else [])
    for c in ("d1", "d2"):
        x[c] = x[c] - x.groupby(keys)[c].transform("mean")
    v1 = x.d1.var(ddof=0)
    slope = np.cov(x.d2, x.d1, ddof=0)[0, 1] / v1
    k_obs = 1 + slope
    e2t, e2p = x.e2_t.mean(), x.e2_p.mean()
    k_noise = 1 - e2t / v1
    k_trans = 1 - (v1 + e2t - e2p) / (2 * v1)
    real = 1 - (e2t + e2p) / v1
    phi = (k_obs - k_trans) / (k_noise - k_trans)
    add = x[x.d1 >= 1.0]
    drop = x[x.d1 <= -1.0]
    return dict(n=len(x), sd_d1=np.sqrt(v1), sd_noise_t=np.sqrt(e2t), sd_noise_p=np.sqrt(e2p), slope_d2_d1=slope, k_obs=k_obs,
                k_noise=k_noise, k_trans=k_trans, real_share=real, phi=phi,
                add_n=len(add), add_d1=add.d1.mean(), add_d2=add.d2.mean(), add_kept=(add.d1.mean() + add.d2.mean()) / add.d1.mean(),
                drop_n=len(drop), drop_d1=drop.d1.mean(), drop_d2=drop.d2.mean(),
                drop_kept=(drop.d1.mean() + drop.d2.mean()) / drop.d1.mean())


def q3(d):
    say("\n== Q3 do added mph stay? (n_comp >= 150 in all three seasons) ==")
    trips = []
    for y in (2023, 2024):
        a, b, c = (d[d.season == y + k][["player_id", "name", "age", "bs", "e2", "n_comp"]] for k in range(3))
        x = a.merge(b, on="player_id", suffixes=("_p", "_t")).merge(c.rename(columns={k: k + "_n" for k in c.columns if k != "player_id"}),
                                                                     on="player_id")
        x = x[(x.n_comp_p >= 150) & (x.n_comp_t >= 150) & (x.n_comp_n >= 150)]
        x["trip"] = "%d-%d" % (y, y + 2)
        trips.append(x)
    allx = pd.concat(trips).reset_index(drop=True)
    miss = allx[["bs_p", "bs_t", "bs_n", "e2_p", "e2_t", "e2_n"]].isna().any(axis=1)
    say("rows dropped for a missing bat speed / noise value: %d (expected 0 outside the smoke run)" % miss.sum())
    allx = allx[~miss].reset_index(drop=True)
    allx["ageg"] = pd.cut(allx.age_t, [0, 25, 29, 33, 99], labels=["<=25", "26-29", "30-33", "34+"])
    rows = []
    for name, x, ag in [("pooled (primary)", allx, False), ("2023-25", allx[allx.trip == "2023-2025"], False),
                        ("2024-26", allx[allx.trip == "2024-2026"], False), ("pooled, age-group centred", allx, True)]:
        x = x.reset_index(drop=True)
        est = q3_stats(x, ag)
        draw = boot_groups(x.player_id)
        bt = [q3_stats(x.iloc[draw()], ag) for _ in range(B)]
        say("\n%s: n %d, players %d" % (name, est["n"], x.player_id.nunique()))
        for k in est:
            if k in ("n", "add_n", "drop_n"):
                say("  %-12s %d" % (k, est[k]))
                continue
            lo, hi = ci([b[k] for b in bt])
            say("  %-12s %.3f [%.3f, %.3f]" % (k, est[k], lo, hi))
            rows.append(dict(set=name, stat=k, value=est[k], lo=lo, hi=hi, n=est["n"]))
        p = est["phi"]
        plo, phi_hi = ci([b["phi"] for b in bt])
        rlo, _ = ci([b["real_share"] for b in bt])
        verdict = ("the changes we can measure are noise" if rlo <= 0 else
                   "mostly kept" if (p >= .67 and plo > .5) else "mostly temporary" if (p <= .33 and phi_hi < .5) else "partly kept")
        say("  verdict (prereg wording): %s" % verdict)
        rows.append(dict(set=name, stat="verdict", value=np.nan, lo=np.nan, hi=np.nan, n=est["n"], note=verdict))
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "q3.csv"), index=False)


def main():
    os.makedirs(OUT, exist_ok=True)
    d = build_player_seasons()
    if SMOKE:
        say("SMOKE RUN: stats permuted within season; no number below is a result")
        d = smoke_permute(d)
    else:
        d.to_csv(os.path.join(OUT, "player_seasons.csv"), index=False, float_format="%.5f")
    q1(d)
    q2(d)
    q3(d)
    with open(os.path.join(OUT, "results_smoke.txt" if SMOKE else "results.txt"), "w") as f:
        f.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()

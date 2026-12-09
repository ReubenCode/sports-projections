"""Speed-free expected wOBA per batted ball (PREREG.md) and per player-season aggregates.
Usage: xstat.py tune          -> kNN (k, w) grid on 2022 BIP only (EV, LA, woba_value; nothing else) -> out/knn_tuning.txt
       xstat.py build         -> out/player_seasons.csv (all batters with 50+ PA; the analysis filters the population)
Reads ~/sql_practice/statcast_events/<year>.csv.gz (extract.py). The kNN sees only launch speed and angle; it is fitted 5-fold
out-of-fold (a ball never sees itself), one model per season, plus k=50 / k=400 / pooled-over-seasons sensitivities."""
import json, os, sys
import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsRegressor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
EV = os.path.expanduser("~/sql_practice/statcast_events")
SEASONS = list(range(2015, 2027))
KS, WS = [50, 100, 200, 400], [0.5, 1.0, 2.0]
IMPUTED_SHARE = 0.001
HITS = {"single", "double", "triple", "home_run"}
VAL = {"walk": 0.7, "hit_by_pitch": 0.7, "single": 0.9, "double": 1.25, "triple": 1.6, "home_run": 2.0}


def load(y):
    e = pd.read_csv(os.path.join(EV, "%d.csv.gz" % y), low_memory=False)
    e["season"] = y
    # Savant's per-PA woba_value credits reaching on an error / fielder's choice (.9), K + wild pitch and catcher's interference (.7);
    # the leaderboard wOBA (and the official formula) does not. Recode to the official events on Savant's per-PA weights (smoke-run
    # finding, 12/8, made with speeds permuted, before any real result; see RESULTS "Deviations").
    e["woba_value_sav"] = e.woba_value
    e.loc[e.events.eq("catcher_interf"), "woba_denom"] = 0
    e["woba_value"] = np.where(e.woba_denom.eq(1), e.events.map(VAL).fillna(0.0), np.nan)
    e["bip"] = e.woba_denom.eq(1) & e.bb_type.notna()
    b = e[e.bip]
    pair = b.launch_speed.round(1).astype(str) + "/" + b.launch_angle.round(1).astype(str)
    share = pair.map(pair.value_counts() / len(b))
    untr = b.launch_speed.isna() | b.launch_angle.isna() | (share > IMPUTED_SHARE)
    e["tracked"] = False
    e.loc[b.index, "tracked"] = ~untr.values
    return e


def oof_knn(X, y, k, folds):
    p = np.empty(len(y))
    for f in range(5):
        tr, te = folds != f, folds == f
        m = KNeighborsRegressor(n_neighbors=k, algorithm="kd_tree").fit(X[tr], y[tr])
        p[te] = m.predict(X[te])
    return p


def feats(b, w):
    return np.column_stack([b.launch_speed.values, w * b.launch_angle.values])


def tune():
    e = load(2022)
    b = e[e.bip & e.tracked]
    folds = np.random.default_rng(7).integers(0, 5, len(b))
    y = b.woba_value.values.astype(float)
    lines = ["kNN tuning on 2022 tracked BIP (n=%d), 5-fold out-of-fold MSE of woba_value; inputs EV and w x LA only" % len(b)]
    res = []
    for k in KS:
        for w in WS:
            mse = np.mean((oof_knn(feats(b, w), y, k, folds) - y) ** 2)
            res.append((mse, k, w))
            lines.append("k %3d  w %.1f  MSE %.6f" % (k, w, mse))
    best = min(res)
    lines.append("CHOSEN k %d w %.1f (MSE %.6f); variance of woba_value %.6f" % (best[1], best[2], best[0], y.var()))
    open(os.path.join(OUT, "knn_tuning.txt"), "w").write("\n".join(lines) + "\n")
    json.dump(dict(k=best[1], w=best[2]), open(os.path.join(OUT, "knn_choice.json"), "w"))
    print("\n".join(lines))


def own_values(e, k, w, seed=7):
    """x_own per BIP for one season's frame: kNN out-of-fold on tracked BIP; untracked BIP = season mean of untracked same bb_type."""
    x = pd.Series(np.nan, index=e.index)
    b = e[e.bip & e.tracked]
    folds = np.random.default_rng(seed).integers(0, 5, len(b))
    x.loc[b.index] = oof_knn(feats(b, w), b.woba_value.values.astype(float), k, folds)
    u = e[e.bip & ~e.tracked]
    if len(u):
        x.loc[u.index] = u.groupby("bb_type").woba_value.transform("mean").values
    return x


def spray(e):
    a = np.degrees(np.arctan((e.hc_x - 125.42) / (198.27 - e.hc_y)))
    return np.where(e.stand == "R", -a, a)        # positive = toward the batter's pull side


def season_frame(y, k, w):
    e = load(y)
    e["x_own"] = own_values(e, k, w)
    e["x_k50"] = own_values(e, 50, w)
    e["x_k400"] = own_values(e, 400, w)
    wv = e.woba_value.fillna(0).astype(float)
    for c in ["x_own", "x_k50", "x_k400"]:
        e[c + "_pa"] = np.where(e.bip, e[c], wv)                     # non-BIP PA keep their actual value
    est = e.estimated_woba_using_speedangle
    e["x_evt_pa"] = np.where(e.bip, est.fillna(e.x_own), wv)
    e["est_blank"] = e.bip & est.isna()
    e["res"] = np.where(e.bip, wv - e.x_own, 0.0)
    gb = e.bip & e.bb_type.eq("ground_ball") & ~e.bunt
    cls = np.select([e.bip & e.bunt, e.bip & ~e.tracked, gb & e.tracked, e.bip & e.bb_type.eq("line_drive")],
                    ["bunt", "untracked", "gb", "ld"], "fbpu")
    for c in ["bunt", "untracked", "gb", "ld", "fbpu"]:
        e["res_" + c] = np.where(e.bip & (cls == c), e.res, 0.0)
    e["gb"] = gb
    e["gb_tr"] = gb & e.tracked
    e["gb_hit"] = gb & e.events.isin(HITS)
    e["gb_ifh"] = gb & e.events.eq("single") & e.hit_location.between(1, 6)
    sp = spray(e)
    e["gb_spray"] = gb & np.isfinite(sp)
    e["gb_pull"] = gb & (sp > 15)
    e["gb_pull_hit"] = e.gb_pull & e.events.isin(HITS)
    e["gb_res"] = np.where(e.gb_tr, e.res, 0.0)
    e["gb_pull_tr"] = e.gb_pull & e.tracked
    e["gb_pull_res"] = np.where(e.gb_pull_tr, e.res, 0.0)
    wk = e.bip & e.launch_speed_angle.isin([1, 2]) & e.tracked
    e["wk_n"] = wk
    e["wk_a"] = np.where(wk, e.x_evt_pa - e.x_own_pa, 0.0)          # Savant per-event minus my value, topped/weak balls
    e["oth_n"] = e.bip & e.tracked & ~wk
    e["oth_a"] = np.where(e.oth_n, e.x_evt_pa - e.x_own_pa, 0.0)
    al = e.if_fielding_alignment
    e["al_known"] = al.notna()
    e["al_shift"] = al.isin(["Infield shift", "Strategic"])
    e["woba_num"] = wv
    e["denom"] = e.woba_denom.fillna(0).astype(float)
    e["pa_n"] = 1
    e["x_own_tr"] = np.where(e.bip & e.tracked, e.x_own, 0.0)
    cols = ["pa_n", "denom", "woba_num", "x_own_pa", "x_k50_pa", "x_k400_pa", "x_evt_pa", "x_own_tr", "est_blank", "bip", "tracked",
            "res_bunt", "res_untracked", "res_gb", "res_ld", "res_fbpu", "gb", "gb_tr", "gb_hit", "gb_ifh", "gb_spray", "gb_pull",
            "gb_pull_hit", "gb_res", "gb_pull_res", "gb_pull_tr", "wk_n", "wk_a", "oth_n", "oth_a", "al_known", "al_shift"]
    P = e.groupby(["season", "batter"])[cols].sum().reset_index()
    b = e[e.bip]
    lg = dict(season=y, bip=len(b), untracked=int((~b.tracked).sum()), est_blank=int(b.est_blank.sum()), woba_bip=b.woba_value.mean(),
              x_own=b.x_own.mean(), est=b.estimated_woba_using_speedangle.mean())
    slim = e.loc[e.bip & e.tracked, ["season", "batter", "launch_speed", "launch_angle", "woba_value"]]
    return P, lg, slim


def build():
    global OUT, SEASONS
    if len(sys.argv) > 4:                     # smoke run on a subset: build first last outdir
        SEASONS = list(range(int(sys.argv[2]), int(sys.argv[3]) + 1))
        ch = json.load(open(os.path.join(OUT, "knn_choice.json")))
        OUT = sys.argv[4]
        os.makedirs(OUT, exist_ok=True)
    else:
        ch = json.load(open(os.path.join(OUT, "knn_choice.json")))
    k, w = ch["k"], ch["w"]
    Ps, lgs, slims = [], [], []
    for y in SEASONS:
        P, lg, slim = season_frame(y, k, w)
        Ps.append(P); lgs.append(lg); slims.append(slim)
        print(y, "BIP", lg["bip"], "untracked %.2f%%" % (100 * lg["untracked"] / lg["bip"]), flush=True)
    P = pd.concat(Ps, ignore_index=True)
    tb = pd.concat(slims, ignore_index=True)
    # pooled-over-seasons sensitivity (same k, w), out-of-fold; replaces x_own on tracked BIP
    folds = np.random.default_rng(7).integers(0, 5, len(tb))
    tb["x_pool"] = oof_knn(feats(tb, w), tb.woba_value.values.astype(float), k, folds)
    xp = tb.groupby(["season", "batter"]).x_pool.sum().rename("x_pool_tr").reset_index()
    P = P.merge(xp, on=["season", "batter"], how="left").fillna({"x_pool_tr": 0.0})
    P["x_pool_pa"] = P.x_own_pa - P.x_own_tr + P.x_pool_tr
    P = P.rename(columns={"batter": "player_id"})
    P = P[P.pa_n >= 50]
    P.to_csv(os.path.join(OUT, "player_seasons.csv"), index=False, float_format="%.6g")
    lg = pd.DataFrame(lgs).set_index("season")
    lg.to_csv(os.path.join(OUT, "league_bip.csv"), float_format="%.6g")
    print(lg.to_string())


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    {"tune": tune, "build": build}[sys.argv[1]]()

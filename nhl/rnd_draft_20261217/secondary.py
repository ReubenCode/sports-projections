#!/usr/bin/env python3
"""NHL draft study: preregistered SECONDARY outputs + page ratings file, written AFTER the one `study.py test` run.

    PE_DRAFT_CACHE=... PE_DRAFT_RANKINGS=... ~/MLB2026_venv311/bin/python secondary.py

Uses only the frozen artifacts (frozen/frozen_dev.json) and study.py's own functions; refits nothing that is tested. It first
recomputes the two primary numbers and asserts they equal the test run (consistency check), then writes:
  secondary_results.md          PREREG s3 'Also reported for H1', s4 'Secondary', per-class carry/unrated counts,
                                Central Scouting benchmark, gap lists; exploratory items labelled EXPLORATORY.
  page_ratings_2005_2026.csv    one row per drafted player 2005-2026 with the page label (PREREG s8):
                                2005-2019 'back-test' (dev/backtest_ratings_2005_2019.csv, unchanged),
                                2020-2022 'not used for fitting', 2023-2026 'test (preregistered)'; goalies 'not rated'.
No network calls.
"""
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import log_loss, roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import study as S  # noqa: E402

L, P = S.L, S.P
SEED = S.SEED


def per_class(d, pred):
    return S.class_metrics(d, pred.loc[d.index])


def partial_spearman(x, y, z):
    """Spearman partial correlation of x and y given z (ranks, then Pearson partial)."""
    rx, ry, rz = (pd.Series(v).rank().values for v in (x, y, z))
    r = np.corrcoef([rx, ry, rz])
    return (r[0, 1] - r[0, 2] * r[1, 2]) / np.sqrt((1 - r[0, 2] ** 2) * (1 - r[1, 2] ** 2))


def main():
    fr = S.json.load(open(os.path.join(S.FROZEN, "frozen_dev.json")))
    df, unmapped, rows = S.load(2026)
    F, _ = S.build_features(df, fr["factors"], fr["feature_stats"])
    out = ["# Secondary results (secondary.py, run after the single `study.py test`)", "",
           "All numbers from the frozen models in frozen/frozen_dev.json. Nothing here was used to choose anything in the test.", ""]

    # ---- consistency check against the test run -------------------------------------------------------------------
    T = F[F.year.isin(S.TEST_H1)]
    pr = {"rating": S.h1_predict(fr["h1"], F), "N1": S.h1_predict(fr["n1"], F), "N2": S.h1_predict(fr["n2"], F)}
    Fc = S.css_join(F[F.year >= 2020], range(2020, 2027))
    pr["CSS"] = S.css_predict(fr["css_map"], Fc).reindex(F.index)
    mrho = float(np.mean([per_class(T[T.year == c], pr["rating"])["rho"] for c in S.TEST_H1]))
    assert abs(mrho - 0.672) < 0.0005, mrho
    out += [f"Consistency check: mean within-class Spearman recomputed = {mrho:.4f} (test run printed 0.672).", ""]

    # ---- counts: skaters, goalies, carries, unrated per class 2020-2026 ------------------------------------------------
    allp = df[df.year >= 2020]
    cnt = []
    for c in range(2020, 2027):
        d = F[F.year == c]
        n_unr = int((~d.rated).sum())
        cnt.append([c, int((allp.year == c).sum()), int((allp[allp.year == c].pos == "G").sum()), len(d), int(d.rated.sum()),
                    n_unr, f"{n_unr / len(d):.1%}" + (" FLAG >10%" if n_unr / len(d) > .10 else ""), int(d.ds_carry.sum()),
                    int(d.d1_missing.sum())])
    nopage = sorted(set(p["playerId"] for p in L.load_picks(2020, 2026) if p.get("playerId")) - set(df.pid))
    out += ["## Counts per class (missing-season rule, PREREG s2)", "",
            L.md(["Class", "drafted players", "goalies (not rated)", "skaters", "rated skaters", "unrated skaters", "unrated share",
                  "draft season carried from D-1 (ds_carry)", "D-1 carried from draft season (d1_missing)"], cnt), "",
            f"Drafted 2020-2026 players without a cached player page (dropped by the loader): {len(nopage)}.", ""]
    unr = F[(F.year >= 2020) & ~F.rated]
    if len(unr):
        out += ["Unrated skaters (no production in either season, or no birth date / height / weight): " +
                "; ".join(f"{r.year} #{r.overall} {r.name} (prod {'yes' if pd.notna(r.prod) else 'no'}, "
                          f"height {'yes' if pd.notna(r.height) else 'no'}, weight {'yes' if pd.notna(r.weight) else 'no'})"
                          for r in unr.itertuples()), ""]

    # ---- H1 per class: rating, N1, N2, CSS; overlap; unexplained share ------------------------------------------------
    rowsH = []
    for c in range(2020, 2027):
        d = F[(F.year == c) & F.rated]
        m = {k: per_class(d, v) for k, v in pr.items()}
        match = Fc.loc[d.index, "css_list"].notna().mean()
        rowsH.append([c, "test" if c in S.TEST_H1 else "secondary (2020-22)", m["rating"]["n"], f"{m['rating']['rho']:.3f}",
                      f"{m['N1']['rho']:.3f}", f"{m['N2']['rho']:.3f}", f"{m['CSS']['rho']:.3f}", f"{match:.2f}",
                      f"{m['rating']['r1_overlap']:.2f} ({m['rating']['r1_k']})", f"{1 - m['rating']['r2']:.2f}",
                      f"{1 - m['CSS']['r2']:.2f}"])
    mean_rows = []
    for lab, yrs in (("test 2023-2026", S.TEST_H1), ("secondary 2020-2022", S.OOS_H1)):
        mm = {k: np.mean([per_class(F[(F.year == c) & F.rated], v)[x] for c in yrs])
              for k, v in pr.items() for x in ("rho",)}
        ov = np.mean([per_class(F[(F.year == c) & F.rated], pr["rating"])["r1_overlap"] for c in yrs])
        un = np.mean([1 - per_class(F[(F.year == c) & F.rated], pr["rating"])["r2"] for c in yrs])
        unc = np.mean([1 - per_class(F[(F.year == c) & F.rated], pr["CSS"])["r2"] for c in yrs])
        mean_rows.append([lab, f"{mm['rating']:.3f}", f"{mm['N1']:.3f}", f"{mm['N2']:.3f}", f"{mm['CSS']:.3f}", f"{ov:.3f}",
                          f"{un:.2f}", f"{unc:.2f}"])
    O = F[F.year.isin(S.OOS_H1) & F.rated]
    d_oos, ci_oos = S.boot_rho_diff(O, pr["rating"].loc[O.index], pr["N1"].loc[O.index])
    Tr = T[T.rated]
    d_css, ci_css = S.boot_rho_diff(Tr, pr["rating"].loc[Tr.index], pr["CSS"].loc[Tr.index])
    out += ["## H1 secondary (no pass rule)", "",
            "Within-class Spearman with the actual overall pick among rated drafted skaters. 'Unexplained' = 1 - R^2 of the "
            "prediction on log(pick) (the prediction used as is, no refit); dev reference 0.46 for the rating.", "",
            L.md(["Class", "role", "rated n", "rating", "N1 naive", "N2 adj. production", "Central Scouting", "CSS matched",
                  "round-1 overlap (K)", "unexplained, rating", "unexplained, CSS"], rowsH), "",
            L.md(["Classes", "rating", "N1", "N2", "CSS", "round-1 overlap", "unexplained, rating", "unexplained, CSS"], mean_rows), "",
            f"Classes 2020-2022, rating minus N1: {d_oos:+.3f} (95% CI {ci_oos[0]:+.3f} to {ci_oos[1]:+.3f}; 2,000 resamples).",
            f"Test classes, rating minus Central Scouting benchmark: {d_css:+.3f} (95% CI {ci_css[0]:+.3f} to {ci_css[1]:+.3f}; "
            "2,000 resamples). Central Scouting is a reference, not a competitor: its lists are made by scouts who watch the games.", ""]

    # EXPLORATORY: does the rating add to Central Scouting? partial Spearman (rating, pick | CSS) per class
    pc_rows = []
    for c in range(2020, 2027):
        d = F[(F.year == c) & F.rated]
        pc_rows.append([c, f"{partial_spearman(pr['rating'].loc[d.index], d.overall, pr['CSS'].loc[d.index]):.3f}",
                        f"{partial_spearman(pr['CSS'].loc[d.index], d.overall, pr['rating'].loc[d.index]):.3f}"])
    out += ["### EXPLORATORY: does the stats rating add to Central Scouting in explaining the pick?", "",
            "Partial Spearman correlation with the pick, holding the other one fixed (PREREG s3 lists this as exploratory).", "",
            L.md(["Class", "rating, holding CSS fixed", "CSS, holding rating fixed"], pc_rows), ""]

    # ---- what teams reward vs what predicts careers (dev classes, descriptive) -----------------------------------------
    D = F[(F.year <= S.DEV_LAST) & F.rated]
    car = {}
    for g in "FD":
        d = D[D.pos == g]
        cols = S.H1_COLS + S.H1_EXTRA[g]
        car[g] = {"no slot": S.fit_logit(d, cols), "with slot": S.fit_logit(d, S.H2_SLOT + cols)}
    crow = []
    for col in S.H1_COLS + ["center", "right_shot"]:
        r = [P.LABEL.get(col, col)]
        for g in "FD":
            m = fr["h1"][g]
            r.append(f"{-m['coef'][m['cols'].index(col)]:+.3f}" if col in m["cols"] else "-")
            for k in ("no slot", "with slot"):
                mm = car[g][k]
                r.append(f"{mm['coef'][mm['cols'].index(col)]:+.3f}" if col in mm["cols"] else "-")
        crow.append(r)
    out += ["## What teams reward vs what predicts careers (dev classes 2005-2019; descriptive)", "",
            "Draft column = frozen H1 ridge coefficient per SD, sign flipped so + = drafted earlier. Career columns = L2 logistic "
            "of 100+ NHL GP in 5 seasons on the same features (per SD, log-odds), without and with draft slot (log pick + square).",
            "",
            L.md(["Feature", "F draft", "F career, no slot", "F career, with slot", "D draft", "D career, no slot",
                  "D career, with slot"], crow), ""]

    # ---- H2 secondary --------------------------------------------------------------------------------------------------
    rng = np.random.default_rng(SEED)
    h2rows, cls_rows, sens_rows = [], [], []
    for g in "FD":
        d = F[(F.pos == g) & F.rated & F.year.isin(S.TEST_H2)]
        p0, p1 = S.logit_apply(fr["h2"][g]["slot"], d), S.logit_apply(fr["h2"][g]["lean"], d)
        y = d.y5.values
        auc = roc_auc_score(y, p1) - roc_auc_score(y, p0)
        ll = log_loss(y, p1) - log_loss(y, p0)
        ba, bl = [], []
        for _ in range(2000):
            s = rng.integers(0, len(y), len(y))
            if y[s].min() == y[s].max():
                continue
            ba.append(roc_auc_score(y[s], p1[s]) - roc_auc_score(y[s], p0[s]))
            bl.append(log_loss(y[s], p1[s], labels=[0, 1]) - log_loss(y[s], p0[s], labels=[0, 1]))
        qa, ql = np.quantile(ba, [.025, .975]), np.quantile(bl, [.025, .975])
        h2rows.append([g, len(d), int(y.sum()), f"{y.mean():.3f}", f"{p0.mean():.3f}", f"{auc:+.3f} ({qa[0]:+.3f} to {qa[1]:+.3f})",
                       f"{ll:+.4f} ({ql[0]:+.4f} to {ql[1]:+.4f})"])
        for c in S.TEST_H2:
            dc = d[d.year == c]
            q0, q1 = S.logit_apply(fr["h2"][g]["slot"], dc), S.logit_apply(fr["h2"][g]["lean"], dc)
            gm, se, pv, (lo, hi) = S.gamma_test(dc.y5.values, q0, q1)
            cls_rows.append([g, c, len(dc), int(dc.y5.sum()), f"{gm:.2f} ({lo:.2f} to {hi:.2f})", f"{pv:.3f}",
                             f"{roc_auc_score(dc.y5, q1) - roc_auc_score(dc.y5, q0):+.3f}",
                             f"{log_loss(dc.y5, q1) - log_loss(dc.y5, q0):+.4f}"])
        dn = d[d.ds_carry == 0]
        q0, q1 = S.logit_apply(fr["h2"][g]["slot"], dn), S.logit_apply(fr["h2"][g]["lean"], dn)
        gm, se, pv, (lo, hi) = S.gamma_test(dn.y5.values, q0, q1)
        sens_rows.append([g, len(dn), int(dn.y5.sum()), f"{gm:.2f} ({lo:.2f} to {hi:.2f})", f"{pv:.3f}",
                          f"{roc_auc_score(dn.y5, q1) - roc_auc_score(dn.y5, q0):+.3f}"])
    out += ["## H2 secondary (no call)", "",
            "Outcome: 100+ NHL regular-season games in season start years Y..Y+4. Classes 2020 + 2021, rated skaters. "
            "Paired bootstrap (players, 2,000 resamples) for AUC gain and log-loss change, lean model vs slot model.", "",
            L.md(["Pos", "n", "reached 100 GP", "rate", "slot model mean p", "AUC gain (95% CI)", "log-loss change (95% CI)"],
                 h2rows), "",
            "Each class alone (gamma = the P2 statistic on that class only; small n):", "",
            L.md(["Pos", "Class", "n", "events", "gamma (95% CI)", "one-sided p", "AUC gain", "log-loss change"], cls_rows), "",
            "Excluding players whose draft season was carried from D-1 (`ds_carry`, mostly OHL 2020-21; COVID sensitivity):", "",
            L.md(["Pos", "n", "events", "gamma (95% CI)", "one-sided p", "AUC gain"], sens_rows), "",
            "The 200+ GP in 7 seasons outcome cannot be tested on 2020-2021 until after 2026-27 / 2027-28.", ""]

    # ---- gap lists (test classes), neutral wording ---------------------------------------------------------------------
    R = F[(F.year >= 2020) & F.rated].copy()
    R["rating"] = pr["rating"].loc[R.index]
    R["rating_rank"] = R.groupby("year").rating.rank(method="first").astype(int)
    R["pick_rank"] = R.groupby("year").overall.rank(method="first").astype(int)
    R["gap"] = R.rating_rank - R.pick_rank           # + = drafted earlier than the stats rating
    gl = []
    for c in S.TEST_H1:
        d = R[R.year == c]
        for lab, sub in (("drafted earlier than the stats rating", d.nlargest(5, "gap")),
                         ("drafted later than the stats rating", d.nsmallest(5, "gap"))):
            for r in sub.itertuples():
                gl.append([c, lab, r.name, r.pos, f"{r.round}/{r.overall}", r.team, r.rating_rank, r.pick_rank,
                           f"{r.ds_league} ({r.ds_family})" if isinstance(r.ds_league, str) else "-"])
    out += ["## Largest gaps between stats-rating rank and actual pick, test classes (top 5 each way per class)", "",
            "Describes the draft decision, not the player; neutral wording for every player, no judgment (PREREG s7).", "",
            L.md(["Class", "direction", "player", "pos", "round/overall", "team", "stats-rating rank", "pick rank among rated skaters",
                  "draft-season league"], gl), ""]
    open(os.path.join(HERE, "secondary_results.md"), "w").write("\n".join(out))

    # ---- page ratings file ---------------------------------------------------------------------------------------------
    bt = pd.read_csv(os.path.join(S.DEVDIR, "backtest_ratings_2005_2019.csv"))
    bt = bt.rename(columns={"backtest_rank": "rating_rank"})
    bt["label"] = np.where(bt.rated, "back-test", "not rated (no production / birth date / size)")
    new = F[F.year >= 2020][["year", "pid", "name", "pos", "overall", "round", "team", "rated", "ds_carry", "d1_missing"]].copy()
    new["pred_log_pick"] = pr["rating"].loc[new.index]
    new["rating_rank"] = new.groupby("year").pred_log_pick.rank(method="first")
    new["label"] = np.where(~new.rated, "not rated (no production / birth date / size)",
                            np.where(new.year.isin(S.TEST_H1), "test (preregistered)", "not used for fitting"))
    g = df[df.pos == "G"][["year", "pid", "name", "pos", "overall", "round", "team"]].copy()
    g["rated"], g["label"] = False, "not rated (goalie)"
    page = pd.concat([bt, new, g], ignore_index=True)
    extra = df.set_index("pid")[["gp5", "gp7", "gp_career"]]
    page = page.join(extra, on="pid").sort_values(["year", "overall"])
    cols = ["year", "pid", "name", "pos", "round", "overall", "team", "label", "rating_rank", "pred_log_pick", "rated",
            "ds_carry", "d1_missing", "gp5", "gp7", "gp_career"]
    page[cols].to_csv(os.path.join(HERE, "page_ratings_2005_2026.csv"), index=False)
    print("\n".join(out))
    print(f"page rows {len(page)}; by label: {page.label.value_counts().to_dict()}")


if __name__ == "__main__":
    main()

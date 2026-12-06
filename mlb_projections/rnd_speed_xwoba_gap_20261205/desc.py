"""Step 1 (PREREG): descriptive. Sprint speed vs the xwOBA-wOBA gap, 300+ PA player-seasons 2015-2026. Gap = xwOBA - wOBA."""
import os
import numpy as np
import pandas as pd

D = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
x = pd.read_csv(os.path.join(D, "savant_expected.csv"))
s = pd.read_csv(os.path.join(D, "sprint_speed.csv"))
m = x.merge(s[["season", "player_id", "sprint_speed"]], on=["season", "player_id"], how="left")
m["gap"] = m.xwoba - m.woba
q = m[(m.pa >= 300) & m.sprint_speed.notna() & m.gap.notna()].copy()
print("300+ PA player-seasons with speed and gap: %d (of %d 300+ PA rows)" % (len(q), (m.pa >= 300).sum()))
print("speed mean %.2f sd %.2f; gap mean %+.4f sd %.4f" % (q.sprint_speed.mean(), q.sprint_speed.std(), q.gap.mean(), q.gap.std()))
print("\n(a) r(gap, speed) pooled %.3f" % np.corrcoef(q.gap, q.sprint_speed)[0, 1])
print("    by season:", {int(k): round(g.gap.corr(g.sprint_speed), 3) for k, g in q.groupby("season")})
b, a = np.polyfit(q.sprint_speed, q.gap, 1)
print("    OLS slope %.4f wOBA per ft/s (a 1 sd = %.2f ft/s speed step = %+.4f wOBA); R2 %.3f" % (b, q.sprint_speed.std(), b * q.sprint_speed.std(), q.gap.corr(q.sprint_speed) ** 2))

q["fifth"] = q.groupby("season").sprint_speed.transform(lambda v: pd.qcut(v.rank(method="first"), 5, labels=False)) + 1
print("\n(b) by speed fifth within season (1 = slowest):")
t = q.groupby("fifth").agg(n=("gap", "size"), speed=("sprint_speed", "mean"), gap=("gap", "mean"), woba=("woba", "mean"), xwoba=("xwoba", "mean"))
t["gap_sd_err"] = q.groupby("fifth").gap.std() / np.sqrt(t.n)
print(t.round(4).to_string())

# (c)(d) consecutive pairs, both >= 300 PA, no pair across 2020
a_ = q.copy(); a_["season"] += 1
pr = a_.merge(q, on=["season", "player_id"], suffixes=("_p", "_n"))
pr = pr[~pr.season.isin([2020, 2021])]
print("\n(c) pairs (t, t+1), both 300+ PA with speed, none across 2020: n=%d" % len(pr))
r_raw = pr.gap_p.corr(pr.gap_n)
print("    r(gap_t, gap_t+1) = %.3f" % r_raw)
res_p = pr.gap_p - (a + b * pr.sprint_speed_p)
res_n = pr.gap_n - (a + b * pr.sprint_speed_n)
print("    after removing the speed line (each year's own speed): r(resid_t, resid_t+1) = %.3f" % res_p.corr(res_n))
res_p1 = pr.gap_p - (a + b * pr.sprint_speed_p)
print("    same, but next year's gap residualised on this year's speed only: %.3f" % res_p1.corr(pr.gap_n - (a + b * pr.sprint_speed_p)))
print("(d) r(gap_t+1, speed_t) = %.3f   vs   r(gap_t+1, gap_t) = %.3f" % (pr.gap_n.corr(pr.sprint_speed_p), r_raw))
# does speed add to last year's gap for next year's gap?
X = np.column_stack([np.ones(len(pr)), pr.gap_p, pr.sprint_speed_p])
coef, *_ = np.linalg.lstsq(X, pr.gap_n.values, rcond=None)
R2 = lambda X_: 1 - ((pr.gap_n.values - X_ @ np.linalg.lstsq(X_, pr.gap_n.values, rcond=None)[0]) ** 2).sum() / ((pr.gap_n - pr.gap_n.mean()) ** 2).sum()
print("    next-year gap ~ gap_t + speed_t: coef gap %.3f speed %.4f; R2 gap only %.3f, speed only %.3f, both %.3f" %
      (coef[1], coef[2], R2(X[:, :2]), R2(X[:, [0, 2]]), R2(X)))
# share of repeating gap explained: cov of the two years' gaps due to the speed line
fp, fn = a + b * pr.sprint_speed_p, a + b * pr.sprint_speed_n
print("    cov(gap_t, gap_t+1) = %.6f ; cov(f_t, f_t+1) = %.6f (%.0f%% of it)" %
      (np.cov(pr.gap_p, pr.gap_n)[0, 1], np.cov(fp, fn)[0, 1], 100 * np.cov(fp, fn)[0, 1] / np.cov(pr.gap_p, pr.gap_n)[0, 1]))
# fast fifth: stickiness inside the speed fifths
pr["fifth_p"] = pr.fifth_p.astype(int)
print("    r(gap_t, gap_t+1) within speed fifth of year t:", {int(k): round(g.gap_p.corr(g.gap_n), 3) for k, g in pr.groupby("fifth_p")})

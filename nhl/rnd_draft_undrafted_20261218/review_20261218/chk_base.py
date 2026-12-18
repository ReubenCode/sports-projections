# Reviewer scratch, DRAFTED skaters only: how much do the drafted-baseline percentile definitions differ?
#   pct_pub  = published (LOCO back-test 2005-2019 / frozen 2020-2022) rank among own class (PREREG 5a primary)
#   pct_in   = frozen in-sample rank (PREREG sensitivity)
#   pct_mix  = published out-of-sample prediction inserted ALONE among the frozen in-sample classmates (= the undrafted construction)
import sys, os
sys.argv = ["x"]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import undrafted as U
import numpy as np, pandas as pd
records, bios = U.load_records(), U.load_bios()
D, _ = U.load_drafted()
B = U.baseline(D, records, {b["playerId"]: b["gamesPlayed"] for b in bios})
pg = pd.read_csv(U.PAGE_CSV)
# page rank sanity: max rank == rated count per class
r = pg[(pg.pos != "G") & pg.rated.astype(bool)]
chk = r.groupby("year").agg(n=("pid", "count"), mx=("rating_rank", "max"), mn=("rating_rank", "min"), nu=("rating_rank", "nunique"))
print("page rank = 1..n in every class:", bool(((chk.n == chk.mx) & (chk.mn == 1) & (chk.nu == chk.n)).all()))
pass
Dr = D[D.rated]
B["pct_mix"] = [((Dr[(Dr.year == y) & (Dr.pid != p)].pred.values < v).sum()) / len(Dr[(Dr.year == y) & (Dr.pid != p)])
                for y, p, v in zip(B.year, B.pid, B.pred_log_pick)]
B["overager"] = B.fe < B.year
def show(lab, m):
    s = B[m]
    print(f"{lab:38s} n={len(s):4d}  pub {s.pct_pub.median():.3f}  in {s.pct_in.median():.3f}  mix {s.pct_mix.median():.3f}  "
          f"mean(mix-pub) {np.mean(s.pct_mix - s.pct_pub):+.3f}  mean(in-pub) {np.mean(s.pct_in - s.pct_pub):+.3f}  overagers {s.overager.mean():.2f}")
g200 = B.gp >= 200
late = B["round"] >= 3
show("all drafted, all", B.gp >= 0)
show("all drafted, 200+ GP", g200)
show("rounds 3-7, 200+ GP", g200 & late)
show("rounds 3-7, 200+ GP, classes 2005-2019", g200 & late & (B.year <= 2019))
show("rounds 3-7, 100+ GP", (B.gp >= 100) & late)
show("rounds 3-7, 200+ GP, first-time eligible", g200 & late & ~B.overager)
show("rounds 3-7, 200+ GP, overagers", g200 & late & B.overager)
# spread of the class prediction distributions: in-sample vs LOCO (drafted 2005-2019)
q = D[D.rated & (D.year <= 2019)].merge(pg[["year", "pid", "pred_log_pick"]], on=["year", "pid"])
print("SD of class predictions, frozen in-sample vs published LOCO (mean over classes):",
      round(q.groupby("year").pred.std().mean(), 4), round(q.groupby("year").pred_log_pick.std().mean(), 4),
      " mean of class means:", round(q.groupby("year").pred.mean().mean(), 4), round(q.groupby("year").pred_log_pick.mean().mean(), 4))

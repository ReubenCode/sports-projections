#!/usr/bin/env python3
"""EXPLORATORY (owner question 12/17, run 12/18 after the preregistered test read; not evidence for any preregistered call).

Question: when the frozen stats-only projection DISAGREED with where a team actually drafted a skater, whose view did his NHL
career support? Same scorecard for NHL Central Scouting's final lists vs the teams.

    PE_DRAFT_CACHE=~/nhl_draft_data/cache \
    PE_DRAFT_RANKINGS=~/nhl_draft_data/central_scouting_raw_b \
    ~/MLB2026_venv311/bin/python exploratory/disagreement_scorecard.py

Reads (read-only, no network): ../page_ratings_2005_2026.csv (frozen leave-one-class-out back-test ratings 2005-2019 and the
gp7 / gp_career fields, used as-is), records_draft_<Y>.json from $PE_DRAFT_CACHE (round structure, birth dates for the join),
rank_<Y>_<1|2>.json from $PE_DRAFT_RANKINGS and the frozen Central Scouting mapping in ../frozen/frozen_dev.json (join and
NA/International merge reuse study.py's css_join / css_predict, as exploratory/scouts_vs_stats_by_round.py does).
Writes exploratory/disagreement_scorecard.md and exploratory/disagreement_scorecard.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
import study as S  # noqa: E402  (study.py reads PE_DRAFT_CACHE / PE_DRAFT_RANKINGS at import)
from scouts_vs_stats_by_round import round_of  # noqa: E402

SEED = 20261218
NPERM = 1000
NBOOT = 2000
H = 0.15                       # kernel bandwidth on log(overall pick) for the slot expectation (fixed, not tuned)
YEARS = list(range(2005, 2020))
CS_YEARS = list(range(2008, 2020))
BANDS = ["round 1", "round 2", "rounds 3-4", "rounds 5-7"]
SIZES = ["1-31 picks", "32-63 picks", "64-127 picks", "128+ picks"]
DIRS = ["earlier", "later"]
POS = ["F", "D"]
DEFS = {"round": "projected round != actual round (primary)", "32": "|projected slot - actual pick| >= 32 (secondary)"}
OUTCOMES = {"gp7": "gp7 above / below the slot's expected gp7 (primary)",
            "gp7_tie": "as gp7, but gp7 equal to the slot's typical (median) gp7 = no result (tie sensitivity)",
            "reg": "regular (200+ gp7) vs the slot's regular rate (secondary)"}

METHOD = """## Method (fixed before any result was computed; script and this section committed before the first run)

**Players.** Drafted skaters of classes 2005-2019 (7 complete NHL seasons after each draft) with a frozen stats rating:
`page_ratings_2005_2026.csv`, label "back-test" (each class rated by the model refit on the other 14 classes, leave-one-class-out).
Goalies excluded. A player drafted twice counts once, in his later class (as in the study).

**Outcome.** gp7 = NHL regular-season games in season start years Y..Y+6 (column `gp7`, draft_lib.py, WINDOW 7). Secondary:
regular = gp7 >= 200 (the study's definition).

**Projected slot** (same method as `scouts_vs_stats_by_round.py`): within each class, sort the set's actual overall picks; the
player ranked k-th by the stats order gets the k-th of those picks. Projected round = the real round of that pick in that class
(records.nhl.com round structure).

**Slot expectation (what a pick usually produces), leave-one-class-out.** For a player taken at overall pick p in class c:
expected gp7 E(p) = kernel-weighted mean of gp7 over all rated skaters of the OTHER 14 classes, weights
exp(-0.5 * ((log p - log p_j) / 0.15)^2) (Gaussian on log pick, bandwidth 0.15 fixed in advance, not tuned: about +-15% of
the pick number, e.g. +-1.5 picks at pick 10, +-15 at pick 100). The same kernel gives the slot's regular rate P(p) and the slot's
typical (weighted median) gp7 M(p). His own class never sets his bar. Forwards and defensemen share one curve (the bar is
"what that pick slot produces"); position differences are handled by the matched null below.

**Beat / fell short.** gp7 > E(p) = beat his slot; gp7 < E(p) = fell short; equal = no result.
- **Zero-game ties, stated plainly:** past about pick 60 most players play 0 NHL games, but E(p) is a mean and stays above 0,
  so a 0-GP late pick always counts as "fell short". This tilts the rule: "projected later" disagreements score hits easily in
  late rounds and "projected earlier" ones rarely do. That is why the baseline is a shuffled order on the same players (below),
  never a flat 50%. Tie sensitivity (`gp7_tie`): a player whose gp7 equals the slot's typical gp7 M(p) (in practice 0 GP where
  the typical late pick plays 0) is "no result" instead of "fell short".
- Regular outcome: beat = became a regular (1 > P(p)), fell short = did not (0 < P(p)).

**Disagreement.** Primary: projected round != actual round. Secondary: |projected slot - actual pick| >= 32 picks.
Direction: **earlier** = projected slot before the actual pick (stats liked him more than the team's slot); **later** = after.
**Hit (owner's rule):** projected later and fell short, or projected earlier and beat his slot. Otherwise miss. No-result rows
are left out. Hit rate = hits / (disagreements with a result).

**Breakdowns:** all; by direction; by disagreement size (|projected slot - actual pick|: 1-31, 32-63, 64-127, 128+ picks);
by actual round band (round 1, round 2, rounds 3-4, rounds 5-7); forwards vs defensemen; direction x band.

**Null (chance baseline).** Shuffle the stats order within each class 1,000 times (seed 20261218), recompute projected slots,
disagreements and hits on the same players and outcomes; report the observed rate vs the null mean and its 2.5-97.5 percentile
range, and the share of shuffles at or above the observed rate. A shuffled order disagrees in different places (more often,
by more, early picks pushed later and late picks pulled earlier), and the hit rate depends heavily on direction and round, so
a **matched excess** is also reported: observed minus null hit rate computed inside strata of position x direction x actual
round band (plus the cell's own variable, e.g. size), weighted by the observed disagreements (null rate per stratum pooled over
all 1,000 shuffles). Its null range comes from scoring each shuffle the same way.

**Uncertainty.** Class-cluster bootstrap (resample the 15 classes, or 12 for Central Scouting, with replacement; 2,000 reps,
same seed) for the observed rate, the raw excess and the matched excess (the null rate re-pooled over the resampled classes).

**Central Scouting (CS) scorecard, classes 2008-2019.** CS order = final North American / International skater rank merged
into one class order with the study's frozen mapping (`css_join` + `css_predict`, as in scouts_vs_stats_by_round.py). Common set
= rated skaters with a CS final rank (unranked drafted skaters drop out). On the common set, projections are recomputed within the
set for BOTH orders (stats and CS) and the same scorecard is run; the shuffled null is the same for both (it ignores the order).
CS minus stats: difference in matched excess and in raw hit rate, same bootstrap draws.

**Lists.** From the stats scorecard (primary disagreement): the 15 largest "projected earlier" disagreements where the player
became a regular (200+ gp7), and the 15 largest "projected later" disagreements where he did not (under 200 gp7). Ordered by
|projected slot - actual pick|. Facts only: name, class, position, projected slot, actual pick (round, team), slot's expected
gp7, gp7, career NHL GP (cache date). All are 2005-2019 draftees (25+ today). No judgment words.

**Reading rule (fixed now).** Headline = primary disagreement, gp7 outcome, all disagreements.
- "Paid off more often than chance": observed hit rate above the null's 97.5th percentile AND the bootstrap 95% CI of the
  matched excess above 0.
- "Paid off less often than chance": below the null's 2.5th percentile AND the matched-excess CI below 0.
- Otherwise "not distinguishable from chance" (and say which part failed).
- Stats vs CS (same players): "CS's disagreements paid off more (less) than the stats'" only if the 95% CI of the difference in
  matched excess excludes 0; otherwise "no clear difference".
- Direction, size, band, position, the regular outcome, the tie rule and the secondary disagreement definition are descriptive
  (no call); they are reported to show whether the headline is consistent across them."""

PLAIN = """## Plain-English answer (written after reading the results below; the method below was committed first, commit 3d8fa156; after the first run only this answer, the section-4 title wording, the note under the lists and the blind-audit wording fixes (AUDIT_disagreement_scorecard.md) were added; re-runs gave byte-identical numbers)

**Short answer: by the rule fixed in advance, not distinguishable from chance (like-for-like edge +1.2 points, 95% CI -0.3
to +2.7). The descriptive cells lean the stats' way, mostly when a team picked a player earlier than the stats said, but many
cells were examined. Central Scouting's disagreements with the teams: also not distinguishable from chance (+0.6).**

- **What was scored.** 2,857 skaters drafted 2005-2019. The stats projection put 2,002 of them (70%) in a different round from
  the one they were picked in. Owner's rule: a "hit" is when the career went the stats' way (projected later and fell short of
  what that pick usually gives, or projected earlier and beat it).
- **Raw score: 46.9% hits.** A random ordering of the same players scores 42.1% (range 41-44% over 1,000 shuffles). So the raw
  score is above chance. But most of that gap is not skill: the stats disagree in different places from a random order, and
  some kinds of call are much easier to score than others (a "team took him earlier than the stats" call in rounds 3-7 is a hit
  75-81% of the time even for a random order, because most late picks play 0 NHL games). Comparing like with like (same
  position, same direction, same round), the edge shrinks to **+1.2 points (95% CI -0.3 to +2.7)**. By the rule fixed in
  advance that is **not distinguishable from chance**.
- **Where the lean is (descriptive cells, one of many looked at; no call).** When the team took a player EARLIER than the stats said, the career fell short more often than
  chance would give: +2.2 points (CI +0.3 to +4.1); 71% of those calls were hits vs 64% for a random order. When the stats said a
  player should have gone EARLIER, there was no edge on games (+0.2 points) and a small one on "became a regular" (+1.2, CI +0.1
  to +2.2): 83 of those 979 players (8.5%) became regulars vs 6.3% for a random order. Players such as Stone, Gallagher, Benn, Point and Palat (list 4a) are
  among those 83. By round, the edge is largest in round 2 (+6.0, CI +0.5 to +11.8) and absent in rounds 5-7 (-0.9).
- **Other versions of the question point the same way, slightly stronger:** counting "became a regular (200+ games)" instead of
  games: +2.1 (CI +0.9 to +3.3); only disagreements of 32+ picks: +2.4 (CI +0.7 to +4.0); classes 2008-2019 with a CS rank: +2.3
  (CI +0.6 to +4.0). Treating 0-game players at slots where 0 is normal as "no result": +1.1 (CI -1.3 to +3.8). So the call
  is fragile to the player set: on the CS-ranked subset (2008-2019) the same measure passes the rule (+2.3, CI +0.6 to +4.0),
  on the full 2005-2019 set it does not (+1.2, CI -0.3 to +2.7). Any signal is small, roughly 1-2 points.
- **Central Scouting (same 1,873 players, 2008-2019):** 45.5% hits vs 40.1% random; like-for-like +0.6 (CI -0.9 to +1.9):
  **not distinguishable from chance**. CS minus stats -1.7 (CI -4.4 to +0.9): no clear difference by the fixed rule. Untested interpretation (secondary cell, no call): on disagreements of 32+ picks
  CS is lower (-4.0, CI -7.3 to -0.8); one possible reason, also untested, is that teams already have the
  scouts' kind of information, and more, so when CS disagrees with a team the team is about as often right; box-score stats are
  a different kind of information.
- **Bottom line:** when the stats rating disagreed with a team, the career sided with the stats about as often as chance would
  give, with a small lean (1-2 points) toward the stats when a team picked a player well ahead of his numbers. This matches the
  study's earlier finding (a small career signal beyond draft slot in development; the preregistered 2020-21 test was
  INCONCLUSIVE for forwards). It is not evidence that the stats out-draft NHL teams."""

CAVEATS = """## Caveats

- **EXPLORATORY.** Chosen and run after the preregistered test read (PREREG s9). Not evidence for P1/P2/P3. Many cells; the
  per-cell numbers are descriptive.
- **These are the development classes.** The rating was built on 2005-2019. Its fit target was draft order, not careers, and the
  back-test ratings are leave-one-class-out, but careers of these classes were looked at during development
  (docs/nhl_draft_research_2026-12-17/f_predictors.md: a small career signal beyond slot for forwards, AUC +0.013). So this is not
  an independent test. The preregistered career test (H2, 2020-21 classes) was INCONCLUSIVE for forwards.
- **Careers are not only talent.** Draft slot partly creates its own outcome (higher picks get more NHL chances), and team
  development, depth charts, injuries and opportunity all move gp7. A deep NHL roster can keep a good prospect's gp7 low.
- **gp7 era effects:** shortened seasons (2012-13: 48 games; 2019-20 and 2020-21) sit inside many windows; the leave-one-class-out
  slot curve pools eras, so whole-class shifts move hits and misses together. The class-cluster bootstrap and the within-class
  shuffle are meant to absorb that.
- **Central Scouting** lists are public before the draft; teams may anchor on them. The NA/International interleave was fit on
  2008-2019 picks (in-sample). Skaters without a CS final rank (about 18% of 2008-2019 drafted skaters, mostly late picks, plus
  ~25 known name-match misses, see AUDIT_scouts_vs_stats.md) are outside the CS comparison.
- **CIs are slightly narrow:** the class bootstrap holds the leave-one-class-out slot curve fixed (it is not refit in
  each resample), so the bootstrap intervals understate uncertainty a little.
- Drafted players only."""


def kernel_expectations(A):
    """Leave-one-class-out kernel mean of gp7 and of reg, and weighted median of gp7, at each player's own pick."""
    lp = np.log(A.overall.values.astype(float))
    gp = A.gp7.values.astype(float)
    rg = (A.gp7.values >= 200).astype(float)
    yr = A.year.values
    E, P, M = np.empty(len(A)), np.empty(len(A)), np.empty(len(A))
    for c in np.unique(yr):
        me, ot = np.where(yr == c)[0], np.where(yr != c)[0]
        order = np.argsort(gp[ot], kind="stable")
        gs, lps = gp[ot][order], lp[ot][order]
        for i in me:
            w = np.exp(-0.5 * ((lp[i] - lp[ot]) / H) ** 2)
            E[i] = w @ gp[ot] / w.sum()
            P[i] = w @ rg[ot] / w.sum()
            ws = np.exp(-0.5 * ((lp[i] - lps) / H) ** 2)
            cw = np.cumsum(ws)
            M[i] = gs[np.searchsorted(cw, 0.5 * cw[-1])]
    return E, P, M


def display_curve(A, picks=(1, 2, 5, 10, 20, 32, 50, 64, 100, 128, 150, 180, 210)):
    lp = np.log(A.overall.values.astype(float))
    gp = A.gp7.values.astype(float)
    rg = (A.gp7.values >= 200).astype(float)
    rows = []
    for p in picks:
        w = np.exp(-0.5 * ((np.log(p) - lp) / H) ** 2)
        o = np.argsort(gp, kind="stable")
        cw = np.cumsum(w[o])
        med = gp[o][np.searchsorted(cw, 0.5 * cw[-1])]
        rows.append([p, f"{w @ gp / w.sum():.0f}", f"{med:.0f}", f"{100 * (w @ rg) / w.sum():.0f}%",
                     f"{100 * (w @ (gp == 0)) / w.sum():.0f}%"])
    return rows


class Scorer:
    """Per-class arrays for one player set; counts hits/n by 64 strata (pos x dir x band x size) for a projected-slot vector."""

    def __init__(self, D, rounds):
        self.cls = []
        for y, g in D.groupby("year", sort=True):
            g = g.sort_values("overall")
            slots = np.sort(g.overall.values)
            self.cls.append(dict(
                year=y, idx=g.index.values, overall=g.overall.values, rnd=g["round"].values, slots=slots,
                slot_rnd=np.array([round_of(rounds[y], int(o)) for o in slots]),
                pos=(g.pos.values == "D").astype(int),
                band=np.select([g["round"].values == 1, g["round"].values == 2, g["round"].values <= 4], [0, 1, 2], 3),
                res={"gp7": np.sign(g.gp7.values - g.E.values),
                     "gp7_tie": np.where(g.gp7.values == g.M.values, 0, np.sign(g.gp7.values - g.E.values)),
                     "reg": np.sign((g.gp7.values >= 200).astype(float) - g.P.values)}))
        self.years = [c["year"] for c in self.cls]

    def project(self, c, order_vals):
        k = pd.Series(order_vals).rank(method="first").astype(int).values
        return c["slots"][k - 1], c["slot_rnd"][k - 1]

    def counts(self, proj_by_class):
        """proj_by_class: list of (proj_slot, proj_round). Returns {(def, outcome): (Hits[class,64], N[class,64])}."""
        out = {(d, o): (np.zeros((len(self.cls), 64)), np.zeros((len(self.cls), 64))) for d in DEFS for o in OUTCOMES}
        for ci, (c, (ps, pr)) in enumerate(zip(self.cls, proj_by_class)):
            gap = ps - c["overall"]
            dirn = (gap > 0).astype(int)
            size = np.digitize(np.abs(gap), [32, 64, 128])
            stratum = ((c["pos"] * 2 + dirn) * 4 + c["band"]) * 4 + size
            dis = {"round": pr != c["rnd"], "32": np.abs(gap) >= 32}
            for o in OUTCOMES:
                res = c["res"][o]
                hit = ((dirn == 0) & (res > 0)) | ((dirn == 1) & (res < 0))
                for d in DEFS:
                    m = dis[d] & (res != 0)
                    out[(d, o)][0][ci] = np.bincount(stratum[m & hit], minlength=64)
                    out[(d, o)][1][ci] = np.bincount(stratum[m], minlength=64)
        return out

    def observed(self, order_col, D):
        return self.counts([self.project(c, D.loc[c["idx"], order_col].values) for c in self.cls])

    def player_proj(self, order_col, D):
        ps, pr = pd.Series(np.nan, index=D.index), pd.Series(np.nan, index=D.index)
        for c in self.cls:
            a, b = self.project(c, D.loc[c["idx"], order_col].values)
            ps[c["idx"]], pr[c["idx"]] = a, b
        return ps, pr

    def null(self, rng):
        acc = {k: ([], []) for k in [(d, o) for d in DEFS for o in OUTCOMES]}
        for _ in range(NPERM):
            proj = []
            for c in self.cls:
                p = rng.permutation(len(c["slots"]))
                proj.append((c["slots"][p], c["slot_rnd"][p]))
            r = self.counts(proj)
            for k in acc:
                acc[k][0].append(r[k][0]); acc[k][1].append(r[k][1])
        return {k: (np.array(v[0]), np.array(v[1])) for k, v in acc.items()}


# stratum index -> variables
_ST = np.arange(64)
VAR = {"size": _ST % 4, "band": (_ST // 4) % 4, "dir": (_ST // 16) % 2, "pos": _ST // 32}
CELLS = [("all", {})] + [(f"projected {DIRS[d]}", {"dir": d}) for d in range(2)] + \
    [(f"size {SIZES[s]}", {"size": s}) for s in range(4)] + [(f"actual {BANDS[b]}", {"band": b}) for b in range(4)] + \
    [(f"{'forwards' if p == 0 else 'defensemen'}", {"pos": p}) for p in range(2)] + \
    [(f"{DIRS[d]}, actual {BANDS[b]}", {"dir": d, "band": b}) for d in range(2) for b in range(4)]


def cell_mask(filt):
    m = np.ones(64, bool)
    for k, v in filt.items():
        m &= VAR[k] == v
    return m


def group_ids(filt):
    keys = {"pos", "dir", "band"} | set(filt)
    g = np.zeros(64, int)
    for k in sorted(keys):
        g = g * 4 + VAR[k]
    return g


def onehot(mask, gid):
    vals = np.unique(gid[mask])
    G = np.zeros((64, len(vals)))
    for j, v in enumerate(vals):
        G[mask & (gid == v), j] = 1.0
    return G


def matched_excess(h, n, ph, pn, G):
    """h, n: observed (or per-shuffle / per-bootstrap, leading axes allowed) counts over 64 strata; ph, pn: pooled null
    counts (same leading axes or none). Excess = sum over matched groups of (hits - n x null rate) / sum of n, groups with
    no null rows dropped."""
    hg, ng, phg, png = h @ G, n @ G, ph @ G, pn @ G
    ok = (ng > 0) & (png > 0)
    rg = np.where(png > 0, phg / np.where(png > 0, png, 1), 0.0)
    num = np.where(ok, hg - ng * rg, 0.0).sum(-1)
    den = np.where(ok, ng, 0.0).sum(-1)
    return np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)


def evaluate(obs, nul, boot_idx, filt):
    """One cell: observed rate, null mean/range/p, raw + matched excess, bootstrap CIs. Returns dict + boot matched array."""
    Hc, Nc = obs
    Hs, Ns = nul
    mask = cell_mask(filt)
    G = onehot(mask, group_ids(filt))
    n, h = Nc[:, mask].sum(), Hc[:, mask].sum()
    rate = h / n if n else np.nan
    nr = Hs[:, :, mask].sum((1, 2)) / np.maximum(Ns[:, :, mask].sum((1, 2)), 1)
    PH, PN = Hs.sum(0), Ns.sum(0)          # pooled over shuffles, per class x stratum
    me = float(matched_excess(Hc.sum(0), Nc.sum(0), PH.sum(0), PN.sum(0), G))
    me_null = matched_excess(Hs.sum(1), Ns.sum(1), PH.sum(0), PN.sum(0), G)
    hb, nb = Hc[boot_idx].sum(1), Nc[boot_idx].sum(1)        # (NBOOT, 64)
    phb, pnb = PH[boot_idx].sum(1), PN[boot_idx].sum(1)
    nn = nb[:, mask].sum(1)
    br = np.where(nn > 0, hb[:, mask].sum(1) / np.maximum(nn, 1), np.nan)
    bx = br - phb[:, mask].sum(1) / np.maximum(pnb[:, mask].sum(1), 1)
    bm = matched_excess(hb, nb, phb, pnb, G)
    q = lambda a: np.nanquantile(np.asarray(a, float), [0.025, 0.975])  # noqa: E731
    null_mean = PH[:, mask].sum() / PN[:, mask].sum()
    return dict(n=int(n), hits=int(h), rate=rate, rate_lo=q(br)[0], rate_hi=q(br)[1],
                null_mean=null_mean, null_lo=np.quantile(nr, 0.025), null_hi=np.quantile(nr, 0.975),
                p_ge=float(np.mean(nr >= rate - 1e-12)), raw_excess=rate - null_mean, raw_lo=q(bx)[0], raw_hi=q(bx)[1],
                matched=me, matched_lo=q(bm)[0], matched_hi=q(bm)[1],
                matched_null_lo=np.nanquantile(me_null, 0.025), matched_null_hi=np.nanquantile(me_null, 0.975)), bm


def call(r):
    if r["rate"] > r["null_hi"] and r["matched_lo"] > 0:
        return "PAID OFF MORE OFTEN THAN CHANCE"
    if r["rate"] < r["null_lo"] and r["matched_hi"] < 0:
        return "PAID OFF LESS OFTEN THAN CHANCE"
    parts = []
    parts.append("rate inside the null range" if r["null_lo"] <= r["rate"] <= r["null_hi"] else
                 ("rate above the null range" if r["rate"] > r["null_hi"] else "rate below the null range"))
    parts.append("matched-excess CI includes 0" if r["matched_lo"] <= 0 <= r["matched_hi"] else
                 ("matched-excess CI above 0" if r["matched_lo"] > 0 else "matched-excess CI below 0"))
    return "NOT DISTINGUISHABLE FROM CHANCE (" + "; ".join(parts) + ")"


def pc(x, d=0):
    return f"{100 * x:.{d}f}%" if np.isfinite(x) else "-"


def pts(x):
    return f"{100 * x:+.1f}" if np.isfinite(x) else "-"


def row_md(label, r):
    return [label, r["n"], r["hits"], f"{pc(r['rate'], 1)} ({pc(r['rate_lo'])}-{pc(r['rate_hi'])})",
            f"{pc(r['null_mean'], 1)} ({pc(r['null_lo'])}-{pc(r['null_hi'])})", f"{r['p_ge']:.3f}",
            f"{pts(r['raw_excess'])} ({pts(r['raw_lo'])} to {pts(r['raw_hi'])})",
            f"{pts(r['matched'])} ({pts(r['matched_lo'])} to {pts(r['matched_hi'])})",
            f"{pts(r['matched_null_lo'])} to {pts(r['matched_null_hi'])}"]


HEAD = ["cell", "disagreements (with result)", "hits", "hit rate (95% CI, classes)", "null mean (95% range)",
        "share of shuffles >= observed", "raw excess, pts (CI)", "matched excess, pts (CI)", "matched excess null range"]


def main():
    fr = json.load(open(os.path.join(STUDY, "frozen", "frozen_dev.json")))
    rounds, birth = {}, {}
    for y in YEARS:
        recs = json.load(open(os.path.join(S.CACHE, f"records_draft_{y}.json")))["data"]
        rounds[y] = {int(p["overallPickNumber"]): int(p["roundNumber"]) for p in recs}
        for p in recs:
            if p.get("playerId") and p.get("birthDate"):
                birth[(y, int(p["playerId"]))] = p["birthDate"][:10]
    pg = pd.read_csv(os.path.join(STUDY, "page_ratings_2005_2026.csv"))
    A = pg[(pg.pos != "G") & pg.year.isin(YEARS) & (pg.rated == True) & pg.rating_rank.notna()].copy()  # noqa: E712
    assert (A.label == "back-test").all() and A.gp7.notna().all()
    assert not A.duplicated(["pid"]).any(), "player counted twice"
    A = A.reset_index(drop=True)
    A["E"], A["P"], A["M"] = kernel_expectations(A)
    rng = np.random.default_rng(SEED)

    out = ["# EXPLORATORY: when the stats projection disagreed with the team's pick, whose view did the career support? "
           "(NHL draft 2005-2019)", "",
           "**EXPLORATORY.** Owner question 12/17, method committed then computed 12/18, after the preregistered test read "
           "(PREREG s9: anything chosen after step 4 is exploratory). Not evidence for any preregistered call (P1, P2, P3). Not "
           "for the page or posts without a blind audit. Script: `exploratory/disagreement_scorecard.py`; all cells: "
           "`exploratory/disagreement_scorecard.csv`.", "", PLAIN, "", CAVEATS, "", METHOD, ""]

    csv_rows = []

    def run_block(scorer, obs_by_order, nul, years_label, keep_boot=False):
        idxs = rng.integers(0, len(scorer.cls), (NBOOT, len(scorer.cls)))
        res, boots = {}, {}
        for order, obs in obs_by_order.items():
            for (d, o) in obs:
                for cname, filt in CELLS:
                    r, bm = evaluate(obs[(d, o)], nul[(d, o)], idxs, filt)
                    res[(order, d, o, cname)] = r
                    boots[(order, d, o, cname)] = bm
                    csv_rows.append({"classes": years_label, "order": order, "disagreement": d, "outcome": o, "cell": cname,
                                     **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}})
        return res, boots, idxs

    # ---- 1. stats scorecard, 2005-2019 ------------------------------------------------------------------------------------
    SA = Scorer(A, rounds)
    obsA = SA.observed("rating_rank", A)
    nulA = SA.null(rng)
    resA, _, _ = run_block(SA, {"stats": obsA}, nulA, "2005-2019")
    head = resA[("stats", "round", "gp7", "all")]
    A["proj_slot"], A["proj_round"] = SA.player_proj("rating_rank", A)

    n_dis = int((A.proj_round != A["round"]).sum())
    out += ["## 1. Slot expectation (leave-one-class-out curves; shown here pooled over all 15 classes for reference)", "",
            S.L.md(["overall pick", "expected gp7 (mean)", "typical gp7 (median)", "regular (200+ gp7) rate", "0 NHL GP"],
                   display_curve(A)), "",
            f"Rated skaters 2005-2019: {len(A)} (F {int((A.pos == 'F').sum())}, D {int((A.pos == 'D').sum())}). "
            f"Primary disagreements (projected round != actual round): {n_dis} ({pc(n_dis / len(A))}); "
            f"of these, {int(((A.proj_round != A['round']) & (A.gp7 == 0)).sum())} played 0 NHL games in 7 seasons.", "",
            f"**Headline call (stats, primary disagreement, gp7): {call(head)}.**", ""]

    for d in DEFS:
        for o in OUTCOMES:
            cells = CELLS if (d, o) == ("round", "gp7") else CELLS[:3]
            out += [f"## 2{'abcdef'[list(DEFS).index(d) * 3 + list(OUTCOMES).index(o)]}. Stats scorecard 2005-2019: "
                    f"disagreement = {DEFS[d]}; outcome = {OUTCOMES[o]}", "",
                    S.L.md(HEAD, [row_md(c, resA[("stats", d, o, c)]) for c, _ in cells]), ""]

    # ---- 2. Central Scouting vs stats on the common set, 2008-2019 -------------------------------------------------------
    B = A[A.year.isin(CS_YEARS)].copy()
    B["birth"] = [birth.get((y, p)) for y, p in zip(B.year, B.pid)]
    assert B.birth.notna().all()
    B = S.css_join(B, CS_YEARS)
    B["cs_pred"] = S.css_predict(fr["css_map"], B)
    C = B[B.css_list.notna()].copy()
    SC = Scorer(C, rounds)
    obsC = {"stats": SC.observed("rating_rank", C), "CS": SC.observed("cs_pred", C)}
    nulC = SC.null(rng)
    resC, bootC, _ = run_block(SC, obsC, nulC, "2008-2019 common set")
    C["st_slot"], C["st_round"] = SC.player_proj("rating_rank", C)
    C["cs_slot"], C["cs_round"] = SC.player_proj("cs_pred", C)

    out += ["## 3. Central Scouting vs the stats, same players (2008-2019 rated skaters with a CS final rank)", "",
            f"Common set: {len(C)} of {len(B)} rated skaters 2008-2019 ({pc(len(C) / len(B))}). Primary disagreements: "
            f"stats {int((C.st_round != C['round']).sum())}, CS {int((C.cs_round != C['round']).sum())}; "
            f"both disagree in the same direction {int(((C.st_round != C['round']) & (C.cs_round != C['round']) & (np.sign(C.st_slot - C.overall) == np.sign(C.cs_slot - C.overall))).sum())}.", "",
            f"**Call, stats (common set): {call(resC[('stats', 'round', 'gp7', 'all')])}.**", "",
            f"**Call, Central Scouting: {call(resC[('CS', 'round', 'gp7', 'all')])}.**", ""]
    diff_rows = []
    for d in DEFS:
        for o in OUTCOMES:
            for cname, _ in CELLS[:3] + CELLS[7:11]:
                rs, rc = resC[("stats", d, o, cname)], resC[("CS", d, o, cname)]
                dm = rc["matched"] - rs["matched"]
                bd = bootC[("CS", d, o, cname)] - bootC[("stats", d, o, cname)]
                lo, hi = np.nanquantile(bd, [0.025, 0.975])
                verdict = "" if not (d == "round" and o == "gp7" and cname == "all") else \
                    (" **CS more**" if lo > 0 else (" **CS less**" if hi < 0 else " **no clear difference**"))
                diff_rows.append([DEFS[d].split(" (")[0], o, cname, f"{rs['n']} / {rc['n']}",
                                  f"{pc(rs['rate'], 1)} / {pc(rc['rate'], 1)}", f"{pc(rs['null_mean'], 1)} / {pc(rc['null_mean'], 1)}",
                                  f"{pts(rs['matched'])} / {pts(rc['matched'])}", f"{pts(dm)} ({pts(lo)} to {pts(hi)}){verdict}"])
                csv_rows.append({"classes": "2008-2019 common set", "order": "CS minus stats", "disagreement": d, "outcome": o,
                                 "cell": cname, "matched": round(dm, 4), "matched_lo": round(lo, 4), "matched_hi": round(hi, 4)})
    out += ["### 3a. Side by side (stats / CS), with CS minus stats in matched excess (95% CI, same class bootstrap draws)", "",
            S.L.md(["disagreement", "outcome", "cell", "n stats / CS", "hit rate stats / CS", "null mean stats / CS",
                    "matched excess, pts, stats / CS", "CS minus stats, matched (CI)"], diff_rows), ""]
    for order in ("stats", "CS"):
        out += [f"### 3{'b' if order == 'stats' else 'c'}. {order} on the common set: primary disagreement, gp7 (all cells)", "",
                S.L.md(HEAD, [row_md(c, resC[(order, "round", "gp7", c)]) for c, _ in CELLS]), ""]

    # ---- 3. lists ---------------------------------------------------------------------------------------------------------
    A["gap"] = A.proj_slot - A.overall
    dis = A.proj_round != A["round"]
    cols = ["name", "year", "pos", "proj_slot", "proj_round", "overall", "round", "team", "E", "gp7", "gp_career"]

    def lst(df):
        return [[r["name"], r["year"], r["pos"], f"{int(r['proj_slot'])} (rd {int(r['proj_round'])})",
                 f"{int(r['overall'])} (rd {int(r['round'])}, {r['team']})", f"{r['E']:.0f}", int(r["gp7"]), int(r["gp_career"])]
                for _, r in df.iterrows()]
    LH = ["player", "class", "pos", "stats projected slot", "actual pick", "slot's expected gp7", "gp7", "career NHL GP"]
    early = A[dis & (A.gap < 0) & (A.gp7 >= 200)].assign(a=lambda x: -x.gap).sort_values(["a", "gp7"], ascending=False).head(15)
    late = A[dis & (A.gap > 0) & (A.gp7 < 200)].sort_values(["gap", "gp7"], ascending=[False, True]).head(15)
    out += ["## 4. The 15 largest disagreements each way where the regular (200+ gp7) outcome went the stats' way (facts only)", "",
            "### 4a. Stats projected him much earlier than he was picked; he played 200+ NHL games in 7 seasons", "",
            S.L.md(LH, lst(early[cols])), "",
            "### 4b. Stats projected him much later than he was picked; he played under 200 NHL games in 7 seasons", "",
            S.L.md(LH, lst(late[cols])), "",
            f"Pool sizes: projected earlier and 200+ gp7: {int((dis & (A.gap < 0) & (A.gp7 >= 200)).sum())} of "
            f"{int((dis & (A.gap < 0)).sum())} projected-earlier disagreements; projected later and under 200 gp7: "
            f"{int((dis & (A.gap > 0) & (A.gp7 < 200)).sum())} of {int((dis & (A.gap > 0)).sum())}.", "",
            "These lists use the regular (200+ gp7) outcome, so a player can appear in 4b while beating his slot on games "
            "(Slava Voynov: 190 gp7 vs 129 expected; his last NHL games were 6 in 2014-15). "
            "Outcomes can also reflect injuries, opportunity and team depth; the rows describe draft decisions, not players.", ""]

    pd.DataFrame(csv_rows).to_csv(os.path.join(HERE, "disagreement_scorecard.csv"), index=False)
    open(os.path.join(HERE, "disagreement_scorecard.md"), "w").write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()

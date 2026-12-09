import pickle, numpy as np, collections
P = pickle.load(open('players.pkl', 'rb'))
e = [0, 3, 6, 9, 12, 15, 18, 25]
def c7(r): return np.stack([r[a:b].sum(0) for a, b in zip(e[:-1], e[1:])])   # 7 x 5
print('player-seasons', len(P))
# ---- FE curve: Poisson, player-season FE + bin FE, IPF; standardised
def fe(grp, season_lo=0, season_hi=99999999, excl=None):
    keys = [k for k in P if k[2] == grp and season_lo <= k[0] <= season_hi]
    X = np.stack([c7(P[k]) for k in keys])  # n x 7 x 5
    ex = X[:, :, 0] / 3600.0  # hours
    res = {}
    for name, col in (('xgf', 1), ('xga', 2)):
        y = X[:, :, col]
        a = np.ones(len(keys)); b = np.ones(7)
        for _ in range(300):
            a = y.sum(1) / np.maximum((ex * b).sum(1), 1e-12)
            b = y.sum(0) / np.maximum((ex * a[:, None]).sum(0), 1e-12)
        a = np.where(np.isfinite(a), a, 0)
        # standardise: exposure-weighted mean of a over all exposure
        w = ex.sum(1); m = (a * w).sum() / w.sum()
        res[name] = b * m / (b[1] * m) * 0 + b * m
    F, A = res['xgf'], res['xga']
    return F / (F + A), A, F, len(keys)
for g, gn in ((0, 'F'), (1, 'D')):
    sh, A, F, n = fe(g); print(gn, 'FE xGsh', np.round(sh, 3).tolist(), 'xGA60', np.round(A, 2).tolist(), 'n_ps', n)
    sh, A, F, n = fe(g, 20262027, 20262027); print(gn, 'FE 2026-27 only', np.round(sh, 3).tolist())
    sh, A, F, n = fe(g, 0, 20252026); print(gn, 'FE 2017-26', np.round(sh, 3).tolist())
# ---- individual differences
for g, gn in ((0, 'F'), (1, 'D')):
    pl = collections.defaultdict(lambda: collections.defaultdict(lambda: np.zeros(4)))  # pid -> season -> [cf_e, ca_e, cf_l, ca_l]; plus exposure
    ex = collections.defaultdict(lambda: np.zeros(2)); exs = collections.defaultdict(lambda: collections.defaultdict(lambda: np.zeros(2)))
    for (s, p, gg), r in P.items():
        if gg != g: continue
        early, late = r[3:9], r[9:]
        v = np.array([early[:, 3].sum(), early[:, 4].sum(), late[:, 3].sum(), late[:, 4].sum()])
        x = np.array([early[:, 0].sum(), late[:, 0].sum()]) / 60.0
        pl[p][s] += v; ex[p] += x; exs[p][s] += x
    q = [p for p in ex if ex[p][0] >= 600 and ex[p][1] >= 600]
    q2 = [p for p in ex if ex[p][0] >= 600 and ex[p][1] >= 300]
    print(gn, 'qualifying (>=600 min both) n=', len(q), ' (late>=300 min) n=', len(q2))
    for thr_l, lab in ((600, '600/600'), (300, '600/300'), (150, '600/150')):
        qq = [p for p in ex if ex[p][0] >= 600 and ex[p][1] >= thr_l]
        def stat(v): return v[2] / max(v[2] + v[3], 1) - v[0] / max(v[0] + v[1], 1)
        obs, od, ev, w = [], [], [], []
        for p in qq:
            tot = sum(pl[p].values()); obs.append(stat(tot))
            o = sum((v for s, v in pl[p].items() if (s // 10000) % 2 == 1), np.zeros(4)); e_ = sum((v for s, v in pl[p].items() if (s // 10000) % 2 == 0), np.zeros(4))
            od.append(stat(o)); ev.append(stat(e_))
        ok = [i for i in range(len(qq)) if min(sum(pl[qq[i]][s] for s in pl[qq[i]] if (s // 10000) % 2 == 1).sum() if any((s // 10000) % 2 == 1 for s in pl[qq[i]]) else 0, 1) > 0 and any((s // 10000) % 2 == 0 for s in pl[qq[i]])]
        od, ev = np.array(od), np.array(ev)
        # Poisson-noise SD of stat: late share var ~ .25/(n_l) ; early .25/n_e
        sd_noise = np.mean([np.sqrt(.25 / max(sum(pl[p].values())[2:].sum(), 1) + .25 / max(sum(pl[p].values())[:2].sum(), 1)) for p in qq])
        obs = np.array(obs)
        r = np.corrcoef(od[ok], ev[ok])[0, 1] if len(ok) > 3 else float('nan')
        print(gn, lab, 'n', len(qq), 'n_both_parities', len(ok), 'mean', obs.mean().round(3), 'SD obs', obs.std().round(3), 'SD noise', round(sd_noise, 3), 'implied talent SD', round(np.sqrt(max(obs.var() - sd_noise ** 2, 0)), 3), 'odd/even r', round(r, 2))

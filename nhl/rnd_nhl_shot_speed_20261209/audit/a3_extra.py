"""Audit step 3: spot-check EDGE rows, attrition/selection, within-player (FE) version, model-C mix coefficients, min-attempt sensitivity."""
import glob, json, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out')
CACHE = 'nhl/rnd_nhl_shot_speed_20261209/cache/edge'
STUDY = os.path.dirname(HERE)
log = []
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); log.append(s)
# --- spot check 5 EDGE player-seasons: raw JSON vs study out/edge_speed.csv vs my ps_audit
ed = pd.read_csv(f'{STUDY}/out/edge_speed.csv'); mine = pd.read_csv(f'{OUT}/ps_audit.csv')
smp = ed[ed.top_mph.notna()].sample(5, random_state=11)
P('== spot check 5 EDGE player-seasons (ids only) ==')
for _, r in smp.iterrows():
    fn = f'{CACHE}/{int(r.season)}{int(r.season)+1}/{int(r.shooter)}.json'; j = json.load(open(fn))['shotSpeedDetails']
    mm = mine[(mine.season == r.season) & (mine.shooter == r.shooter)].iloc[0]
    P(f'  season {int(r.season)} pid {int(r.shooter)}: raw top {j["topShotSpeed"]["imperial"]:.2f} avg {j["avgShotSpeed"]["imperial"]:.2f} bands '
      f'{j["shotAttempts70To80"]["value"]}/{j["shotAttempts80To90"]["value"]}/{j["shotAttempts90To100"]["value"]}/{j["shotAttemptsOver100"]["value"]} | '
      f'study csv top {r.top_mph:.2f} avg {r.avg_mph:.2f} {int(r.b70_80)}/{int(r.b80_90)}/{int(r.b90_100)}/{int(r.b100p)} | audit top {mm.top:.2f} avg {mm.avg:.2f}')
# full-table agreement
mg = mine.merge(ed, on=['season', 'shooter'], suffixes=('', '_s'))
P('  all rows: max |top diff|', float((mg.top - mg.top_mph).abs().max()), 'max |avg diff|', float((mg.avg - mg.avg_mph).abs().max()), 'n', len(mg))
# study player_seasons vs mine
sp = pd.read_csv(f'{STUDY}/out/player_seasons.csv'); sp = sp[sp.n_unb >= 50].merge(mine, on=['season', 'shooter'], suffixes=('_s', ''))
P('  player-seasons vs study build: n', len(sp), 'max |goals diff|', int((sp.goals_s - sp.goals).abs().max()), 'max |xG diff|', float((sp.xg_s - sp.xg).abs().max()),
  'max |n diff|', int((sp.n_unb - sp.n).abs().max()), 'max |n_all diff|', int((sp.n_all_s - sp.n_all).abs().max()))
# --- load analysis frame
d = mine[mine.top.notna() & mine.avg.notna()].reset_index(drop=True)
d['M1'] = (d.goals - d.xg) / d.n * 100; d['hard'] = (d.b80 + d.b90 + d.b100) / d.n_all * 100
for c, s in [('slap_sh', 'slap'), ('tip_sh', 'tip'), ('back_sh', 'back'), ('pp_sh', 'pp'), ('reb_sh', 'reb'), ('rush_sh', 'rush')]: d[c] = d[s] / d.n
d['dist_m'] = d.dist / d.n; d['logatt'] = np.log(d.n_all); d['ow_sh'] = d.ow / d.sk.clip(lower=1); d['ce_sh'] = d.ce / d.sk.clip(lower=1)
COV = ['slap_sh', 'tip_sh', 'back_sh', 'dist_m', 'pp_sh', 'reb_sh', 'rush_sh', 'logatt']; NC = ['ow_sh', 'ce_sh']
def z(df, c):
    g = df.groupby(['season', 'grp'])[c]; return ((df[c] - g.transform('mean')) / g.transform('std')).fillna(0.0)
for c in ['top', 'avg', 'hard'] + COV + NC: d['z_' + c] = z(d, c)
d['cell'] = d.season.astype(str) + d.grp
def wls(X, y, w):
    s = np.sqrt(w); return np.linalg.lstsq(X * s[:, None], y * s, rcond=None)[0]
def fit(dd, cols, fe_cells=True):
    cs = sorted(dd.cell.unique()); X = np.column_stack([(dd.cell.values == c).astype(float) for c in cs] + [dd['z_' + c].values for c in cols])
    return wls(X, dd.M1.values, dd.n.values.astype(float))[len(cs):]
b = fit(d, ['top'] + COV + NC); P('\n== model C coefficients (hardest shot spec) ==', dict(zip(['top'] + COV + NC, b.round(3))))
b = fit(d, ['avg'] + COV + NC); P('model C coefficients (avg speed spec)', dict(zip(['avg'] + COV + NC, b.round(3))))
# --- within-player (player fixed effects): speed change within a player vs his finishing change
def within(dd, cols):
    dd = dd.copy(); w = dd.n.astype(float)
    cs = sorted(dd.cell.unique())
    X = np.column_stack([(dd.cell.values == c).astype(float) for c in cs] + [dd['z_' + c].values for c in cols]); y = dd.M1.values
    # weighted demean by player
    cnt = dd.groupby('shooter').shooter.transform('size').values; keep = cnt >= 2
    dd, X, y, w = dd[keep], X[keep], y[keep], w[keep].values
    sw = pd.Series(w, index=dd.index).groupby(dd.shooter.values).transform('sum').values
    Xd = X - np.column_stack([pd.Series(X[:, j] * w, index=dd.index).groupby(dd.shooter.values).transform('sum').values / sw for j in range(X.shape[1])])
    yd = y - pd.Series(y * w, index=dd.index).groupby(dd.shooter.values).transform('sum').values / sw
    return wls(Xd, yd, w)[len(cs):]
P('\n== within-player (player FE) slopes; players with >= 2 seasons ==')
for sp_ in ['top', 'avg']:
    P(f'  {sp_}: FE model A {within(d, [sp_])[0]:+.3f}   FE model C {within(d, [sp_] + COV + NC)[0]:+.3f}   (pooled A/C for reference above)')
# --- attrition: qualifying in s but not s+1
a = d.set_index(['shooter', 'season']).index
d['has_next'] = [(p, s + 1) in a for p, s in zip(d.shooter, d.season)]
e = d[d.season < 2025]
P('\n== attrition (season s qualified, season s+1 not qualified/EDGE-less), s=2021..24 ==')
P('  share with a next-season pair:', round(e.has_next.mean(), 3), ' F', round(e[e.grp == 'F'].has_next.mean(), 3), ' D', round(e[e.grp == 'D'].has_next.mean(), 3))
for c in ['z_avg', 'z_top', 'z_hard']:
    P(f'  mean {c} (kept vs dropped): {e[e.has_next][c].mean():+.3f} vs {e[~e.has_next][c].mean():+.3f}')
P('  mean M1 kept vs dropped', round(float(np.average(e[e.has_next].M1, weights=e[e.has_next].n)), 3), round(float(np.average(e[~e.has_next].M1, weights=e[~e.has_next].n)), 3),
  ' mean n kept vs dropped', round(e[e.has_next].n.mean(), 1), round(e[~e.has_next].n.mean(), 1))
# --- minimum attempts sensitivity on y2y finishing r and on (a)
P('\n== min-attempts sensitivity: model A / C avg and top slope at thresholds ==')
for t in [50, 100, 150, 250]:
    s = d[d.n >= t].reset_index(drop=True)
    for c in ['z_top', 'z_avg']:
        pass
    ra = [fit(s, [sp_])[0] for sp_ in ['top', 'avg']]; rc = [fit(s, [sp_] + COV + NC)[0] for sp_ in ['top', 'avg']]
    P(f'  n>={t}: rows {len(s)}  A top {ra[0]:+.3f} avg {ra[1]:+.3f} | C top {rc[0]:+.3f} avg {rc[1]:+.3f}')
# unweighted
P('\n== weighting sensitivity (unweighted OLS), model A / C ==')
for sp_ in ['top', 'avg']:
    def ols(cols):
        cs = sorted(d.cell.unique()); X = np.column_stack([(d.cell.values == c).astype(float) for c in cs] + [d['z_' + c].values for c in cols])
        return wls(X, d.M1.values, np.ones(len(d)))[len(cs)]
    P(f'  {sp_}: A {ols([sp_]):+.3f}  C {ols([sp_] + COV + NC):+.3f}')
# --- leak check on (b): does P's pair share players across folds? count players appearing in >1 fold
P('\n== (b) leave-one-pair-out: player overlap across folds ==')
ps_ = d[d.season < 2025]; pairs_ = ps_[ps_.has_next]
multi = pairs_.groupby('shooter').season.nunique()
P('  players with pairs in >1 fold:', int((multi > 1).sum()), 'of', len(multi), ' pairs belonging to such players:', int(pairs_.shooter.isin(multi[multi > 1].index).sum()), 'of', len(pairs_))
open(f'{OUT}/a3_results.txt', 'w').write('\n'.join(log))

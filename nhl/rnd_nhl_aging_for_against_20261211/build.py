#!/usr/bin/env python3
"""build.py -- player-season 5v5 table + teammate / opponent quality for the NHL aging for/against study (R&D 2026-12-11).
Pre-registration: PREREG.md (read it first).

    nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_aging_for_against_20261211/build.py > nhl/rnd_nhl_aging_for_against_20261211/out/build.txt

Same game construction as nhl/rnd_nhl_aging_20261209/build.py (shift charts + pbp via
nhl/rnd_linemates_points_20261205/build_onice.py; 5v5 = 5 skaters + 1 goalie per side by shift chart, periods 1-3; events need
situationCode 1551 and the 5v5 mask at second T-1, credited to the skaters on ice at T-1; walk-forward xG from shots.pkl,
scaled per season, games whose attempts do not line up 1:1 with shots.pkl are dropped). Adds per skater-game: on-ice
Fenwick (FF/FA), Corsi (CF/CA) and goals (GF/GA) at 5v5, and for every pair of skaters (i, j) in the game who share 5v5
seconds (teammates and opponents): shared seconds and j's FF, FA, CF, CA and individual 5v5 points WHILE i IS ON THE ICE.
Per season these give each teammate's / opponent's results AWAY from i, and from them the time-weighted teammate quality
(LQ) and opponent quality (QoC) of PREREG.md. Writes cache/tier.pkl (one row per player-season, git-ignored).
"""
import os
import sys
import gzip
import json
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MAIN = os.path.expanduser('~/projects/MLB2026')
sys.path.insert(0, os.path.join(REPO, 'nhl', 'rnd_linemates_points_20261205'))
import build_onice as BO  # noqa: E402

SHOTS = os.path.join(MAIN, 'nhl/rnd_nhl_b2b_how_20261209/cache/shots.pkl')
SEASON_FILE = os.path.expanduser('~/sql_practice/nhl/nhl_skaters.csv')
CACHE = os.path.join(HERE, 'cache')
UNBLOCKED = {'goal', 'shot-on-goal', 'missed-shot'}
SEASONS = list(range(2017, 2026))
NSEC = 4 * 1200
STATS = ['FF', 'FA', 'CF', 'CA', 'PTS']          # pair stats: j's value while i is on the ice
G = {}


def load_shots():
    sh = pd.read_pickle(SHOTS)
    sh['gid'] = sh['gid'].astype(str)
    sh['unb'] = sh['type'].isin(UNBLOCKED)
    m = sh['unb'] & (sh['en'] == 0)
    scale = sh[m].groupby('season_start')['goal'].sum() / sh[m].groupby('season_start')['xg'].sum()
    print('xG scale per season:', {int(k): round(v, 3) for k, v in scale.items()}, flush=True)
    sh['xgs'] = np.where(m, sh['xg'].fillna(0.0) * sh['season_start'].map(scale), 0.0)
    sh = sh[sh['season_start'].isin(SEASONS)]
    out = {}
    for gid, g in sh.groupby('gid', sort=False):
        out[gid] = (g['xgs'].to_numpy(np.float64), g['is_home'].to_numpy(np.int8), g['type'].to_numpy())
    return out


def game(gid):
    season = int(gid[:4]) * 10000 + int(gid[:4]) + 1
    pp = BO.pbp_path(gid, season)
    if pp is None:
        return gid, 'no_pbp', None
    d = json.loads(gzip.open(pp).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return gid, 'not_final', None
    sh, _src = BO.shift_rows(gid, season)
    if sh is None:
        return gid, 'no_shifts', None
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    pos = {r['playerId']: r['positionCode'] for r in d.get('rosterSpots', [])}
    rteam = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    xg_arr, ih_arr, ty_arr = G['shots'][gid]
    att = BO.attempts(d, {})
    if len(att) != len(xg_arr):
        return gid, 'attempt_mismatch', None
    for i, a in enumerate(att):
        if a[2] != ty_arr[i] or (a[1] == home) != bool(ih_arr[i]):
            return gid, 'attempt_mismatch', None

    allp, aidx, aiv = [], {}, []
    for r in sh:
        if r.get('typeCode') != 517 or r.get('period') is None or r['period'] > 4 or not r.get('startTime') or not r.get('endTime'):
            continue
        pid, tm = r['playerId'], r['teamId']
        if tm not in (home, away):
            continue
        off = (r['period'] - 1) * 1200
        a, b = BO.secs(r['startTime']), BO.secs(r['endTime'])
        a, b = max(0, min(a, 1200)), max(0, min(b, 1200))
        if b <= a:
            continue
        if pid not in aidx:
            aidx[pid] = len(allp)
            allp.append(pid)
        aiv.append((aidx[pid], off + a, off + b))
    if not allp:
        return gid, 'no_shifts', None
    on = np.zeros((len(allp), NSEC), dtype=bool)
    for i, a, b in aiv:
        on[i, a:b] = True
    ateam = np.array([rteam.get(p, -1) for p in allp])
    ag = np.array([pos.get(p) == 'G' for p in allp])
    nsk = {t: on[(ateam == t) & ~ag].sum(axis=0) for t in (home, away)}
    ngl = {t: on[(ateam == t) & ag].sum(axis=0) for t in (home, away)}
    fv = (nsk[home] == 5) & (nsk[away] == 5) & (ngl[home] == 1) & (ngl[away] == 1)
    fv[3 * 1200:] = False
    sk = np.where(~ag & np.isin(ateam, [home, away]))[0]
    n = len(sk)
    osk = on[sk]
    toi_all = osk.sum(axis=1)
    on5 = osk & fv
    toi5 = on5.sum(axis=1)
    team_sk = ateam[sk]
    row = {allp[i]: j for j, i in enumerate(sk)}

    # 5v5 events (same filter as the aging study)
    cols, etm, eunb, egoal, exg, roles = [], [], [], [], [], []
    g5, a1, a2, s5 = (np.zeros(n) for _ in range(4))
    for i, a in enumerate(att):
        pid, tm, typ, strength, per, t = a[0], a[1], a[2], a[8], a[12], a[13]
        if per is None or t is None or per > 3 or strength != '5v5' or tm not in (home, away):
            continue
        T = (per - 1) * 1200 + t
        col = max(T - 1, (per - 1) * 1200)
        if not fv[col]:
            continue
        cols.append(col)
        etm.append(tm)
        eunb.append(typ in UNBLOCKED)
        egoal.append(typ == 'goal')
        exg.append(xg_arr[i])
        rr = []
        if typ in ('goal', 'shot-on-goal') and pid in row:
            s5[row[pid]] += 1
        if typ == 'goal':
            for who, arr in ((pid, g5), (a[14], a1), (a[15], a2)):
                if who in row:
                    arr[row[who]] += 1
                    rr.append(row[who])
        roles.append(rr)
    ne = len(cols)
    E = osk[:, cols].astype(np.float64) if ne else np.zeros((n, 0))
    etm = np.array(etm)
    own = (team_sk[:, None] == etm[None, :]).astype(np.float64) if ne else np.zeros((n, 0))
    U = np.array(eunb, dtype=np.float64) if ne else np.zeros(0)
    Gl = np.array(egoal, dtype=np.float64) if ne else np.zeros(0)
    X = np.array(exg, dtype=np.float64) if ne else np.zeros(0)
    Pm = np.zeros((n, ne))
    for e, rr in enumerate(roles):
        for r_ in rr:
            Pm[r_, e] += 1
    EU = E * U
    # player totals (diagonal) + pair matrices M[i, j] = j's stat while i on ice
    M = {
        'FF': EU @ (EU * own).T,
        'FA': EU @ (EU * (1 - own)).T,
        'CF': E @ (E * own).T,
        'CA': E @ (E * (1 - own)).T,
        'PTS': E @ Pm.T,
    }
    Tsec = on5.astype(np.float64) @ on5.astype(np.float64).T
    EG = E * Gl
    gf = (EG * own).sum(axis=1)
    ga = (EG * (1 - own)).sum(axis=1)
    xgf = (E * own * X).sum(axis=1)
    xga = (E * (1 - own) * X).sum(axis=1)
    pl = pd.DataFrame({'gid': gid, 'pid': [allp[i] for i in sk], 'team': team_sk, 'pos': [pos.get(allp[i], '?') for i in sk],
                       'toi_all': toi_all, 'toi5': toi5, 'g5': g5, 'a1': a1, 'a2': a2, 's5': s5,
                       'FF': np.diag(M['FF']), 'FA': np.diag(M['FA']), 'CF': np.diag(M['CF']), 'CA': np.diag(M['CA']),
                       'GF': gf, 'GA': ga, 'xgf': xgf, 'xga': xga})
    pl = pl[pl['toi_all'] > 0]
    ii, jj = np.nonzero(Tsec)
    keep = ii != jj
    ii, jj = ii[keep], jj[keep]
    pids = np.array([allp[i] for i in sk], dtype=np.int64)
    pr = {'i': pids[ii], 'j': pids[jj], 'same': (team_sk[ii] == team_sk[jj]).astype(np.int8), 'sec': Tsec[ii, jj]}
    for k in STATS:
        pr[k] = M[k][ii, jj]
    return gid, 'ok', (pl, pr)


def league_rates(ps):
    """League rate per (season, grp) for each stat: sum / sum of 5v5 minutes over all skaters of the group."""
    lg = ps.groupby(['season_start', 'grp'])[['toi5', 'pts5', 'FF', 'FA', 'CF', 'CA']].sum()
    return {k: (lg[k] / lg['toi5']) for k in ['pts5', 'FF', 'FA', 'CF', 'CA']}


def shrink(r, m, K):
    return np.where(m > 0, (r * m + K) / (m + K), 1.0)


def quality(ps, pairs, season, K_list=(250.0, 1000.0), prev=None):
    """LQ (teammates) and QoC (opponents) for every player of one season. pairs: aggregated season pairs."""
    tot = ps[ps['season_start'] == season].set_index('player_id')
    lg = G['lg']
    pr = pairs.copy()
    pr['grp_j'] = tot['grp'].reindex(pr['j']).fillna('F').to_numpy()
    for k, tk in (('PTS', 'pts5'), ('FF', 'FF'), ('FA', 'FA'), ('CF', 'CF'), ('CA', 'CA')):
        lgr = np.where(pr['grp_j'] == 'D', lg[tk].get((season, 'D'), np.nan), lg[tk].get((season, 'F'), np.nan))
        tj = tot[tk].reindex(pr['j']).to_numpy()
        mj = tot['toi5'].reindex(pr['j']).to_numpy()
        m_away = mj - pr['sec'].to_numpy() / 60.0
        x_away = tj - pr[k].to_numpy()
        with np.errstate(divide='ignore', invalid='ignore'):
            r_away = np.where(m_away > 0, (x_away / np.maximum(m_away, 1e-9)) / lgr, 1.0)
        for K in K_list:
            pr[f'q_{k}_K{int(K)}'] = shrink(r_away, np.maximum(m_away, 0), K)
        if prev is not None:
            pv = prev.get(tk)
            q_prev = pv.reindex(pr['j']).to_numpy() if pv is not None else np.full(len(pr), np.nan)
            pr[f'qp_{k}'] = np.where(np.isfinite(q_prev), q_prev, 1.0)
    out = {}
    w = pr['sec'].to_numpy()
    for same, tag in ((1, 'LQ'), (0, 'QOC')):
        sel = pr['same'].to_numpy() == same
        sub = pr[sel]
        ws = w[sel]
        den = pd.Series(ws).groupby(sub['i'].to_numpy()).sum()
        qcols = [c for c in pr.columns if c.startswith('q_') or c.startswith('qp_')]
        for c in qcols:
            if tag == 'QOC' and c.startswith('qp_'):
                continue
            num = pd.Series(ws * sub[c].to_numpy()).groupby(sub['i'].to_numpy()).sum()
            out[f'{tag}_{c[2:] if c.startswith("q_") else "prev_" + c[3:]}'] = num / den
        out[f'{tag}_sec'] = den
    return pd.DataFrame(out)


def main():
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    G['shots'] = load_shots()                       # inherited by the forked workers (as the aging study)
    gids_all = sorted(G['shots'])
    sf = pd.read_csv(SEASON_FILE)[['season_start', 'player_id', 'age', 'position', 'name']]
    os.makedirs(CACHE, exist_ok=True)
    pls, pair_seasons, status_all = [], {}, []
    for season in SEASONS:
        gids = [g for g in gids_all if int(g[:4]) == season]
        if lim:
            gids = gids[:: max(1, len(gids) // lim)][:lim]
        with Pool(4) as pool:
            res = pool.map(game, gids, chunksize=25)
        status_all += [(r[0], r[1]) for r in res]
        ok = [r[2] for r in res if r[1] == 'ok']
        pl = pd.concat([o[0] for o in ok], ignore_index=True)
        pl['season_start'] = season
        pls.append(pl)
        pr = {k: np.concatenate([o[1][k] for o in ok]) for k in ok[0][1]}
        pr = pd.DataFrame(pr).groupby(['i', 'j', 'same'], as_index=False)[['sec'] + STATS].sum()
        pair_seasons[season] = pr
        print(f'season {season}: games ok {len(ok)} of {len(gids)}, pair rows {len(pr)}', flush=True)
    st = pd.Series([s for _, s in status_all]).value_counts()
    print('status:', st.to_dict())
    bad = [(g, s) for g, s in status_all if s != 'ok']
    print('dropped by season:', pd.Series([g[:4] for g, _ in bad], dtype=object).value_counts().sort_index().to_dict())
    pg = pd.concat(pls, ignore_index=True)
    teams = pg.groupby(['season_start', 'pid'])['team'].agg(lambda s: ','.join(str(t) for t in sorted(set(s))))
    sums = ['toi_all', 'toi5', 'g5', 'a1', 'a2', 's5', 'FF', 'FA', 'CF', 'CA', 'GF', 'GA', 'xgf', 'xga']
    ps = pg.groupby(['season_start', 'pid'])[sums].sum()
    ps['gp'] = pg.groupby(['season_start', 'pid']).size()
    ps['teams'] = teams
    ps['pbp_pos'] = pg.groupby(['season_start', 'pid'])['pos'].last()
    ps = ps.reset_index().rename(columns={'pid': 'player_id'})
    ps['toi_all'] /= 60.0
    ps['toi5'] /= 60.0
    ps['pts5'] = ps['g5'] + ps['a1'] + ps['a2']
    m = ps.merge(sf, on=['season_start', 'player_id'], how='left')
    print('player-seasons:', len(m), ' without age/position in the season file:', int(m['age'].isna().sum()),
          '(kept as teammates/opponents with the pbp position; dropped from the analysis table)')
    m['grp'] = np.where(m['position'].fillna(m['pbp_pos']) == 'D', 'D', 'F')
    # league rates over matched rows (the aging study's rule) -- used for teammates' relative quality too
    G['lg'] = league_rates(m[m['age'].notna()])
    lg = G['lg']
    # previous-season overall relative rate per player (sensitivity), shrunk with K = 250
    rel_all = {}
    for tk in ['pts5', 'FF', 'FA', 'CF', 'CA']:
        lgr = np.array([lg[tk].get((s, g), np.nan) for s, g in zip(m['season_start'], m['grp'])])
        r = (m[tk] / m['toi5'].where(m['toi5'] > 0)) / lgr
        rel_all[tk] = pd.Series(shrink(r.fillna(1.0).to_numpy(), m['toi5'].to_numpy(), 250.0),
                                index=pd.MultiIndex.from_arrays([m['season_start'], m['player_id']]))
    qs = []
    for season in SEASONS:
        prev = None
        if season - 1 in SEASONS:
            prev = {tk: rel_all[tk].xs(season - 1, level=0) for tk in rel_all}
        q = quality(m, pair_seasons[season], season, prev=prev)
        if season == SEASONS[0]:
            q = q[[c for c in q.columns if '_prev_' not in c]]
        q['season_start'] = season
        qs.append(q.rename_axis('player_id').reset_index())
    Q = pd.concat(qs, ignore_index=True)
    m = m.merge(Q, on=['season_start', 'player_id'], how='left')
    m = m[m['age'].notna()].copy()
    m['age'] = m['age'].astype(int)
    m.to_pickle(os.path.join(CACHE, 'tier.pkl'))
    # build checks
    print('games used by season:', pg.groupby('season_start')['gid'].nunique().to_dict())
    print('5v5 person-minutes by season:', m.groupby('season_start')['toi5'].sum().round(0).astype(int).to_dict())
    print('league FF = FA, CF = CA, GF = GA (sums over all skaters):', round(pg['FF'].sum()), round(pg['FA'].sum()),
          round(pg['CF'].sum()), round(pg['CA'].sum()), round(pg['GF'].sum()), round(pg['GA'].sum()))
    print('xGF = xGA check (league):', round(m['xgf'].sum(), 1), round(m['xga'].sum(), 1))
    print('individual 5v5 goals:', int(m['g5'].sum()), ' on-ice GF / 5:', round(pg['GF'].sum() / 5, 1))
    q_ = m[m['toi5'] >= 250]
    print('qualified (>= 250 5v5 min) player-seasons by group:', q_.groupby('grp').size().to_dict())
    print('teammate share of 5v5 seconds (LQ_sec / (4 * toi5 * 60)), qualified, median:',
          round(float((q_['LQ_sec'] / (4 * q_['toi5'] * 60)).median()), 4),
          ' opponents (QOC_sec / (5 * toi5 * 60)):', round(float((q_['QOC_sec'] / (5 * q_['toi5'] * 60)).median()), 4))
    for c in [c for c in m.columns if c.startswith('LQ_') or c.startswith('QOC_')]:
        if c.endswith('_sec'):
            continue
        x = q_[c]
        print(f'  {c:18s} qualified: n {x.notna().sum()}, mean {x.mean():.3f}, sd {x.std():.3f}, min {x.min():.3f}, max {x.max():.3f}')
    print('wrote cache/tier.pkl')


if __name__ == '__main__':
    main()

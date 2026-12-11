#!/usr/bin/env python3
"""AUDIT build (independent of build.py): per player-season 5v5 stats from shift charts + pbp + shots.pkl xG."""
import gzip, json, os
import numpy as np, pandas as pd
from multiprocessing import Pool
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
SC = f'{MAIN}/nhl/cache_shiftcharts'
PB = [f'{MAIN}/nhl/rnd_season_improvements_20261205/cache_pbp', f'{MAIN}/nhl/rnd_shots_goalies_st_20261119/cache_pbp']
HT = [f'{MAIN}/nhl/scouting_reports/cache/shifts_html']
SCR = SCRATCH
ATT = {'goal', 'shot-on-goal', 'missed-shot', 'blocked-shot'}
G = {}


def mmss(s):
    m, x = s.split(':')
    return int(m) * 60 + int(x)


def one(gid):
    season = gid[:4] + str(int(gid[:4]) + 1)
    pp = next((f'{d}/{season}/{gid}.json.gz' for d in PB if os.path.exists(f'{d}/{season}/{gid}.json.gz')), None)
    if not pp:
        return gid, 'no_pbp', None
    d = json.loads(gzip.open(pp).read())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return gid, 'not_final', None
    sp = f'{SC}/{season}/{gid}.json.gz'
    if os.path.exists(sp):
        sh = json.loads(gzip.open(sp).read())
    else:
        hp = next((f'{h}/{gid}.json.gz' for h in HT if os.path.exists(f'{h}/{gid}.json.gz')), None)
        if not hp:
            return gid, 'no_shifts', None
        sh = json.loads(gzip.open(hp).read())
    H, A = d['homeTeam']['id'], d['awayTeam']['id']
    ros = {r['playerId']: (r['teamId'], r['positionCode']) for r in d['rosterSpots']}
    plays = sorted(d['plays'], key=lambda p: p.get('sortOrder', 0))
    att = []
    for p in plays:
        t = p.get('typeDescKey')
        if t not in ATT or p.get('periodDescriptor', {}).get('periodType') == 'SO':
            continue
        det = p.get('details') or {}
        pid = det.get('scoringPlayerId') if t == 'goal' else det.get('shootingPlayerId')
        tm = ros[pid][0] if pid in ros else (det.get('eventOwnerTeamId') if t != 'blocked-shot' else None)
        if tm not in (H, A):
            continue
        tip = p.get('timeInPeriod')
        att.append((pid, tm, t, p['periodDescriptor']['number'], mmss(tip) if tip else None, p.get('situationCode'),
                    det.get('assist1PlayerId'), det.get('assist2PlayerId')))
    xg, ih, ty = G['shots'][gid]
    if len(att) != len(xg) or any(a[2] != ty[i] or (a[1] == H) != bool(ih[i]) for i, a in enumerate(att)):
        return gid, 'mismatch', None
    N = 4 * 1200
    pl, idx, segs = [], {}, []
    for r in sh:
        if r.get('typeCode') != 517 or not r.get('period') or r['period'] > 4 or not r.get('startTime') or not r.get('endTime'):
            continue
        if r['teamId'] not in (H, A):
            continue
        a, b = mmss(r['startTime']), mmss(r['endTime'])
        a, b = min(max(a, 0), 1200), min(max(b, 0), 1200)
        if b <= a:
            continue
        o = (r['period'] - 1) * 1200
        if r['playerId'] not in idx:
            idx[r['playerId']] = len(pl)
            pl.append(r['playerId'])
        segs.append((idx[r['playerId']], o + a, o + b))
    if not pl:
        return gid, 'no_shifts', None
    on = np.zeros((len(pl), N), bool)
    for i, a, b in segs:
        on[i, a:b] = True
    tm = np.array([ros.get(p, (-1, ''))[0] for p in pl])
    isg = np.array([ros.get(p, (-1, ''))[1] == 'G' for p in pl])
    ok = np.isin(tm, [H, A])

    def cnt(t, g):
        return on[(tm == t) & (isg == g) & ok].sum(0)
    fv = (cnt(H, False) == 5) & (cnt(A, False) == 5) & (cnt(H, True) == 1) & (cnt(A, True) == 1)
    fv[3600:] = False
    sk = np.where(ok & ~isg)[0]
    row = {pl[i]: j for j, i in enumerate(sk)}
    n = len(sk)
    S = {k: np.zeros(n) for k in ('g', 'a1', 'a2', 's', 'xf', 'xa')}
    for i, (pid, t, typ, per, sec, sc, a1, a2) in enumerate(att):
        if per > 3 or sec is None or sc != '1551':
            continue
        col = max((per - 1) * 1200 + sec - 1, (per - 1) * 1200)
        if not fv[col]:
            continue
        x = xg[i]
        o = on[sk, col]
        own = tm[sk] == t
        S['xf'][o & own] += x
        S['xa'][o & ~own] += x
        if typ in ('goal', 'shot-on-goal') and pid in row:
            S['s'][row[pid]] += 1
        if typ == 'goal':
            for k, q in (('g', pid), ('a1', a1), ('a2', a2)):
                if q in row:
                    S[k][row[q]] += 1
    df = pd.DataFrame({'gid': gid, 'pid': [pl[i] for i in sk], 'toi_all': on[sk].sum(1), 'toi5': (on[sk] & fv).sum(1), **S})
    return gid, 'ok', df[df.toi_all > 0]


def main():
    sh = pd.read_pickle(f'{MAIN}/data/nhl_shots_xg.pkl')
    sh['gid'] = sh.gid.astype(str)
    m = sh.type.isin({'goal', 'shot-on-goal', 'missed-shot'}) & (sh.en == 0)
    sc = sh[m].groupby('season_start').goal.sum() / sh[m].groupby('season_start').xg.sum()
    print('scale', sc.round(3).to_dict())
    sh['x'] = np.where(m, sh.xg.fillna(0) * sh.season_start.map(sc), 0.0)
    sh = sh[sh.season_start.between(2017, 2025)]
    G['shots'] = {g: (d.x.to_numpy(), d.is_home.to_numpy(), d.type.to_numpy()) for g, d in sh.groupby('gid', sort=False)}
    gids = sorted(G['shots'])
    with Pool(4) as p:
        res = p.map(one, gids, chunksize=25)
    print(pd.Series([r[1] for r in res]).value_counts().to_dict())
    pg = pd.concat([r[2] for r in res if r[1] == 'ok'])
    pg['season'] = pg.gid.str[:4].astype(int)
    ps = pg.groupby(['season', 'pid']).agg(toi_all=('toi_all', 'sum'), toi5=('toi5', 'sum'), g=('g', 'sum'), a1=('a1', 'sum'),
                                           a2=('a2', 'sum'), s=('s', 'sum'), xf=('xf', 'sum'), xa=('xa', 'sum'),
                                           gp=('gid', 'size')).reset_index()
    ps['toi_all'] /= 60
    ps['toi5'] /= 60
    ps.to_pickle(f'{SCR}/aud_tierA.pkl')
    print(len(ps), ps.toi5.sum(), ps.xf.sum(), ps.xa.sum())


if __name__ == '__main__':
    main()

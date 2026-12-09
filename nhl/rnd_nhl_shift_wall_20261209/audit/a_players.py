"""Blind audit: own recompute of 5v5 xG share by seconds into shift. Output: audit/agg.npz
dims: season(10) x grp(2: F,D) x start(2: fly,face) x long(2: shift>=90s total) x last5(2: age>=dur-5) x bin5(25) x [expo,xgf,xga,cf,ca]
"""
import gzip, json, os, sys, glob
import numpy as np, pandas as pd
from multiprocessing import Pool
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
SHIFT = MAIN + '/nhl/cache_shiftcharts'
PBP = [MAIN + '/nhl/rnd_season_improvements_20261205/cache_pbp', MAIN + '/nhl/rnd_shots_goalies_st_20261119/cache_pbp']
SEAS = [20172018, 20182019, 20192020, 20202021, 20212022, 20222023, 20232024, 20242025, 20252026, 20262027]
ATT = {'shot-on-goal', 'missed-shot', 'blocked-shot', 'goal'}
BW = int(os.environ.get('BW', 5)); NB = int(os.environ.get('NB', 25)); LAG = int(os.environ.get('LAG', 1)); OUTN = os.environ.get('OUTN', 'agg.npz')
shots = pd.read_pickle(MAIN + '/data/nhl_shots_xg.pkl')
# scale per season: goals = xG over unblocked non-EN attempts
sc = {}
for s, g in shots[(shots.type != 'blocked-shot') & (shots.en == 0) & shots.xg.notna()].groupby('season_start'):
    sc[s] = g.goal.sum() / g.xg.sum()
shots['xgs'] = shots.xg * shots.season_start.map(sc)
G = {g: d for g, d in shots.groupby('gid', sort=False)}
def secs(t):
    m, s = t.split(':'); return int(m) * 60 + int(s)
def pbp(gid, season):
    for d in PBP:
        p = f'{d}/{season}/{gid}.json.gz'
        if os.path.exists(p): return json.loads(gzip.open(p).read().decode())
def game(a):
    gid, season = a
    si = SEAS.index(season)
    out = {}; st = {}
    sp = f'{SHIFT}/{season}/{gid}.json.gz'
    if not os.path.exists(sp): return None, 'noshift'
    d = pbp(gid, season)
    if d is None or gid not in G: return None, 'nopbp'
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'): return None, 'notfinal'
    sh = json.loads(gzip.open(sp).read().decode())
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    pos = {r['playerId']: r['positionCode'] for r in d['rosterSpots']}
    rt = {r['playerId']: r['teamId'] for r in d['rosterSpots']}
    plays = sorted(d['plays'], key=lambda p: p.get('sortOrder', 0))
    # faceoff times
    fo = set()
    for p in range(1, 5): fo.add((p, 0))
    atts = []
    for p in plays:
        pd_ = p.get('periodDescriptor', {}); per = pd_.get('number')
        if pd_.get('periodType') == 'SO': continue
        t = p.get('timeInPeriod'); t = secs(t) if t else None
        if p.get('typeDescKey') == 'faceoff' and t is not None: fo.add((per, t))
        if p.get('typeDescKey') in ATT:
            det = p.get('details', {}) or {}
            typ = p['typeDescKey']
            pid = det.get('scoringPlayerId') if typ == 'goal' else det.get('shootingPlayerId')
            tm = rt.get(pid)
            if tm is None and typ != 'blocked-shot': tm = det.get('eventOwnerTeamId')
            if tm not in (home, away): continue
            atts.append((per, t, tm))
    g = G[gid]
    if len(g) != len(atts): return None, 'align_n'
    if not (g.period.values == np.array([a[0] for a in atts])).all() or not (g.is_home.values == np.array([int(a[2] == home) for a in atts])).all():
        return None, 'align_v'
    # shifts, merge
    byp = {}
    for r in sh:
        if r.get('typeCode') != 517 or r.get('period') is None or r['period'] > 4 or not r.get('startTime') or not r.get('endTime'): continue
        if r['teamId'] not in (home, away): continue
        per = r['period']; plen = 1200 if per <= 3 else 300
        a, b = secs(r['startTime']), secs(r['endTime']); a = max(0, min(a, plen)); b = max(0, min(b, plen))
        if b <= a: continue
        byp.setdefault((r['playerId'], per), []).append((a, b))
    pl = sorted({k[0] for k in byp}); idx = {p: i for i, p in enumerate(pl)}; n = len(pl)
    NS = 3 * 1200 + 300
    age = np.full((n, NS), -1, np.int32); dur = np.zeros((n, NS), np.int32); fly = np.zeros((n, NS), np.int8)
    for (p, per), L in byp.items():
        L.sort(); M = []
        for a, b in L:
            if M and a <= M[-1][1]: M[-1][1] = max(M[-1][1], b)
            else: M.append([a, b])
        off = (per - 1) * 1200
        for a, b in M:
            age[idx[p], off + a:off + b] = np.arange(b - a); dur[idx[p], off + a:off + b] = b - a
            fly[idx[p], off + a:off + b] = 0 if (per, a) in fo else 1
    isg = np.array([pos.get(p) == 'G' for p in pl]); team = np.array([rt.get(p, -1) for p in pl]); isd = np.array([pos.get(p) == 'D' for p in pl])
    on = age >= 0
    sk = {t: on[(team == t) & ~isg].sum(0) for t in (home, away)}; gl = {t: on[(team == t) & isg].sum(0) for t in (home, away)}
    fv = (sk[home] == 5) & (sk[away] == 5) & (gl[home] == 1) & (gl[away] == 1)
    def put(i, sec, k, v):
        ag = age[i, sec]
        if not fly[i, sec] or ag >= dur[i, sec] - 5: return
        r = out.setdefault((season, pl[i], int(isd[i])), np.zeros((NB, 5))); r[min(ag // BW, NB - 1), k] += v
    sel = np.where(~isg & (team >= 0))[0]
    for i in sel:
        secs_ = np.where(on[i] & fv)[0]
        if len(secs_) == 0: continue
        ag = age[i, secs_]; dr = dur[i, secs_]; b = np.minimum(ag // BW, NB - 1)
        m = (fly[i, secs_] == 1) & (ag < dr - 5)
        r = out.setdefault((season, pl[i], int(isd[i])), np.zeros((NB, 5))); np.add.at(r[:, 0], b[m], 1)
    gv = g.reset_index(drop=True)
    for j, (per, t, tm) in enumerate(atts):
        if gv.strength[j] != '5v5' or t is None: continue
        T = (per - 1) * 1200 + t; col = max(T - LAG, (per - 1) * 1200)
        if not fv[col]: continue
        unb = gv.type[j] != 'blocked-shot' and gv.en[j] == 0 and not np.isnan(gv.xgs[j])
        x = gv.xgs[j] if unb else 0.0
        for i in np.where(on[:, col] & ~isg)[0]:
            same = team[i] == tm
            if team[i] not in (home, away): continue
            put(i, col, 3 if same else 4, 1)
            if unb: put(i, col, 1 if same else 2, x)
    return out, 'ok'
if __name__ == '__main__':
    jobs = []
    for s in SEAS:
        for f in sorted(glob.glob(f'{SHIFT}/{s}/*.json.gz')):
            gid = os.path.basename(f).split('.')[0]
            if gid[4:6] == '02': jobs.append((gid, s))
    if len(sys.argv) > 1: jobs = jobs[:int(sys.argv[1])]
    tot = {}; cnt = {}
    with Pool(2) as P:
        for (a, b), r in zip(jobs, P.imap(game, jobs, chunksize=20)):
            o, st = r; cnt[(b, st)] = cnt.get((b, st), 0) + 1
            if o is not None:
                for k, v in o.items(): tot[k] = tot.get(k, 0) + v
    import pickle; pickle.dump(tot, open('players.pkl', 'wb'))
    for k in sorted(cnt): print(k, cnt[k])

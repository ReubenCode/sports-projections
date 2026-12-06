#!/usr/bin/env python3
"""Blind-audit independent on-ice rebuild (own parser; nothing imported from the study).
Outputs to $AUD_OUT (default scratchpad): mine_player_season.csv, mine_player_team.csv, mine_pairs.csv.gz"""
import glob, gzip, json, os
from collections import defaultdict
from multiprocessing import Pool
import numpy as np, pandas as pd

MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
WT = MAIN
SHIFT = MAIN + '/nhl/cache_shiftcharts'
HTML = WT + '/nhl/scouting_reports/cache/shifts_html'
PBPD = [MAIN + '/nhl/rnd_season_improvements_20261205/cache_pbp', MAIN + '/nhl/rnd_shots_goalies_st_20261119/cache_pbp']
SEAS = [20172018, 20182019, 20192020, 20202021, 20212022, 20222023, 20232024, 20242025, 20252026]
OUT = os.environ.get('AUD_OUT', '/tmp/audit_scratch')


def rd(p):
    return json.loads(gzip.open(p).read().decode())


def sec(t):
    a, b = t.split(':')
    return int(a) * 60 + int(b)


def one(args):
    gid, season, ppath = args
    d = rd(ppath)
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return None
    p = f'{SHIFT}/{season}/{gid}.json.gz'
    if os.path.exists(p):
        rows = rd(p)
        src = 'api'
    else:
        rows = rd(f'{HTML}/{gid}.json.gz')
        src = 'html'
    H, A = d['homeTeam']['id'], d['awayTeam']['id']
    ab = {H: d['homeTeam']['abbrev'], A: d['awayTeam']['abbrev']}
    pos = {r['playerId']: r['positionCode'] for r in d['rosterSpots']}
    sh = defaultdict(list)
    tm = {}
    for r in rows:
        if r.get('typeCode') != 517 or r['teamId'] not in (H, A):
            continue
        if not r.get('startTime') or not r.get('endTime') or r['period'] > 4:
            continue
        o = (r['period'] - 1) * 1200
        a, b = sec(r['startTime']), sec(r['endTime'])
        if b <= a:
            continue
        sh[r['playerId']].append((o + a, o + b))
        tm[r['playerId']] = r['teamId']
    pl = sorted(sh)
    N = 3 * 1200 + 300
    isg = {p_: pos.get(p_) == 'G' for p_ in pl}
    on = {}
    for p_ in pl:
        v = np.zeros(N, bool)
        for a, b in sh[p_]:
            v[a:b] = True
        on[p_] = v
    cnt = {(t, g): np.zeros(N, int) for t in (H, A) for g in (0, 1)}
    for p_ in pl:
        cnt[(tm[p_], int(isg[p_]))] += on[p_]
    fv = (cnt[(H, 0)] == 5) & (cnt[(A, 0)] == 5) & (cnt[(H, 1)] == 1) & (cnt[(A, 1)] == 1)
    res = defaultdict(lambda: defaultdict(float))
    for p_ in pl:
        if not isg[p_]:
            res[p_]['toi5'] = on[p_][fv].sum() / 60.0
            res[p_]['gp_sh'] = 1
    pairs = {}
    for t in (H, A):
        sk = [p_ for p_ in pl if tm[p_] == t and not isg[p_] and on[p_][fv].any()]
        for i in range(len(sk)):
            vi = on[sk[i]] & fv
            for j in range(i + 1, len(sk)):
                s = int((vi & on[sk[j]]).sum())
                if s:
                    a_, b_ = sorted((sk[i], sk[j]))
                    pairs[(ab[t], a_, b_)] = s
    c = defaultdict(int)
    for e in d['plays']:
        if e.get('typeDescKey') != 'goal':
            continue
        pdn = e['periodDescriptor']
        if pdn.get('periodType') == 'SO' or pdn['number'] > 4:
            continue
        det = e.get('details') or {}
        for k in ('scoringPlayerId', 'assist1PlayerId', 'assist2PlayerId'):
            if det.get(k) is not None:
                res[det[k]]['pts_all'] += 1
        if e.get('situationCode') != '1551':
            continue
        T = (pdn['number'] - 1) * 1200 + sec(e['timeInPeriod'])
        owner = det['eventOwnerTeamId']
        c['g5'] += 1
        onf = [p_ for p_ in pl if tm[p_] == owner and not isg[p_] and any(a < T <= b for a, b in sh[p_])]
        ona = [p_ for p_ in pl if tm[p_] != owner and not isg[p_] and any(a < T <= b for a, b in sh[p_])]
        c['f5'] += int(len(onf) == 5)
        c['a5'] += int(len(ona) == 5)
        for p_ in onf:
            res[p_]['gf5'] += 1
        for p_ in ona:
            res[p_]['ga5'] += 1
        res[det['scoringPlayerId']]['g5'] += 1
        for k, nm in (('assist1PlayerId', 'a1'), ('assist2PlayerId', 'a2')):
            if det.get(k) is not None:
                res[det[k]][nm] += 1
    rows_out = [(season // 10000, gid, p_, ab.get(tm.get(p_), '?'), *[res[p_].get(k, 0) for k in
                 ('toi5', 'gf5', 'ga5', 'g5', 'a1', 'a2', 'pts_all', 'gp_sh')]) for p_ in res]
    return rows_out, [(season // 10000,) + k + (v,) for k, v in pairs.items()], dict(c), src, int(fv.sum()), season // 10000


def main():
    jobs = []
    for s in SEAS:
        seen = set()
        for dd in PBPD:
            for f in sorted(glob.glob(f'{dd}/{s}/*.json.gz')):
                gid = os.path.basename(f).split('.')[0]
                if gid[4:6] == '02' and gid not in seen:
                    seen.add(gid)
                    jobs.append((gid, s, f))
    with Pool(4) as pool:
        out = pool.map(one, jobs, chunksize=20)
    out = [o for o in out if o]
    P = pd.DataFrame([r for o in out for r in o[0]], columns=['season_start', 'gid', 'player_id', 'team', 'toi5', 'gf5', 'ga5', 'g5', 'a1', 'a2', 'pts_all', 'gp_sh'])
    num = ['toi5', 'gf5', 'ga5', 'g5', 'a1', 'a2', 'pts_all', 'gp_sh']
    PS = P.groupby(['season_start', 'player_id'], as_index=False)[num].sum()
    PS['pts5'] = PS['g5'] + PS['a1'] + PS['a2']
    Q = P[P['gp_sh'] > 0].sort_values(['season_start', 'gid'])
    PS = PS.merge(Q.groupby(['season_start', 'player_id'], as_index=False)['team'].last().rename(columns={'team': 'last_team'}), on=['season_start', 'player_id'], how='left')
    PS.to_csv(f'{OUT}/mine_player_season.csv', index=False)
    P.groupby(['season_start', 'player_id', 'team'], as_index=False)['toi5'].sum().to_csv(f'{OUT}/mine_player_team.csv', index=False)
    PR = pd.DataFrame([r for o in out for r in o[1]], columns=['season_start', 'team', 'p1', 'p2', 'sec'])
    PR.groupby(['season_start', 'team', 'p1', 'p2'], as_index=False)['sec'].sum().to_csv(f'{OUT}/mine_pairs.csv.gz', index=False)
    C = defaultdict(lambda: defaultdict(float))
    for o in out:
        s = o[5]
        for k, v in o[2].items():
            C[s][k] += v
        C[s]['games'] += 1
        C[s]['fv_min'] += o[4] / 60
        C[s]['src_' + o[3]] += 1
    print(pd.DataFrame(C).T.to_string())


if __name__ == '__main__':
    main()

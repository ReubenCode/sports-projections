#!/usr/bin/env python3
"""build.py -- person-second cells for the NHL "shift wall" study (R&D 2026-12-09). Pre-registration: PREREG.md.

    python3 nhl/rnd_nhl_shift_wall_20261209/build.py [--limit N] > out/build.txt

Reads (read only): shift charts + pbp caches via nhl/rnd_linemates_points_20261205/build_onice.py (imported),
data/nhl_shots_xg.pkl (walk-forward xG; rows must line up 1:1 with build_onice.attempts()).
Writes cache/cellsA.npz (main table) and cache/cellsB.npz (fly-start table with cumulative-TOI).

Per 5v5 person-second (skater, both sides 5 skaters + goalie by shift chart): age since merged shift start, flags, and the
team's / opponent's attempts and xG at that second (event at game second T credited to second T-1, strength 1551 only).
Cell key (A): bin(7) start(2: fly/faceoff) zone(4: O N D U) score(5) oppage(3) period(3) long(2) tail(2).
Cell key (B, fly starts, tail dropped): bin zone score oppage cum(3).
"""
import glob
import gzip
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
sys.path.insert(0, os.path.join(REPO, 'nhl', 'rnd_linemates_points_20261205'))
import build_onice as BO  # noqa: E402

SHOTS = os.path.join(MAIN, 'data/nhl_shots_xg.pkl')
CACHE = os.path.join(HERE, 'cache')
UNBLOCKED = {'goal', 'shot-on-goal', 'missed-shot'}
NSEC = 3600
EDGES = np.array([15, 30, 45, 60, 75, 90])
ZMAP = {'O': 0, 'N': 1, 'D': 2}
FLIP = {0: 2, 1: 1, 2: 0}
G = {}


def load_shots():
    sh = pd.read_pickle(SHOTS)
    sh['gid'] = sh['gid'].astype(str)
    sh['unb'] = sh['type'].isin(UNBLOCKED)
    m = sh['unb'] & (sh['en'] == 0)
    scale = sh[m].groupby('season_start')['goal'].sum() / sh[m].groupby('season_start')['xg'].sum()
    print('xG scale per season:', {int(k): round(v, 3) for k, v in scale.items()}, flush=True)
    sh['xgs'] = np.where(m, sh['xg'].fillna(0.0) * sh['season_start'].map(scale), 0.0)
    out = {}
    for gid, g in sh.groupby('gid', sort=False):
        out[gid] = (g['xgs'].to_numpy(np.float32), g['is_home'].to_numpy(np.int8), g['type'].to_numpy())
    return out


def game(gid):
    cnt = {}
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
    att = BO.attempts(d, cnt)
    if len(att) != len(xg_arr):
        return gid, 'attempt_mismatch', None
    for i, a in enumerate(att):
        if a[2] != ty_arr[i] or (a[1] == home) != bool(ih_arr[i]):
            return gid, 'attempt_mismatch', None

    # ---- shifts -> merged intervals per skater
    raw = {}
    for r in sh:
        if r.get('typeCode') != 517 or r.get('period') is None or r['period'] > 3:
            continue
        if not r.get('startTime') or not r.get('endTime'):
            continue
        pid, tm = r['playerId'], r['teamId']
        if tm not in (home, away) or pos.get(pid, '?') == 'G':
            continue
        per = r['period']
        a, b = BO.secs(r['startTime']), BO.secs(r['endTime'])
        a, b = max(0, min(a, 1200)), max(0, min(b, 1200))
        if b <= a:
            continue
        raw.setdefault(pid, []).append((per, a, b))
    # all-period goalie/skater on-ice counts for the 5v5 mask need goalies too (as build_onice): rebuild from all rows
    players, idx, ivals = [], {}, []
    for pid, lst in raw.items():
        lst.sort()
        cur = None
        for per, a, b in lst:
            A, B = (per - 1) * 1200 + a, (per - 1) * 1200 + b
            if cur is not None and cur[0] == per and A <= cur[2]:
                cur[2] = max(cur[2], B)
            else:
                if cur is not None:
                    ivals.append((pid, cur[1], cur[2]))
                cur = [per, A, B]
        ivals.append((pid, cur[1], cur[2]))
    # 5v5 mask from the full chart incl. goalies (same rule as build_onice)
    allp, aidx, aiv = [], {}, []
    for r in sh:
        if r.get('typeCode') != 517 or r.get('period') is None or r['period'] > 3 or not r.get('startTime') or not r.get('endTime'):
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
    if not fv.any():
        return gid, 'no_5v5', None

    # ---- faceoffs, zone events, score
    fo = {}
    zev = []
    delta = np.zeros(NSEC + 1, dtype=np.int16)
    for p in d['plays']:
        pdsc = p.get('periodDescriptor', {})
        per = pdsc.get('number')
        tip = p.get('timeInPeriod')
        if per is None or per > 3 or not tip or pdsc.get('periodType') == 'SO':
            continue
        T = (per - 1) * 1200 + BO.secs(tip)
        det = p.get('details', {}) or {}
        typ = p.get('typeDescKey')
        z = ZMAP.get(det.get('zoneCode'))
        own = det.get('eventOwnerTeamId')
        if typ == 'faceoff':
            fo[T] = (z, own)
        if typ == 'goal' and T < NSEC:
            delta[T] += 1 if own == home else -1
        if z is not None and own in (home, away) and typ not in ('stoppage', 'period-start', 'period-end', 'game-end'):
            zev.append((T, z, own))
    zev.sort(key=lambda x: x[0])
    zT = np.array([e[0] for e in zev], dtype=np.int32) if zev else np.zeros(0, np.int32)
    diff_home = np.cumsum(delta)[:NSEC]

    # ---- per-second arrays
    cumon = np.cumsum(on, axis=1)
    n = len(ivals)
    iv_pid = np.array([v[0] for v in ivals])
    iv_s = np.array([v[1] for v in ivals], dtype=np.int32)
    iv_e = np.array([v[2] for v in ivals], dtype=np.int32)
    iv_team = np.array([rteam.get(v[0], -1) for v in ivals])
    iv_fo = np.zeros(n, np.int8)
    iv_zone = np.full(n, 3, np.int8)
    iv_cum = np.zeros(n, np.int16)
    for k in range(n):
        S = int(iv_s[k])
        tm = iv_team[k]
        pid = iv_pid[k]
        pi = aidx.get(pid)
        iv_cum[k] = cumon[pi, S - 1] if (S > 0 and pi is not None) else 0
        if S in fo or S % 1200 == 0:
            iv_fo[k] = 1
            z, own = fo.get(S, (1, tm))
            if z is None:
                iv_zone[k] = 3
            else:
                iv_zone[k] = z if own == tm else FLIP[z]
        else:
            j = np.searchsorted(zT, S, side='right') - 1
            if j >= 0 and S - zT[j] <= 10 and zT[j] // 1200 == S // 1200:
                _, z, own = zev[j]
                iv_zone[k] = z if own == tm else FLIP[z]
    # age matrix and interval id matrix for skaters
    sk_idx = {pid: i for i, pid in enumerate(raw)}
    # person-second table (only 5v5 seconds)
    fv_s = np.where(fv)[0]
    rows_pid, rows_s, rows_iv = [], [], []
    for k in range(n):
        s0, e0 = int(iv_s[k]), int(iv_e[k])
        ss = fv_s[(fv_s >= s0) & (fv_s < e0)]
        if ss.size:
            rows_s.append(ss)
            rows_iv.append(np.full(ss.size, k, np.int32))
    if not rows_s:
        return gid, 'no_5v5', None
    ps_s = np.concatenate(rows_s)
    ps_iv = np.concatenate(rows_iv)
    ps_age = ps_s - iv_s[ps_iv]
    ps_team = iv_team[ps_iv]
    ps_home = ps_team == home
    # opposing mean age at each second per team: sum of ages of that team's skaters on ice / count (5)
    agesum = {home: np.zeros(NSEC), away: np.zeros(NSEC)}
    agecnt = {home: np.zeros(NSEC), away: np.zeros(NSEC)}
    for k in range(n):
        t = iv_team[k]
        if t not in agesum:
            continue
        s0, e0 = int(iv_s[k]), int(iv_e[k])
        agesum[t][s0:e0] += np.arange(e0 - s0)
        agecnt[t][s0:e0] += 1
    oppmean = {home: agesum[away] / np.maximum(agecnt[away], 1), away: agesum[home] / np.maximum(agecnt[home], 1)}
    opp_age = np.where(ps_home, oppmean[home][ps_s], oppmean[away][ps_s])
    oppcat = np.digitize(opp_age, [20, 40]).astype(np.int8)
    sd = np.where(ps_home, diff_home[ps_s], -diff_home[ps_s])
    score = (np.clip(sd, -2, 2) + 2).astype(np.int8)
    # events
    cf = {home: np.zeros(NSEC, np.float32), away: np.zeros(NSEC, np.float32)}
    xg = {home: np.zeros(NSEC, np.float32), away: np.zeros(NSEC, np.float32)}
    for i, a in enumerate(att):
        tm, strength, per, t = a[1], a[8], a[12], a[13]
        if per is None or t is None or per > 3 or strength != '5v5' or tm not in cf:
            continue
        T = (per - 1) * 1200 + t
        col = max(T - 1, (per - 1) * 1200)
        if not fv[col]:
            continue
        cf[tm][col] += 1
        xg[tm][col] += xg_arr[i]
    opp_of = {home: away, away: home}
    own_t = np.where(ps_home, home, away)
    opp_t = np.where(ps_home, away, home)
    def pick(arr, t):
        return np.where(t == home, arr[home][ps_s], arr[away][ps_s])
    y_cf, y_ca = pick(cf, own_t), pick(cf, opp_t)
    y_xf, y_xa = pick(xg, own_t), pick(xg, opp_t)
    # flags
    dur = (iv_e - iv_s)[ps_iv]
    tail = (ps_age >= dur - 5).astype(np.int8)
    long_ = (dur >= 90).astype(np.int8)
    b = np.digitize(ps_age, EDGES).astype(np.int8)
    start = iv_fo[ps_iv]
    zone = iv_zone[ps_iv]
    per = (ps_s // 1200).astype(np.int8)
    keyA = ((((((b.astype(np.int64) * 2 + start) * 4 + zone) * 5 + score) * 3 + oppcat) * 3 + per) * 2 + long_) * 2 + tail
    cum = np.digitize(iv_cum[ps_iv] / 60.0, [15, 30]).astype(np.int8)
    keyB = (((b.astype(np.int64) * 4 + zone) * 5 + score) * 3 + oppcat) * 3 + cum
    pid = iv_pid[ps_iv]
    tmid = ps_team
    df = pd.DataFrame({'pid': pid, 'tm': tmid, 'kA': keyA, 'kB': keyB, 'fly': (start == 0), 'tail': tail,
                       'E': 1.0, 'cf': y_cf, 'ca': y_ca, 'xf': y_xf, 'xa': y_xa})
    A = df.groupby(['pid', 'tm', 'kA'], sort=False)[['E', 'cf', 'ca', 'xf', 'xa']].sum().reset_index()
    dB = df[df['fly'] & (df['tail'] == 0)]
    B = dB.groupby(['pid', 'tm', 'kB'], sort=False)[['E', 'cf', 'ca', 'xf', 'xa']].sum().reset_index()
    posg = {p: ('D' if pos.get(p) == 'D' else 'F') for p in raw}
    A['pos'] = A['pid'].map(posg)
    B['pos'] = B['pid'].map(posg)
    # shift-level facts for the descriptive table (all-strength shifts, merged): start type, duration
    sh_info = pd.DataFrame({'pos': [posg[p] for p in iv_pid], 'fo': iv_fo, 'dur': iv_e - iv_s})
    sh_sum = sh_info.groupby(['pos', 'fo'])['dur'].agg(['size', 'sum']).reset_index()
    return gid, 'ok', (A, B, sh_sum)


def main():
    lim = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    G['shots'] = load_shots()
    gids = sorted(G['shots'])
    if lim:
        gids = gids[:: max(1, len(gids) // lim)][:lim]
    print('games with shot rows:', len(gids), flush=True)
    with Pool(2) as pool:
        res = pool.map(game, gids, chunksize=25)
    status = pd.Series([r[1] for r in res]).value_counts()
    print('status:', status.to_dict())
    bad = [(r[0], r[1]) for r in res if r[1] != 'ok']
    print('dropped by season:', pd.Series([g[:4] for g, _ in bad]).value_counts().sort_index().to_dict())
    As, Bs, Ss = [], [], []
    for gid, st, out in res:
        if st != 'ok':
            continue
        A, B, S = out
        A['season'] = int(gid[:4])
        B['season'] = int(gid[:4])
        S['season'] = int(gid[:4])
        As.append(A)
        Bs.append(B)
        Ss.append(S)
    os.makedirs(CACHE, exist_ok=True)
    for name, parts, key in (('A', As, 'kA'), ('B', Bs, 'kB')):
        T = pd.concat(parts, ignore_index=True)
        T = T.groupby(['season', 'pid', 'tm', 'pos', key], sort=False)[['E', 'cf', 'ca', 'xf', 'xa']].sum().reset_index()
        T.to_pickle(os.path.join(CACHE, f'cells{name}.pkl'))
        print(f'cells{name}:', len(T), 'person-seconds', int(T['E'].sum()))
    S = pd.concat(Ss).groupby(['season', 'pos', 'fo'])[['size', 'sum']].sum().reset_index()
    S.to_pickle(os.path.join(CACHE, 'shiftsum.pkl'))
    print(S.groupby(['pos', 'fo'])[['size', 'sum']].sum().assign(mean_dur=lambda x: x['sum'] / x['size']))


if __name__ == '__main__':
    main()

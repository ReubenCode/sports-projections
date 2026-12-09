#!/usr/bin/env python3
"""Independent rebuild (audit). Per-game, per-skater-second reconstruction of 5v5 outcomes by cumulative game minutes.
Own shift merging / on-ice matrix / strength mask / event crediting / score / start-type code. Only shared pieces: file paths,
BO.attempts (pbp attempt parser, aligned 1:1 with shots.pkl rows; alignment is checked) and shots.pkl xG.
Extra vs the study: clock-in-period bin (clk) so the cum-minute effect can be separated from "late in the period".

    python3 nhl/rnd_nhl_game_minutes_20261209/audit/a_build.py [N_games_subsample]
"""
import gzip
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
sys.path.insert(0, os.path.join(REPO, 'nhl', 'rnd_linemates_points_20261205'))
import build_onice as BO  # noqa: E402

SH = {}


def mmss(t):
    m, s = t.split(':')
    return int(m) * 60 + int(s)


def load():
    sh = pd.read_pickle(os.path.join(MAIN, 'data/nhl_shots_xg.pkl'))
    sh['gid'] = sh['gid'].astype(str)
    m = sh['type'].isin(['goal', 'shot-on-goal', 'missed-shot']) & (sh['en'] == 0)
    sc = sh[m].groupby('season_start')['goal'].sum() / sh[m].groupby('season_start')['xg'].sum()
    sh['x'] = np.where(m, sh['xg'].fillna(0) * sh['season_start'].map(sc), 0.0)
    return {g: (d['x'].to_numpy(), d['is_home'].to_numpy(), d['type'].to_numpy()) for g, d in sh.groupby('gid', sort=False)}


def game(gid):
    season = int(gid[:4]) * 10000 + int(gid[:4]) + 1
    pp = BO.pbp_path(gid, season)
    if pp is None:
        return gid, 'no_pbp', None
    d = json.loads(gzip.open(pp).read().decode())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return gid, 'nf', None
    rows, _ = BO.shift_rows(gid, season)
    if rows is None:
        return gid, 'no_shifts', None
    H, A = d['homeTeam']['id'], d['awayTeam']['id']
    pos = {r['playerId']: r['positionCode'] for r in d['rosterSpots']}
    team = {r['playerId']: r['teamId'] for r in d['rosterSpots']}
    xg, ih, ty = SH[gid]
    att = BO.attempts(d, {})
    if len(att) != len(xg):
        return gid, 'mismatch', None
    for i, a in enumerate(att):
        if a[2] != ty[i] or (a[1] == H) != bool(ih[i]):
            return gid, 'mismatch', None
    # shifts -> per-player boolean second arrays: periods 1-3 (0..3599) and OT (3600..3899); union of shifts, so overlaps cannot double count
    secs = {}
    nshift = 0
    for r in rows:
        if r.get('typeCode') != 517 or not r.get('period') or r['period'] > 4:
            continue
        if not r.get('startTime') or not r.get('endTime'):
            continue
        p = r['playerId']
        if team.get(p) not in (H, A):
            continue
        lim = 1200 if r['period'] <= 3 else 300
        a = min(max(mmss(r['startTime']), 0), lim)
        b = min(max(mmss(r['endTime']), 0), lim)
        if b <= a:
            continue
        arr = secs.setdefault(p, np.zeros(3900, bool))
        o = (r['period'] - 1) * 1200
        arr[o + a:o + b] = True
        nshift += 1
    if not secs:
        return gid, 'no_shifts', None
    cnt = {(t, g): np.zeros(3600, int) for t in (H, A) for g in (0, 1)}
    for p, arr in secs.items():
        cnt[(team[p], int(pos.get(p) == 'G'))] += arr[:3600]
    fv = (cnt[(H, 0)] == 5) & (cnt[(A, 0)] == 5) & (cnt[(H, 1)] == 1) & (cnt[(A, 1)] == 1)
    if not fv.any():
        return gid, 'no5v5', None
    fo, zev = {}, []
    delta = np.zeros(3601, int)
    for p in d['plays']:
        pd_ = p.get('periodDescriptor', {})
        per = pd_.get('number')
        tip = p.get('timeInPeriod')
        if per is None or per > 3 or not tip or pd_.get('periodType') == 'SO':
            continue
        T = (per - 1) * 1200 + mmss(tip)
        det = p.get('details') or {}
        typ = p.get('typeDescKey')
        z = {'O': 0, 'N': 1, 'D': 2}.get(det.get('zoneCode'))
        own = det.get('eventOwnerTeamId')
        if typ == 'faceoff':
            fo[T] = (z, own)
        if typ == 'goal' and T < 3600:
            delta[T] += 1 if own == H else -1
        if z is not None and own in (H, A) and typ not in ('stoppage', 'period-start', 'period-end', 'game-end'):
            zev.append((T, z, own))
    zev.sort(key=lambda e: e[0])
    zT = np.array([e[0] for e in zev])
    dh = np.cumsum(delta)[:3600]
    xs = {H: np.zeros(3600), A: np.zeros(3600)}
    for i, a in enumerate(att):
        tm, st, per, t = a[1], a[8], a[12], a[13]
        if per is None or t is None or per > 3 or st != '5v5' or tm not in xs:
            continue
        T = (per - 1) * 1200 + t
        c = max(T - 1, (per - 1) * 1200)
        if fv[c]:
            xs[tm][c] += xg[i]
    out = []
    for p, arr in secs.items():
        if pos.get(p) == 'G':
            continue
        opp = A if team[p] == H else H
        isD = int(pos.get(p) == 'D')
        gtoi = int(arr.sum())                       # all-strength seconds incl OT
        heavy = int(gtoi >= (1500 if isD else 1200))
        on = arr[:3600]
        cum = np.cumsum(on)
        for per in range(3):
            seg = on[per * 1200:(per + 1) * 1200]
            if not seg.any():
                continue
            e = np.diff(np.concatenate([[0], seg.astype(np.int8), [0]]))
            for s0, e0 in zip(np.where(e == 1)[0], np.where(e == -1)[0]):
                S, E = per * 1200 + s0, per * 1200 + e0
                if E - S <= 5:
                    continue
                c0 = int(cum[S - 1]) if S > 0 else 0
                ss = np.arange(S, E - 5)
                ss = ss[fv[ss]]
                if ss.size == 0:
                    continue
                if S in fo or S % 1200 == 0:
                    z, own = fo.get(S, (1, team[p]))
                    zz = 3 if z is None else (z if own == team[p] else 2 - z)
                    sz = 4 + zz
                else:
                    zz = 3
                    j = np.searchsorted(zT, S, side='right') - 1
                    if j >= 0 and S - zT[j] <= 10 and zT[j] // 1200 == S // 1200:
                        _, z, own = zev[j]
                        zz = z if own == team[p] else 2 - z
                    sz = zz
                sd = dh[ss] if team[p] == H else -dh[ss]
                n = ss.size
                out.append((np.full(n, p), np.full(n, team[p]), np.full(n, isD), np.full(n, int(np.digitize(c0 / 60.0, [5, 10, 15, 20, 25]))),
                            np.digitize(ss - S, [15, 30, 45, 60, 75, 90]), np.full(n, sz), np.clip(sd, -2, 2) + 2, np.full(n, per),
                            (ss % 1200) // 300, np.full(n, heavy), xs[team[p]][ss], xs[opp][ss]))
    if not out:
        return gid, 'no5v5', None
    cols = ['pid', 'tm', 'isD', 'cum', 'age', 'sz', 'score', 'per', 'clk', 'heavy', 'xf', 'xa']
    df = pd.DataFrame({c: np.concatenate([o[i] for o in out]) for i, c in enumerate(cols)})
    ot = int(any(arr[3600:].any() for arr in secs.values()))
    df['ot'] = ot
    df['E'] = 1
    g = df.groupby(cols[:10] + ['ot'], sort=False)[['E', 'xf', 'xa']].sum().reset_index()
    g['season'] = int(gid[:4])
    diag = dict(gid=gid, fv=int(fv.sum()), maxsk=int(max(cnt[(H, 0)].max(), cnt[(A, 0)].max())), ot=ot, nshift=nshift)
    g = g.astype({'pid': 'int64', 'tm': 'int32', 'isD': 'int8', 'cum': 'int8', 'age': 'int8', 'sz': 'int8', 'score': 'int8',
                  'per': 'int8', 'clk': 'int8', 'heavy': 'int8', 'ot': 'int8', 'E': 'int32', 'xf': 'float32', 'xa': 'float32'})
    return gid, 'ok', (g, diag)


if __name__ == '__main__':
    SH.update(load())
    gids = sorted(SH)
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if lim:
        gids = gids[::max(1, len(gids) // lim)][:lim]
    parts, stat, diags, buf = [], {}, [], []

    def merge(frames):
        T = pd.concat(frames, ignore_index=True)
        return T.groupby([c for c in T.columns if c not in ('E', 'xf', 'xa')], sort=False)[['E', 'xf', 'xa']].sum().reset_index()
    with Pool(4) as pool:
        for i, (gid, st, o) in enumerate(pool.imap(game, gids, chunksize=20)):
            stat[st] = stat.get(st, 0) + 1
            if st != 'ok':
                continue
            buf.append(o[0])
            diags.append(o[1])
            if len(buf) >= 300:
                parts.append(merge(buf))
                buf = []
            if i % 2000 == 0:
                print(i, flush=True)
    if buf:
        parts.append(merge(buf))
    T = merge(parts)
    T.to_pickle(os.path.join(HERE, 'cells_audit.pkl'))
    pd.DataFrame(diags).to_pickle(os.path.join(HERE, 'diag_audit.pkl'))
    print('status', stat, 'cells', len(T), 'person-sec', int(T.E.sum()))

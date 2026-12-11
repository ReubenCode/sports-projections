"""Independent parser (audit). Own code; no imports from the study."""
import glob, gzip, json, math, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
M = os.path.expanduser('~/projects/MLB2026/nhl/')
SCR = os.path.join(SCRATCH, '')
DIRS = {y: M + f'rnd_season_improvements_20261205/cache_pbp/{y}{y+1}' for y in (2017, 2018, 2019)}
for y in range(2020, 2026):
    DIRS[y] = M + f'rnd_shots_goalies_st_20261119/cache_pbp/{y}{y+1}'
ATT = {'shot-on-goal', 'missed-shot', 'blocked-shot', 'goal'}


def mmss(s):
    a, b = s.split(':')
    return int(a) * 60 + int(b)


def parse(args):
    y, path = args
    d = json.loads(gzip.open(path).read())
    if d.get('gameType') != 2 or d.get('gameState') not in ('OFF', 'FINAL'):
        return []
    home, away = d['homeTeam']['id'], d['awayTeam']['id']
    ros = {r['playerId']: r['teamId'] for r in d.get('rosterSpots', [])}
    plays = sorted(d['plays'], key=lambda p: p.get('sortOrder', 0))
    xs = {}
    for p in plays:
        det = p.get('details') or {}
        if p['typeDescKey'] in ('shot-on-goal', 'missed-shot', 'goal') and det.get('xCoord') is not None:
            pid = det.get('scoringPlayerId') if p['typeDescKey'] == 'goal' else det.get('shootingPlayerId')
            tm = ros.get(pid, det.get('eventOwnerTeamId'))
            xs.setdefault((p['periodDescriptor']['number'], tm), []).append(det['xCoord'])
    maj = {k: (1 if np.median(v) >= 0 else -1) for k, v in xs.items()}
    rows = []
    nb = 0
    for p in plays:
        pd_ = p['periodDescriptor']
        per = pd_['number']
        ptype = pd_.get('periodType')
        typ = p['typeDescKey']
        det = p.get('details') or {}
        if ptype == 'SO':
            continue
        t = mmss(p['timeInPeriod']) if p.get('timeInPeriod') else None
        if typ in ATT:
            pid = det.get('scoringPlayerId') if typ == 'goal' else det.get('shootingPlayerId')
            team = ros.get(pid)
            if team is None and typ != 'blocked-shot':
                team = det.get('eventOwnerTeamId')
            if team in (home, away):
                ih = team == home
                sc = p.get('situationCode')
                own_sk = opp_sk = own_g = opp_g = None
                if sc and len(sc) == 4 and sc.isdigit():
                    ag, ask, hsk, hg = (int(c) for c in sc)
                    own_sk, opp_sk = (hsk, ask) if ih else (ask, hsk)
                    own_g, opp_g = (hg, ag) if ih else (ag, hg)
                side = p.get('homeTeamDefendingSide')
                if side in ('left', 'right'):
                    sign = 1 if (side == 'left') == ih else -1
                elif maj.get((per, team)) is not None:
                    sign = maj[(per, team)]
                else:
                    sign = 1
                x, y_ = det.get('xCoord'), det.get('yCoord')
                rows.append(dict(season=y, game=d['id'], date=d.get('gameDate'), per=per, t=t, nbreak=nb, team=team,
                                 home=home, away=away, typ=typ, shooter=pid, goalie=det.get('goalieInNetId'),
                                 x=None if x is None else x * sign, y=None if y_ is None else y_ * sign,
                                 stype=det.get('shotType'), sc=sc, own_sk=own_sk, opp_sk=opp_sk, own_g=own_g, opp_g=opp_g,
                                 hasside=side in ('left', 'right')))
        if typ in ('faceoff', 'stoppage', 'goal', 'period-start', 'period-end'):
            nb += 1
    return rows


if __name__ == '__main__':
    files = [(y, f) for y, dd in DIRS.items() for f in sorted(glob.glob(dd + '/*.json.gz'))]
    with Pool(3) as pl:
        res = pl.map(parse, files, chunksize=40)
    df = pd.DataFrame([r for rr in res for r in rr])
    df.to_pickle(SCR + 'att.pkl')
    print(len(df), df.groupby('season').size().to_dict())

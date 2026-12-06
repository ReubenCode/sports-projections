#!/usr/bin/env python3
"""Two play-by-play coordinate checks behind the print pre-scout (template P).

    python nhl/scouting_reports/coord_check.py drift 20232024 20242025 20252026 20262027
    python nhl/scouting_reports/coord_check.py hand 20262027

drift: has the NHL changed how it records shot location? For the first 400 finished regular-season games of each
       season: 5-on-5 unblocked attempts, mean distance to the attacked net, share within 20 ft, goal rate and share of
       attempts by 10-ft band, and x-coordinate parity (a switch to rounded/binned coordinates would show up there).
hand:  which side is y > 0? Point shots (25 < x < 60 in attacking coordinates) by left- and right-shot defencemen
       (shootsCatches from api-web roster/<team>/<season>, cached by nhl_data). Left-shot D play the left point, so if
       most of their point shots have y > 0, then y > 0 is the shooter's LEFT as he faces the net he attacks.
Results on 2026-12-05 are in reports/2026-12-07_TBL_CBJ/methods.md.
"""
import glob
import gzip
import json
import math
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nhl_data as nd  # noqa: E402

UNB = ('shot-on-goal', 'missed-shot', 'goal')


def games(season, limit=None):
    fs = sorted(glob.glob(os.path.join(nd.PBP_DIR, season, '*.json.gz')))
    n = 0
    for f in fs:
        with gzip.open(f) as fh:
            d = json.loads(fh.read().decode())
        if d.get('gameType') == 2 and d.get('gameState') in ('OFF', 'FINAL'):
            yield d
            n += 1
            if limit and n >= limit:
                return


def attacking(p, d, team_id):
    det = p['details']
    side = p.get('homeTeamDefendingSide')
    if det.get('xCoord') is None or side not in ('left', 'right'):
        return None
    sign = 1 if (side == 'left') == (team_id == d['homeTeam']['id']) else -1
    return det['xCoord'] * sign, det['yCoord'] * sign


def drift(seasons):
    for s in seasons:
        n = close = 0
        dsum = 0.0
        band = defaultdict(lambda: [0, 0])
        parity = Counter()
        ng = 0
        for d in games(s, 400):
            ng += 1
            for p in d['plays']:
                if p['typeDescKey'] not in UNB or p.get('situationCode') != '1551':
                    continue
                xy = attacking(p, d, p['details'].get('eventOwnerTeamId'))
                if xy is None:
                    continue
                xa, ya = xy
                dist = math.hypot(89 - xa, ya)
                n += 1
                dsum += dist
                close += dist <= 20
                b = min(int(dist // 10), 6)
                band[b][0] += 1
                band[b][1] += p['typeDescKey'] == 'goal'
                parity[int(xa) % 2] += 1
        print(s, f'games {ng}  n {n}  mean dist {dsum / n:.1f} ft  within 20 ft {100 * close / n:.1f}%')
        print('   goal % by 10-ft band', {k * 10: round(100 * v[1] / v[0], 1) for k, v in sorted(band.items())})
        print('   share by band       ', {k * 10: round(100 * v[0] / n, 1) for k, v in sorted(band.items())},
              ' x parity', dict(parity))


def hand(season):
    shoots = {}
    for t in nd.TEAMS:
        ro = nd.cached_json(f'roster_{t}_{season}', f'https://api-web.nhle.com/v1/roster/{t}/{season}')
        for p in ro['defensemen']:
            shoots[p['id']] = p['shootsCatches']
    agg = defaultdict(lambda: [0, 0])
    for d in games(season):
        team_of = {r['playerId']: r['teamId'] for r in d['rosterSpots']}
        for p in d['plays']:
            if p['typeDescKey'] not in UNB:
                continue
            pid = p['details'].get('scoringPlayerId') or p['details'].get('shootingPlayerId')
            if pid not in shoots:
                continue
            xy = attacking(p, d, team_of.get(pid))
            if xy is None or not 25 < xy[0] < 60:
                continue
            a = agg[shoots[pid]]
            a[0] += 1
            a[1] += xy[1] > 0
    for h, (n, pos) in sorted(agg.items()):
        print(f'{h}-shot D point shots: {n}, y > 0: {100 * pos / n:.1f}%')


if __name__ == '__main__':
    if sys.argv[1] == 'drift':
        drift(sys.argv[2:])
    else:
        hand(sys.argv[2])

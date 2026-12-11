#!/usr/bin/env python3
"""AUDIT: re-fetch NHL stats API skater summary + bios 2010-11..2025-26 (own code); writes scratch pickle + audit/out/a_fetch.txt stats."""
import os
import json, time, urllib.request
import pandas as pd
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
SCR = SCRATCH
U = ("https://api.nhle.com/stats/rest/en/skater/%s?isAggregate=false&isGame=false&start=%d&limit=100"
     "&sort=%%5B%%7B%%22property%%22:%%22playerId%%22,%%22direction%%22:%%22ASC%%22%%7D%%5D&cayenneExp=seasonId=%s%%20and%%20gameTypeId=2")


def get(rep, sid):
    rows, st = [], 0
    while True:
        for i in range(5):
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request(U % (rep, st, sid), headers={'User-Agent': 'Mozilla/5.0'}), timeout=40))
                break
            except Exception:
                time.sleep(3)
        else:
            raise RuntimeError
        rows += d['data']
        st += 100
        if st >= d['total']:
            assert len({r['playerId'] for r in rows}) == len(rows) == d['total']
            return rows
        time.sleep(0.2)


out = []
for y in range(2010, 2026):
    sid = f'{y}{y+1}'
    b = {r['playerId']: r.get('birthDate') for r in get('bios', sid)}
    for r in get('summary', sid):
        out.append(dict(season=y, pid=r['playerId'], pos=r['positionCode'], gp=r['gamesPlayed'], g=r['goals'], pts=r['points'],
                        sh=r['shots'], toipg=(r.get('timeOnIcePerGame') or 0) / 60.0, birth=b.get(r['playerId']), name=r['skaterFullName']))
    print(y, len(out), flush=True)
pd.DataFrame(out).to_pickle(f'{SCR}/aud_api.pkl')

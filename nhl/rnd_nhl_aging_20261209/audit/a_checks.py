"""AUDIT: age cross-check vs study csv, counts, random birthdate spot check vs NHL landing endpoint."""
import json, urllib.request, random, time, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0]]
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from a_analyze import api, tbl, pairs  # noqa
sf = pd.read_csv('~/sql_practice/nhl/nhl_skaters.csv')
m = sf.merge(api[['season', 'pid', 'age', 'gp', 'pts', 'toipg']].rename(columns={'season': 'season_start', 'pid': 'player_id', 'age': 'my_age', 'gp': 'my_gp', 'pts': 'my_pts', 'toipg': 'my_toi'}), on=['season_start', 'player_id'], how='outer', indicator=True)
print('merge', m._merge.value_counts().to_dict())
b = m[m._merge == 'both']
print('age mismatches', int((b.age != b.my_age).sum()), 'gp mism', int((b.gp != b.my_gp).sum()), 'pts mism', int((b.points != b.my_pts).sum()), 'toi max diff', float((b.toi_per_gp_min - b.my_toi).abs().max()))
print('age range', int(api.age.min()), int(api.age.max()), 'N age<=18', int((api.age <= 18).sum()), 'N age>=40', int((api.age >= 40).sum()))
for key in ('B_pts60', 'A_pts60'):
    t, qmin = tbl(key)
    q = t[t.q]
    print(key, 'qualified by grp', q.groupby('grp').size().to_dict())
    for g in ('F', 'D'):
        s, ph, R = pairs(t[t.grp == g], qmin, 2025)
        print('  ', g, 'players in pairs', s.pid.nunique(), 'pairs', len(s), 'players in pairs+phantoms', len(set(s.pid) | set(ph.pid)), 'R', round(R, 3))
random.seed(3)
ids = random.sample(sorted(api.pid.unique()), 25)
bad = 0
for p in ids:
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api-web.nhle.com/v1/player/{p}/landing', headers={'User-Agent': 'Mozilla/5.0'}), timeout=30))
    except Exception as e:
        print(p, 'ERR', e)
        continue
    mine = api[api.pid == p].birth.iloc[0]
    ok = d.get('birthDate') == mine
    bad += (not ok)
    print(p, mine, d.get('birthDate'), 'OK' if ok else 'DIFF')
    time.sleep(0.3)
print('birthdate diffs', bad)
for _, r in api.sample(6, random_state=1).iterrows():
    print(r.pid, r.season, r.birth, 'age on Feb 1', r.season + 1, '=', r.age)

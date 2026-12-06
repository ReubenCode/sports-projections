"""Own recompute of IPP / on-ice GF/60 / pts/60 year-to-year r (my on-ice tables), F and D, all / same team / changed team."""
import os
import numpy as np, pandas as pd
Z = '/tmp/audit_scratch/'
M = pd.read_csv(Z + 'mine_player_season.csv')
sk = pd.read_csv(os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'nhl', 'nhl_skaters.csv'))[['season_start', 'player_id', 'position', 'teams']]
sk['grp'] = np.where(sk.position == 'D', 'D', 'F')
sk['first_team'] = sk.teams.astype(str).str.split(',').str[0]
x = M.merge(sk, on=['season_start', 'player_id'])
x['ipp'] = x.pts5 / x.gf5.where(x.gf5 > 0)
x['gf60'] = 60 * x.gf5 / x.toi5.where(x.toi5 > 0)
x['p60'] = 60 * x.pts5 / x.toi5.where(x.toi5 > 0)
a = x[x.season_start <= 2024].copy()
b = x.copy()
b['season_start'] -= 1
j = a.merge(b, on=['season_start', 'player_id'], suffixes=('0', '1'))
j['same'] = j.last_team0 == j.first_team1     # last team in s vs opening team in s+1 (my own definition)
print('n pairs', len(j))
for nm, col, ok in (('IPP (>=20 on-ice GF both yrs)', 'ipp', lambda t: (t.gf50 >= 20) & (t.gf51 >= 20)),
                    ('on-ice GF/60 (>=300 min)', 'gf60', lambda t: (t.toi50 >= 300) & (t.toi51 >= 300)),
                    ('5v5 pts/60 (>=300 min)', 'p60', lambda t: (t.toi50 >= 300) & (t.toi51 >= 300))):
    for g in ('F', 'D'):
        t = j[(j.grp0 == g) & ok(j)]
        out = []
        for lab, s in (('all', t), ('same', t[t.same]), ('changed', t[~t.same])):
            out.append(f'{lab} r={np.corrcoef(s[col + "0"], s[col + "1"])[0, 1]:.3f} n={len(s)}')
        print(f'{nm:32s} {g}: ' + ' | '.join(out))

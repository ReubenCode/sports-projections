"""Rays 2026 luck table (hitters 150+ PA). Run from this folder after analysis.py."""
import os, numpy as np, pandas as pd
D = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'mlb')
h = pd.read_csv(D+'mlb_hitting.csv'); s = pd.read_csv(D+'savant_expected.csv')
d = h.merge(s[['season','player_id','woba','xwoba']], on=['season','player_id'], how='left')
d['babip_den'] = d.ab - d.so - d.hr + d.sf
d['bip_h'] = d.h - d.hr
ids = [802415, 650490, 691406, 666018, 676356, 683748, 663743, 668723, 810938, 680700, 670764, 656775, 676439, 689414]
r = d[(d.season == 2026) & d.player_id.isin(ids)].copy()
lg = d[(d.season == 2026) & (d.pa >= 300)].copy()
lg['gap'] = lg.woba - lg.xwoba
lg['babip'] = lg.bip_h / lg.babip_den
print('2026 league 300+PA: n', len(lg), 'gap sd', round(lg.gap.std(), 4), 'BABIP mean', round(lg.bip_h.sum()/lg.babip_den.sum(), 3), 'k%', round((d[d.season==2026].so.sum()/d[d.season==2026].pa.sum()), 3))
rows = []
for _, x in r.iterrows():
    pri = d[(d.player_id == x.player_id) & (d.season < 2026) & (d.season != 2020)]
    car_babip = pri.bip_h.sum()/pri.babip_den.sum() if pri.babip_den.sum() > 0 else np.nan
    p25 = d[(d.player_id == x.player_id) & (d.season == 2025)]
    gap = x.woba - x.xwoba
    rows.append(dict(name=x['name'], team26=x.team, pa=x.pa, woba=x.woba, xwoba=x.xwoba, gap=gap,
        gap_pctile=round((lg.gap < gap).mean()*100),
        babip=x.bip_h/x.babip_den, car_babip=car_babip, car_pa=pri.pa.sum(),
        k=x.so/x.pa, bb=x.bb/x.pa,
        k25=(p25.so/p25.pa).iloc[0] if len(p25) and p25.pa.iloc[0] >= 100 else np.nan,
        bb25=(p25.bb/p25.pa).iloc[0] if len(p25) and p25.pa.iloc[0] >= 100 else np.nan,
        pa25=p25.pa.iloc[0] if len(p25) else 0))
t = pd.DataFrame(rows).sort_values('gap', ascending=False)
t['babip_diff'] = t.babip - t.car_babip
t['dk'] = (t.k - t.k25)*100; t['dbb'] = (t.bb - t.bb25)*100
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
print(t.round(3).to_string(index=False))
t.round(4).to_csv('rays_luck_table.csv', index=False)

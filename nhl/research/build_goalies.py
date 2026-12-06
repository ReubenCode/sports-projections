#!/usr/bin/env python3
"""build_goalies.py -- "how much to trust a save %": current NHL goalies' regressed save % for
the research site (goalie save percentage page).

Refresh (same cut-off and cache as build_projections.py):
    python nhl/research/build_goalies.py --fetch
Writes mlb-app/src/data/research/nhl/goalies.json (committed) and prints its checks.

Method = the 12/5 goalie study (nhl/rnd_goalie_projection_20261205, blind-audited SOUND WITH FIXES), settings frozen
from its out/params.json:
 1. PRESEASON (goalie Marcel): each of 2023-24 / 2024-25 / 2025-26, his save % minus that season's league save %,
    weighted 5/4/3 x shots against, regressed toward zero with K0 = 22,400 weighted shots (= 4,480 last-season shots),
    added to the 2025-26 league save %. No history in those seasons = league average.
 2. IN SEASON: his 2026-27 save % minus the 2026-27 league save % so far, blended with the preseason edge:
    edge = (K_in x preseason edge + n x edge so far) / (K_in + n), K_in = 3,184 shots (the study's in-season K;
    its empirical check found anything from ~1,500 to 8,000 fits about as well). Estimate = league so far + edge.
    Share of the start believed = n / (K_in + n).
 3. 80% range for his save % over his next 1,000 shots = estimate +/- 1.2816 x sqrt(luck^2 + talent^2), as the study:
    luck = sqrt(p(1-p)/1000), talent = sqrt(p_lg(1-p_lg)/(K_in + n)).
2026-27 shots faced / goals against come from cached play-by-play (inseason.py: shots on goal and goals with him in net;
empty-net goals count for nobody; shootouts ignored). Season history: ~/sql_practice/nhl/nhl_goalies.csv (CSV only).
SELF-CHECK: the study's published Lightning numbers (Vasilevskiy .9020, Hildeby .8973 preseason) are reproduced.
"""
import argparse
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import inseason as I  # noqa: E402

CSV = os.path.join(os.path.expanduser(os.environ.get('DATA_DIR', '~/sql_practice')), 'nhl', 'nhl_goalies.csv')
GP = json.load(open(os.path.join(REPO, 'nhl', 'rnd_goalie_projection_20261205', 'out', 'params.json')))
K0, K_IN = float(GP['K0']), float(GP['K_in'])
W = (5, 4, 3)
T = 2026
JSON_OUT = os.path.join(REPO, 'mlb-app', 'src', 'data', 'research', 'nhl', 'goalies.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--through', default=I.yesterday_et())
    ap.add_argument('--fetch', action='store_true')
    a = ap.parse_args()
    full = pd.read_csv(CSV)
    d = full[full['season_start'] <= T - 1].copy()
    lg = d.groupby('season_start')[['saves', 'shots_against']].sum()
    lgsv = (lg['saves'] / lg['shots_against']).to_dict()
    d = d[d['shots_against'] > 0].copy()
    d['dev'] = d['saves'] / d['shots_against'] - d['season_start'].map(lgsv)
    pr = d[d['season_start'] >= T - 3].copy()
    pr['wn'] = [W[T - 1 - s] * n for s, n in zip(pr['season_start'], pr['shots_against'])]
    pr['wnd'] = pr['wn'] * pr['dev']
    agg = pr.groupby('player_id')[['wn', 'wnd']].sum()
    pre_dev = agg['wnd'] / (agg['wn'] + K0)
    print(f'K0 {K0:.0f} weighted shots, K_in {K_IN:.1f} shots; 2025-26 league save % {lgsv[T - 1]:.4f}')
    names = full.drop_duplicates('player_id', keep='last').set_index('player_id')['name']
    vid = names[names == 'Andrei Vasilevskiy'].index
    got = lgsv[T - 1] + pre_dev[vid[0]]
    print(f'  self-check Vasilevskiy: preseason {got:.4f} (study .9020)')
    assert round(got, 4) == 0.9020
    hid = names[names.str.contains('Hildeby')].index
    got = lgsv[T - 1] + pre_dev.get(hid[0], 0.0)
    print(f'  self-check Hildeby: preseason {got:.4f} (study .8973)')
    assert round(got, 4) == 0.8973

    _sk, gk, gm = I.game_logs(a.through, fetch=a.fetch)
    through = gm['date'].max()
    gk = gk.sort_values(['date', 'game_id'])
    g = gk.groupby('player_id').agg(name=('name', 'last'), team=('team', 'last'), gp=('game_id', 'nunique'),
                                    sa=('sa', 'sum'), ga=('ga', 'sum')).reset_index()
    lg26 = 1 - g['ga'].sum() / g['sa'].sum()
    c26 = full[full['season_start'] == T].groupby('player_id')[['shots_against', 'goals_against']].sum()
    j = g.set_index('player_id').join(c26, how='inner')
    print(f"2026-27 through {through}: {len(gm)} games, {len(g)} goalies, {int(g['sa'].sum())} shots faced, "
          f"league save % {lg26:.4f}; vs practice CSV snapshot: shots within 3% for "
          f"{((j['sa'] - j['shots_against']).abs() <= 0.03 * j['shots_against']).mean():.3f} of {len(j)} goalies")
    g['sv'] = 1 - g['ga'] / g['sa']
    g['pre_dev'] = g['player_id'].map(pre_dev).fillna(0.0)
    g['hist'] = g['player_id'].isin(pre_dev.index)
    g['pre'] = lgsv[T - 1] + g['pre_dev']
    n = g['sa']
    g['trust'] = n / (K_IN + n)
    g['post_dev'] = (K_IN * g['pre_dev'] + n * (g['sv'] - lg26)) / (K_IN + n)
    g['est'] = lg26 + g['post_dev']
    sd_t = np.sqrt(lg26 * (1 - lg26) / (K_IN + n))
    sd_1k = np.sqrt(g['est'] * (1 - g['est']) / 1000)
    half = 1.2816 * np.hypot(sd_1k, sd_t)
    g['lo'], g['hi'] = g['est'] - half, g['est'] + half
    g['luck_sd'] = np.sqrt(lg26 * (1 - lg26) / n)
    g = g.sort_values('sa', ascending=False)
    print(g[['name', 'team', 'gp', 'sa', 'sv', 'pre', 'trust', 'est', 'lo', 'hi']].head(15).round(4).to_string(index=False))

    hist = [{'s': f"{s}-{str(s + 1)[2:]}", 'sv': round(float(v), 4), 'sh': int(lg.loc[s, 'shots_against'])}
            for s, v in sorted(lgsv.items())]
    hist.append({'s': '2026-27', 'sv': round(float(lg26), 4), 'sh': int(g['sa'].sum()), 'partial': True})
    rows = [{'id': int(r.player_id), 'n': r.name, 't': r.team, 'gp': int(r.gp), 'sa': int(r.sa), 'ga': int(r.ga),
             'sv': round(float(r.sv), 4), 'pre': round(float(r.pre), 4), 'h': 1 if r.hist else 0,
             'trust': round(float(r.trust), 3), 'est': round(float(r.est), 4), 'lo': round(float(r.lo), 4),
             'hi': round(float(r.hi), 4)} for r in g.itertuples()]
    meta = {'season': '2026-27', 'data_through': through, 'games': int(len(gm)),
            'built': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),
            'league_sv_now': round(float(lg26), 4), 'league_sv_last': round(float(lgsv[T - 1]), 4),
            'K0': K0, 'K0_last_season_shots': round(K0 / 5), 'K_in': round(K_IN),
            'refresh': 'python nhl/research/build_goalies.py --fetch'}
    os.makedirs(os.path.dirname(JSON_OUT), exist_ok=True)
    with open(JSON_OUT, 'w') as f:
        json.dump({'meta': meta, 'league': hist, 'goalies': rows}, f, separators=(',', ':'))
    print(f'wrote {os.path.relpath(JSON_OUT, REPO)}: {len(rows)} goalies')


if __name__ == '__main__':
    main()

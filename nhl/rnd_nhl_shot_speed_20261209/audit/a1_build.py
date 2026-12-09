"""Audit step 1: independent rebuild of per player-season finishing, shot mix, and EDGE speed from primary data.
Own code (not the study's build.py). Output: out/ps_audit.csv, out/shotlevel_calib.txt"""
import glob, json, os
import numpy as np, pandas as pd
MAIN = os.path.expanduser(os.environ.get('REPO_DATA_ROOT', '~/sports-projections'))
CACHE = 'nhl/rnd_nhl_shot_speed_20261209/cache/edge'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
S = [2021, 2022, 2023, 2024, 2025]
wf = pd.read_pickle(f'{MAIN}/data/nhl_shots_xg.pkl')
wf = wf[wf.season_start.isin(S)].reset_index(drop=True)
gh = pd.read_pickle(f'{MAIN}/nhl/rnd_goalie_handedness_20261205/out/shots.pkl')
gh = gh[gh.season_start.isin(S)].reset_index(drop=True)
hd = pd.read_csv(f'{MAIN}/nhl/rnd_goalie_handedness_20261205/cache/handedness.csv').set_index('player_id')
wf['gid'] = wf.gid.astype('int64'); gh['gid'] = gh.game_id.astype('int64')
assert (wf.groupby('gid').size() == gh.groupby('gid').size()).all()
wf = wf.sort_values('gid', kind='stable').reset_index(drop=True); gh = gh.sort_values('gid', kind='stable').reset_index(drop=True)
assert (wf.gid.values == gh.gid.values).all()
for c in ['type', 'period', 'shot_type', 'goal', 'strength', 'en', 'pen_shot']:
    assert (wf[c].values == gh[c].values).all(), c
print('alignment verified on 7 fields for', len(wf), 'rows')
m = wf.copy()
for c in ['shooter', 'team', 'xn', 'yn']:
    m[c] = gh[c].values
m['hand'] = m.shooter.map(hd.shoots_catches); m['pos'] = m.shooter.map(hd.position)
m = m[m.pos.isin(list('CLRD'))].copy(); m['grp'] = np.where(m.pos == 'D', 'D', 'F')
m['shooter'] = m.shooter.astype('int64')
UNB = m.type.isin(['shot-on-goal', 'missed-shot', 'goal']) & (m.en == 0) & (m.pen_shot == 0) & m.dist.notna() & m.xg.notna() & m.xn.notna()
u = m[UNB].copy()
sc = u.groupby('season_start').apply(lambda x: x.goal.sum() / x.xg.sum(), include_groups=False)
u['xs'] = u.xg * u.season_start.map(sc)
print('scale', sc.round(4).to_dict(), 'attempts', len(u), 'goals', u.goal.sum())
u['yc'] = np.where(u.yn > 3, 'AL', np.where(u.yn < -3, 'AR', 'C'))
u['ow'] = (((u.hand == 'L') & (u.yc == 'AR')) | ((u.hand == 'R') & (u.yc == 'AL'))).astype(int)
with open(f'{OUT}/shotlevel_calib.txt', 'w') as f:
    f.write('SHOT-LEVEL calibration of the (scaled) xG, all skater unblocked attempts 2021-25: goals / xG by category\n')
    for k in ['shot_type', 'rebound', 'rush', 'strength']:
        g = u.groupby(k).agg(n=('goal', 'size'), goals=('goal', 'sum'), xgs=('xs', 'sum')); g['goals/xG'] = g.goals / g.xgs
        f.write(g.round(3).to_string() + '\n\n')
    g = u.groupby(['grp', 'ow']).agg(n=('goal', 'size'), goals=('goal', 'sum'), xgs=('xs', 'sum')); g['goals/xG'] = g.goals / g.xgs
    f.write('off-wing flag (1 = off-wing)\n' + g.round(3).to_string() + '\n')
print(open(f'{OUT}/shotlevel_calib.txt').read())
u['ce'] = (u.yn.abs() <= 3).astype(int); u['sk'] = u.hand.isin(['L', 'R']).astype(int)
u['ow'] = u.ow * u.sk; u['ce'] = u.ce * u.sk
u['sog'] = u.type.isin(['shot-on-goal', 'goal']).astype(int)
u['slap'] = (u.shot_type == 'slap').astype(int); u['back'] = (u.shot_type == 'backhand').astype(int)
u['tip'] = u.shot_type.isin(['tip-in', 'deflected']).astype(int); u['pp'] = (u.strength == 'PP').astype(int)
u['xs_sog'] = u['xs'] * u.sog
u['n5'] = (u.strength == '5v5').astype(int); u['g5'] = u.goal * u.n5; u['x5'] = u['xs'] * u.n5
gl = u[['season_start', 'shooter', 'gid']].drop_duplicates().sort_values('gid')
gl['gn'] = gl.groupby(['season_start', 'shooter']).cumcount() % 2
u = u.merge(gl, on=['season_start', 'shooter', 'gid'])
for p in (0, 1):
    u[f'n{p}'] = (u.gn == p).astype(int); u[f'g{p}'] = u.goal * u[f'n{p}']; u[f'x{p}'] = u['xs'] * u[f'n{p}']
k = ['season_start', 'shooter']
ps = u.groupby(k).agg(n=('goal', 'size'), goals=('goal', 'sum'), xg=('xs', 'sum'), sog=('sog', 'sum'), xs_sog=('xs_sog', 'sum'),
    slap=('slap', 'sum'), back=('back', 'sum'), tip=('tip', 'sum'), dist=('dist', 'sum'), pp=('pp', 'sum'), reb=('rebound', 'sum'),
    rush=('rush', 'sum'), sk=('sk', 'sum'), ow=('ow', 'sum'), ce=('ce', 'sum'), n0=('n0', 'sum'), g0=('g0', 'sum'), x0=('x0', 'sum'),
    n1=('n1', 'sum'), g1=('g1', 'sum'), x1=('x1', 'sum'), n5=('n5', 'sum'), g5=('g5', 'sum'), x5=('x5', 'sum')).reset_index()
nall = m.groupby(k).size().rename('n_all').reset_index()
ps = ps.merge(nall, on=k).rename(columns={'season_start': 'season'})
ps['grp'] = ps.shooter.map(lambda p: 'D' if hd.position.get(p) == 'D' else 'F')
ps = ps[ps.n >= 50].copy()
rows = []
for fn in glob.glob(f'{CACHE}/*/*.json'):
    s = int(os.path.basename(os.path.dirname(fn))[:4]); p = int(os.path.basename(fn)[:-5])
    d = json.load(open(fn)); sd = d.get('shotSpeedDetails') or {}
    if not sd.get('topShotSpeed') or not sd.get('avgShotSpeed'):
        rows.append(dict(season=s, shooter=p)); continue
    rows.append(dict(season=s, shooter=p, top=sd['topShotSpeed']['imperial'], avg=sd['avgShotSpeed']['imperial'],
                     b70=sd['shotAttempts70To80']['value'], b80=sd['shotAttempts80To90']['value'],
                     b90=sd['shotAttempts90To100']['value'], b100=sd['shotAttemptsOver100']['value']))
ed = pd.DataFrame(rows)
ps = ps.merge(ed, on=['season', 'shooter'], how='left')
print('player-seasons', len(ps), 'with speed', ps.top.notna().sum(), 'edge files', len(ed))
ps.to_csv(f'{OUT}/ps_audit.csv', index=False)

#!/usr/bin/env python3
"""Synthetic check of analyze.py (run before the real run; no real data read).

    python nhl/rnd_nhl_coach_change_20261210/synth.py

Simulates 20 seasons x 30 teams x 82 games. Team strength = season level + a slow random walk (real form swings, which is what
makes slumps partly persistent and partly noise). A team whose last-20 points % is below .420 between games 20 and 62 fires its
coach with probability 6% per game (at most once a season). After a firing the new coach adds `bounce` to the team's
strength for the rest of the season. Two worlds:
  null   bounce = 0 (seeds 7, 8, 9) -> the primary's 95% CI must contain 0 in each, and the placebo must centre near 0;
  real   bounce = +0.35 log-odds of winning (seed 7) -> the primary must PASS. The true points-% gain is printed by the
         simulation for comparison (the primary is expected to understate it: some matched controls fire their coach inside
         the after window and get the same bounce).
Prints both primaries. Writes only to cache/synth_* (git-ignored).
"""
import csv
import gzip
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import find_changes  # noqa: E402


def simulate(bounce, seed, d):
    rng = np.random.default_rng(seed)
    rows, true_gain = [], []

    def exp_pts(x):
        pw = 1 / (1 + np.exp(-x))
        return pw + (1 - pw) * 0.23 / 2
    for s in range(2005, 2025):
        season = f'{s}{s + 1}'
        for t in range(30):
            lvl = rng.normal(0, 0.35)
            walk = 0.0
            fired = False
            coach = f'c{s}_{t}_a'
            pts_hist = []
            gains = []
            b = 0.0
            seq = []
            fired_at = None
            for g in range(1, 83):
                walk = 0.95 * walk + rng.normal(0, 0.06)
                if not fired and 20 <= g - 1 <= 62 and np.mean(pts_hist[-20:]) / 2 < 0.42 and rng.random() < 0.06:
                    fired = True
                    coach = f'c{s}_{t}_b'
                    b = bounce
                    fired_at = g - 1
                st = lvl + walk + b
                if fired_at is not None and g <= fired_at + 20:
                    gains.append(exp_pts(st) - exp_pts(st - b))
                pw = 1 / (1 + np.exp(-st))
                win = rng.random() < pw
                ot = (not win) and rng.random() < 0.23
                pts = 2 if win else (1 if ot else 0)
                gf = rng.poisson(2.9 + 0.8 * st)
                ga = rng.poisson(2.9 - 0.8 * st)
                if win and gf <= ga:
                    gf = ga + 1
                if not win and gf >= ga:
                    ga = gf + (0 if ot else 1)
                    if ot:
                        gf, ga = gf, gf  # OT/SO loss counted as a regulation tie (shootout goals excluded)
                share = 0.5 + 0.06 * (lvl + walk + b)
                n = rng.poisson(100)
                sf = rng.binomial(n, min(max(share, 0.05), 0.95))
                pts_hist.append(pts)
                seq.append({'season': season, 'teamId': str(t), 'team': f'T{t:02d}', 'opp': 'X',
                            'date': f'{s}-10-01+{g:02d}', 'gameId': f'{s}{t:02d}{g:02d}', 'ha': 'H', 'pts': pts,
                            'gf': gf, 'ga': ga, 'satF': sf if s >= 2010 else '', 'satA': n - sf if s >= 2010 else '',
                            'coach': coach, 'gn': g, 'cn': coach})
            rows.extend(seq)
            if gains:
                true_gain.append(np.mean(gains))
    os.makedirs(d, exist_ok=True)
    with gzip.open(os.path.join(d, 'team_games.csv.gz'), 'wt', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    by = {}
    for r in rows:
        by.setdefault((r['season'], r['teamId']), []).append(r)
    cols = ['season', 'team', 'teamId', 'out_raw', 'in_raw', 'out_coach', 'in_coach', 'last_gn', 'last_date',
            'first_new_date', 'out_first_gn', 'out_games', 'team_games', 'fill_in', 'fill_in_for']
    with open(os.path.join(d, 'changes.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for (season, tid), seq in sorted(by.items()):
            for e in find_changes(seq):
                w.writerow({**{k: e.get(k, '') for k in cols}, 'season': season, 'teamId': tid, 'team': seq[0]['team'],
                            'out_raw': e['out_coach'], 'in_raw': e['in_coach'],
                            'last_date': seq[e['last_gn'] - 1]['date'], 'first_new_date': seq[e['last_gn']]['date'],
                            'team_games': len(seq)})
    with open(os.path.join(d, 'coach_history.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['season', 'team', 'coach', 'games'])
        for (season, tid), seq in by.items():
            for c in {r['cn'] for r in seq}:
                w.writerow([season, seq[0]['team'], c, sum(r['cn'] == c for r in seq)])
    return float(np.mean(true_gain)) if true_gain else 0.0


def main():
    for name, bounce, seed in (('null', 0.0, 7), ('null', 0.0, 8), ('null', 0.0, 9), ('real', 0.35, 7)):
        d = os.path.join(HERE, 'cache', f'synth_{name}_{seed}')
        gain = simulate(bounce, seed, d)
        env = dict(os.environ, COACH_CACHE=d, COACH_OUT=d)
        out = subprocess.run([sys.executable, os.path.join(HERE, 'analyze.py')], env=env, capture_output=True, text=True)
        if out.returncode:
            print(out.stdout[-3000:], out.stderr[-3000:])
            raise SystemExit(1)
        print(f'===== synthetic world "{name}" seed {seed} (bounce {bounce:+.2f} log-odds) =====')
        print(f'true points-% gain of the changing teams over their next 20 games: {100 * gain:+.2f}')
        print(out.stdout)


if __name__ == '__main__':
    main()

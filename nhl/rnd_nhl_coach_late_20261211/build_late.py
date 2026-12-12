#!/usr/bin/env python3
"""Step 0 of the out-of-sample "late coaching change" test (R&D 2026-12-11): per team-game table + every mid-season
head-coach change, 1985-86 .. 2003-04, built with the 12/10 study's own code.

    nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_coach_late_20261211/build_late.py

Reuses `nhl/rnd_nhl_coach_change_20261210/build.py` unchanged (`team_games`, `norm`, `find_changes`: the same change
and fill-in rules), pointed at this folder's cache (no network). Writes
- cache/team_games.csv.gz  one row per team-game 1985-86 .. 2003-04 (git-ignored; same columns as the 12/10 table)
- out/changes.csv          every candidate change (same columns and flags as 12/10)
- out/coach_history.csv    games per (season, team, coach) (same format as 12/10; analyze.load() expects it)
- out/build.txt            coverage, name list, change list, eligibility counts by timing

Step-0 discipline: this step reads coach names, game numbers and dates only. The team-game table it writes carries the
results columns (the 12/10 `team_games` writes them), but nothing here reads, prints or summarizes them; they are read once
by analyze_late.py after PREREG.md is committed.
"""
import csv
import gzip
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'rnd_nhl_coach_change_20261210'))
import fetch  # noqa: E402
import build  # noqa: E402  the 12/10 Step-0 code, reused unchanged

fetch.CACHE = os.path.join(HERE, 'cache')
OUT = os.path.join(HERE, 'out')
SEASONS = fetch.HISTORY_SEASONS
N = 20          # the 12/10 primary window

# Spellings of the SAME person found in the Step-0 name inspection (none needed unless filled in below; see build.txt).
ALIASES = {
}
build.ALIASES.update(ALIASES)


def eligible(e, n_games):
    """The 12/10 analyze.make_events window rules, from game numbers only (no results):
    k >= N, outgoing coach listed for the whole before window, >= N games after, new coach not missing."""
    k = e['last_gn']
    if not e['in_coach']:
        return 'new coach missing'
    if k < N:
        return f'fewer than {N} games before'
    if e['out_first_gn'] > k - N + 1:
        return f'outgoing coach coached fewer than {N} games before the change'
    if n_games < k + N:
        return f'fewer than {N} games after'
    return 'in test'


def main():
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, 'build.txt'), 'w')

    def p(*a):
        s = ' '.join(str(x) for x in a)
        print(s, flush=True)
        log.write(s + '\n')

    all_rows, hist, raw_names = [], defaultdict(int), defaultdict(set)
    for y in SEASONS:
        rows = build.team_games(y)
        miss = sum(1 for x in rows if not x['coach'])
        for x in rows:
            x['cn'] = build.norm(x['coach'])
            if x['coach']:
                raw_names[x['cn']].add(x['coach'])
                hist[(x['season'], x['team'], x['cn'])] += 1
        per_team = Counter(x['teamId'] for x in rows)
        p(f'{fetch.season_id(y)}: {len(rows) // 2} games, {len(rows)} team-games, {len(per_team)} teams, games per team '
          f'{sorted(set(per_team.values()))}, coach missing on {miss}, dates {min(x["date"] for x in rows)} .. '
          f'{max(x["date"] for x in rows)}')
        all_rows.extend(rows)

    multi = {k: sorted(v) for k, v in raw_names.items() if len(v) > 1}
    p('\nraw spellings that normalize to one name:', json.dumps(multi))
    names = sorted(raw_names)
    p(f'all normalized coach names 1985-86 .. 2003-04 ({len(names)}):', ', '.join(names))
    # near-matches to inspect by hand (same surname)
    by_last = defaultdict(list)
    for nme in names:
        by_last[nme.split()[-1]].append(nme)
    p('same surname, different normalized name (checked by hand):',
      json.dumps({k: v for k, v in by_last.items() if len(v) > 1}))

    with gzip.open(os.path.join(fetch.CACHE, 'team_games.csv.gz'), 'wt', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
    with open(os.path.join(OUT, 'coach_history.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['season', 'team', 'coach', 'games'])
        for (s, t, c), g in sorted(hist.items()):
            w.writerow([s, t, c, g])

    by_ts = defaultdict(list)
    for x in all_rows:
        by_ts[(x['season'], x['teamId'])].append(x)
    changes = []
    for (s, tid), seq in sorted(by_ts.items()):
        for e in build.find_changes(seq):
            last, nxt = seq[e['last_gn'] - 1], seq[e['last_gn']]
            e.update({'season': s, 'teamId': tid, 'team': last['team'], 'last_date': last['date'],
                      'first_new_date': nxt['date'], 'team_games': len(seq),
                      'out_raw': next(x['coach'] for x in seq if x['cn'] == e['out_coach']),
                      'in_raw': next((x['coach'] for x in seq if x['cn'] == e['in_coach']), '')})
            e['status'] = 'fill-in' if e['fill_in'] else eligible(e, len(seq))
            changes.append(e)
    cols = ['season', 'team', 'teamId', 'out_raw', 'in_raw', 'out_coach', 'in_coach', 'last_gn', 'last_date',
            'first_new_date', 'out_first_gn', 'out_games', 'team_games', 'fill_in', 'fill_in_for']
    with open(os.path.join(OUT, 'changes.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for e in changes:
            w.writerow({k: e[k] for k in cols})

    real = [e for e in changes if not e['fill_in']]
    p(f'\ncandidate changes {len(changes)}: fill-ins (regular coach returned) {len(changes) - len(real)}, '
      f'mid-season changes {len(real)}')
    for s in sorted({e['season'] for e in changes}):
        p(f'\n{s}:')
        for e in changes:
            if e['season'] == s:
                tag = f'  FILL-IN inside {e["fill_in_for"]}' if e['fill_in'] else f'  [{e["status"]}]'
                p(f'  {e["team"]:3s} after game {e["last_gn"]:2d}/{e["team_games"]} ({e["last_date"]}, new coach from '
                  f'{e["first_new_date"]}): {e["out_raw"]} ({e["out_games"]} g) -> {e["in_raw"]}{tag}')

    p('\n=== eligibility for the N = 20 test (game numbers only)')
    st = Counter(e['status'] for e in real)
    p('status of the mid-season changes:', dict(st))
    test = [e for e in real if e['status'] == 'in test']
    early = [e for e in test if e['last_gn'] <= 41]
    late = [e for e in test if e['last_gn'] >= 42]
    p(f'in test: {len(test)}; early (games 20-41): {len(early)}; late (games 42+): {len(late)}')
    p('late changes by game of change:', sorted(e['last_gn'] for e in late))
    p(f'late changes whose after window ends at or before game 74 (k + 20 <= 74): '
      f'{sum(1 for e in late if e["last_gn"] + N <= 74)}; ends at game 75 or later: '
      f'{sum(1 for e in late if e["last_gn"] + N >= 75)}')
    p('in test per season:', dict(sorted(Counter(e['season'] for e in test).items())))
    p('late per season:', dict(sorted(Counter(e['season'] for e in late).items())))
    eras = {'1985-86..1998-99 (no OT-loss point)': lambda s: s < '19992000',
            '1999-00..2003-04 (OT-loss point, 4-on-4 OT)': lambda s: s >= '19992000'}
    for lab, f in eras.items():
        p(f'  {lab}: in test {sum(1 for e in test if f(e["season"]))}, early '
          f'{sum(1 for e in early if f(e["season"]))}, late {sum(1 for e in late if f(e["season"]))}')
    log.close()


if __name__ == '__main__':
    main()

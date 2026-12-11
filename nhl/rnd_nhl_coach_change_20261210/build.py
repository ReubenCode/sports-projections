#!/usr/bin/env python3
"""Step 0 of the NHL "new coach bounce" study (R&D 2026-12-10): per team-game table + every mid-season head-coach change.

    python nhl/rnd_nhl_coach_change_20261210/build.py

Reads only the caches written by fetch.py (no network). Writes
- cache/team_games.csv.gz  one row per team-game, 2005-06 .. 2026-27 regular season (git-ignored; rebuildable)
- out/changes.csv          every mid-season change (outgoing coach's last game -> next game's coach), with flags
- out/coach_history.csv    games per (season, team, coach), 1985-86 .. 2026-27 (history seasons by bisection)
- out/build.txt            printout: coverage, missing coaches, the change list per season

This step reads coach names and game counts only. It does not read any result (points, goals, shot attempts) of any window;
those are read by analyze.py after PREREG.md is committed.
"""
import csv
import gzip
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch  # noqa: E402  (cache paths + bisection helpers; no network when the cache is complete)

OUT = os.path.join(HERE, 'out')

# Name variants of the SAME person (filled in from the Step-0 inspection of the name list, before any outcome is read).
ALIASES = {
}


def norm(name):
    if not name:
        return None
    s = unicodedata.normalize('NFKD', name)
    s = ''.join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = re.sub(r"[.'’-]", ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return ALIASES.get(s, s)


def load_rows(rep, y):
    with gzip.open(os.path.join(fetch.CACHE, 'stats', f'{rep}_{fetch.season_id(y)}.json.gz'), 'rt') as fh:
        return json.load(fh)


def rr_coaches(gid):
    p = os.path.join(fetch.CACHE, 'rightrail', str(gid)[:4], f'{gid}.json.gz')
    if not os.path.exists(p):
        return None
    with gzip.open(p, 'rt') as fh:
        d = json.load(fh)
    gi = (d or {}).get('gameInfo', {})
    return {s: ((gi.get(s) or {}).get('headCoach') or {}).get('default') for s in ('homeTeam', 'awayTeam')}


def team_games(y, with_coach=True):
    summ = load_rows('summary', y)
    shoot = {(r['gameId'], r['teamId']): r for r in load_rows('summaryshooting', y)} if y >= 2010 else {}
    by_game = defaultdict(list)
    for r in summ:
        if r.get('gameId'):
            by_game[r['gameId']].append(r)
    rows = []
    for gid, rs in by_game.items():
        if len(rs) != 2:
            print(f'  WARNING {gid}: {len(rs)} team rows', flush=True)
            continue
        co = rr_coaches(gid) if with_coach else None
        for r, o in ((rs[0], rs[1]), (rs[1], rs[0])):
            side = 'homeTeam' if r['homeRoad'] == 'H' else 'awayTeam'
            sh = shoot.get((gid, r['teamId']))
            rows.append({
                'season': fetch.season_id(y), 'teamId': r['teamId'], 'team': o['opponentTeamAbbrev'],
                'opp': r['opponentTeamAbbrev'], 'date': r['gameDate'], 'gameId': gid, 'ha': r['homeRoad'],
                'pts': r['points'], 'gf': r['goalsFor'], 'ga': r['goalsAgainst'],
                'satF': sh['satFor'] if sh else '', 'satA': sh['satAgainst'] if sh else '',
                'coach': (co or {}).get(side) or '',
            })
    rows.sort(key=lambda x: (x['teamId'], x['date'], x['gameId']))
    gn = defaultdict(int)
    for x in rows:
        gn[x['teamId']] += 1
        x['gn'] = gn[x['teamId']]
    return rows


def history_coach_runs(y):
    """Reconstruct per-game coach for a history season from the bisection probes (cached right-rail files only)."""
    seq = fetch.team_sequences(y)
    out = {}
    for tid, gs in seq.items():
        known = {}
        for i, (d, gid, side) in enumerate(gs):
            c = rr_coaches(gid)
            if c is not None:
                known[i] = norm(c[side])
        idx = sorted(known)
        coach = [None] * len(gs)
        for a, b in zip(idx, idx[1:]):
            if known[a] == known[b]:
                for i in range(a, b + 1):
                    coach[i] = known[a]
            else:
                coach[a], coach[b] = known[a], known[b]
        if idx:
            coach[idx[-1]] = known[idx[-1]]
        out[tid] = [(gs[i][0], coach[i]) for i in range(len(gs))]
    return out


def find_changes(seq):
    """seq: one team-season's rows in game order (with 'cn' = normalized coach or None).
    A candidate change = the last game of each listed coach that is not the team's last game. Flags:
      fill_in  the outgoing coach's games lie strictly inside another coach's span this season (a stand-in: illness,
               suspension, protocol absence), so the regular coach returned: NOT a change;
      return   the outgoing coach appears again later (cannot happen by construction; kept as a check)."""
    n = len(seq)
    span = {}
    for i, x in enumerate(seq):
        c = x['cn']
        if c is None:
            continue
        a, b, k = span.get(c, (i, i, 0))
        span[c] = (min(a, i), max(b, i), k + 1)
    ev = []
    for c, (a, b, k) in span.items():
        if b == n - 1:
            continue
        inside = [o for o, (oa, ob, ok) in span.items() if o != c and oa < a and ob > b]
        nxt = next((seq[j]['cn'] for j in range(b + 1, n) if seq[j]['cn'] is not None), None)
        ev.append({'out_coach': c, 'out_first_gn': a + 1, 'last_gn': b + 1, 'out_games': k, 'in_coach': nxt,
                   'fill_in': bool(inside), 'fill_in_for': '|'.join(inside)})
    ev.sort(key=lambda e: e['last_gn'])
    return ev


def main():
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, 'build.txt'), 'w')

    def p(*a):
        s = ' '.join(str(x) for x in a)
        print(s, flush=True)
        log.write(s + '\n')

    all_rows = []
    hist = defaultdict(int)          # (season, team, coach) -> games
    raw_names = defaultdict(set)     # normalized -> raw spellings
    for y in fetch.STUDY_SEASONS:
        rows = team_games(y)
        miss = sum(1 for x in rows if not x['coach'])
        nsat = sum(1 for x in rows if x['satF'] != '')
        for x in rows:
            x['cn'] = norm(x['coach'])
            if x['coach']:
                raw_names[x['cn']].add(x['coach'])
                hist[(x['season'], x['team'], x['cn'])] += 1
        p(f'{fetch.season_id(y)}: {len(rows) // 2} games, {len(rows)} team-games, coach missing on {miss}, '
          f'5v5 shot attempts on {nsat}, last date {max(x["date"] for x in rows)}')
        all_rows.extend(rows)
    for y in fetch.HISTORY_SEASONS:
        runs = history_coach_runs(y)
        unknown = 0
        for tid, gs in runs.items():
            for d, c in gs:
                if c is None:
                    unknown += 1
                else:
                    hist[(fetch.season_id(y), str(tid), c)] += 1
        p(f'{fetch.season_id(y)} (history, bisection): {len(runs)} teams, team-games with no coach inferred {unknown}')

    multi = {k: v for k, v in raw_names.items() if len(v) > 1}
    p('\nraw spellings that normalize to one name:', json.dumps({k: sorted(v) for k, v in multi.items()}))
    p('all normalized coach names 2005-06 .. 2026-27 (%d):' % len(raw_names), ', '.join(sorted(raw_names)))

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
        for e in find_changes(seq):
            last = seq[e['last_gn'] - 1]
            nxt = seq[e['last_gn']]
            e.update({'season': s, 'teamId': tid, 'team': last['team'], 'last_date': last['date'],
                      'first_new_date': nxt['date'], 'team_games': len(seq),
                      'out_raw': next(x['coach'] for x in seq if x['cn'] == e['out_coach']),
                      'in_raw': next((x['coach'] for x in seq if x['cn'] == e['in_coach']), '')})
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
                tag = f'  FILL-IN inside {e["fill_in_for"]}' if e['fill_in'] else ''
                p(f'  {e["team"]:3s} after game {e["last_gn"]:2d}/{e["team_games"]} ({e["last_date"]}): '
                  f'{e["out_raw"]} ({e["out_games"]} g) -> {e["in_raw"]}{tag}')
    log.close()


if __name__ == '__main__':
    main()

"""Line combinations and power-play units from NHL shift charts.

Method (second by second):
  * every shift row (typeCode 517) puts a player on the ice for seconds [start, end) of its period;
  * positions come from the play-by-play rosterSpots (C/L/R = forward, D = defence, G = goalie);
  * a second is 5-on-5 when each team has exactly 5 skaters and 1 goalie on the ice (periods 1-3 only);
  * forward trio = the 3 forwards on the ice in a 5-on-5 second with exactly 3 F + 2 D; D pair = the 2 D in that second;
  * a power-play second = the team has 1 goalie and more skaters than the opponent (opponent goalie in); the PP unit is
    the set of skaters on the ice for the team with the advantage.
Lines are then picked greedily: the trio with the most 5-on-5 seconds together, then the next trio with no player in
common, etc. Only players who dressed in the team's most recent game are eligible.
"""
from collections import Counter, defaultdict

from xg import secs

FWD = {'C', 'L', 'R'}


def on_ice_seconds(shift_rows, positions):
    """{(period, second): {team_id: {'F': set, 'D': set, 'G': set}}} for periods 1-3."""
    ice = defaultdict(lambda: defaultdict(lambda: {'F': set(), 'D': set(), 'G': set()}))
    for r in shift_rows:
        if r.get('typeCode') != 517 or not r.get('startTime') or not r.get('endTime'):
            continue
        per = r['period']
        if per > 3:
            continue
        pos = positions.get(r['playerId'])
        if pos is None:
            continue
        grp = 'G' if pos == 'G' else ('D' if pos == 'D' else 'F')
        a, b = secs(r['startTime']), secs(r['endTime'])
        for s in range(a, b):
            ice[(per, s)][r['teamId']][grp].add(r['playerId'])
    return ice


def game_units(shift_rows, positions, team_id, opp_id):
    """Counters of seconds: forward trios and D pairs at 5v5, skater units on the power play; plus 5v5 seconds."""
    trios, pairs, pp = Counter(), Counter(), Counter()
    s5 = 0
    pp_secs = 0
    for _, teams in on_ice_seconds(shift_rows, positions).items():
        us, them = teams.get(team_id), teams.get(opp_id)
        if not us or not them:
            continue
        nus, nthem = len(us['F']) + len(us['D']), len(them['F']) + len(them['D'])
        if len(us['G']) == 1 and len(them['G']) == 1 and nus == 5 and nthem == 5:
            s5 += 1
            if len(us['F']) == 3 and len(us['D']) == 2:
                trios[frozenset(us['F'])] += 1
                pairs[frozenset(us['D'])] += 1
        elif len(us['G']) == 1 and len(them['G']) == 1 and nus > nthem and nus <= 5:
            pp_secs += 1
            pp[frozenset(us['F'] | us['D'])] += 1
    return trios, pairs, pp, s5, pp_secs


def greedy(counter, k, eligible):
    out, used = [], set()
    for combo, n in counter.most_common():
        if len(out) == k:
            break
        if combo & used or not combo <= eligible:
            continue
        out.append((combo, n))
        used |= combo
    return out

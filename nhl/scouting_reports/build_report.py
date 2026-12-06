#!/usr/bin/env python3
"""One-page NHL opponent scouting report (coach-style game prep), built only from public NHL data.

    python nhl/scouting_reports/build_report.py --team TBL --opp CBJ --date 2026-12-07

Writes nhl/scouting_reports/reports/<date>_<TEAM>_<OPP>/:
  report_social.png  1080x1350, dark (X / LinkedIn)
  report_print.png   2160x2700, light (print at any size)      report_print.pdf  US Letter, light
  facts.json         every number on the page + its sample, game ids and sources (the audit recomputes from this)
  methods.md         how each number is made, which games it covers, what is missing
  report_social.html / report_print.html   the rendered pages

Options: --through YYYY-MM-DD (last game day included; default = the day before --date), --recent-n 10,
--lines-games 5, --keys cat1,cat2,cat3 (force key categories from the pool in facts.json), --no-render.
No model output appears here: no win probabilities or forecasts. Everything is what has happened.
Gentle by design: one HTTP request at a time (0.5 s apart), caches reused, pure-Python parsing (~1-2 min CPU).
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compute  # noqa: E402
import extras  # noqa: E402
import keys as keymod  # noqa: E402
import print_facts  # noqa: E402
import print_report  # noqa: E402
import report_html  # noqa: E402
import templates_alt  # noqa: E402
from keys import ordinal  # noqa: E402


def r1(x):
    return None if x is None else round(x, 3)


def methods_md(F, chosen, outdir):
    team, opp = F['meta']['team'], F['meta']['opp']
    T = F['teams']
    lines = []
    w = lines.append
    w(f"# Scouting report methods: {F['game']['away']} at {F['game']['home']}, {F['game']['date']}")
    w('')
    w(f"Built {F['meta']['built_utc']} UTC by `nhl/scouting_reports/build_report.py --team {team} --opp {opp} "
      f"--date {F['meta']['date']} --through {F['meta']['through']}`. Every number is in `facts.json` with its sample.")
    w('')
    w('## Data')
    w(f"- **Games:** every finished 2026-27 regular-season game through {F['meta']['through']} "
      f"({F['meta']['league_games']} league games; {team} {T[team]['season']['gp']} GP, {opp} {T[opp]['season']['gp']} GP). "
      'Game list from api-web `club-schedule-season` for all 32 teams.')
    w('- **Play-by-play:** api-web `gamecenter/<id>/play-by-play`, cached in `nhl/rnd_shots_goalies_st_20261119/cache_pbp/`.')
    w('- **Power play / penalty kill:** NHL stats API `team/powerplay` and `team/penaltykill`, one row per team-game, '
      'cut at the same date. PP% = PP goals / PP opportunities; PK% = 1 - PP goals against / times short-handed. '
      'PP and PK time come from the same rows (`ppTimeOnIcePerGame`, `pkTimeOnIcePerGame`).')
    w('- **Goalies:** NHL stats API `goalie/summary` per game (starts, shots against, saves).')
    w('- **Shift charts:** stats API `shiftcharts`; when it returns nothing (on 2026-12-05 it had no chart for whole '
      'blocks of 2026-27 games, e.g. 2026020154-203 and 2026020299-346; per-game source listed below), the official '
      'HTML time-on-ice reports '
      '(`nhl.com/scores/htmlreports/<season>/TH|TV<game>.HTM`), players matched by team + sweater number. '
      'Check: on 3 games that have both (2026020374, 2026020445, 2026020453), the HTML parse reproduces every API '
      'shift exactly (same player, period, start, end).')
    w(f"- **Injury list:** ESPN `hockey/nhl/injuries` at {F['meta']['injuries_fetched_utc']} UTC (status only).")
    w('')
    w('## Definitions')
    w('- **5-on-5** = play-by-play situationCode `1551` (both goalies in, five skaters each). Unblocked attempts '
      '(Fenwick) = goals + shots on goal + missed shots; FF% = own / (own + against). Check: FF% matches the NHL\'s own '
      '5v5 `usatPct` (stats API `team/percentages`) within 0.03 points for all 32 teams. Blocked-shot counting differs '
      'slightly from the NHL\'s SAT% (0.26 points mean gap), which is why the page shows FF% rather than CF%; CF% is '
      'still in facts.json. 5v5 shooting %, save % and their sum match the NHL report exactly for both teams.')
    w('- **xG** = the 12/5 public play-by-play model (`nhl/rnd_season_improvements_20261205/build_ixg.py`, blind-audited, '
      'fit on 2017-18..2022-23): logistic regression on distance, log distance, angle, shot type, rebound (<= 3 s), '
      'a 4-second "rush" flag and strength. Its saved intercept was in standardized units; `calibrate_xg.py` recovers '
      'the raw intercept and reproduces the saved 2022-23 and 2021-22 xG totals, AUC and log loss to 1e-4 '
      '(`xg_model.json`). Applied to unblocked, non-empty-net, non-penalty-shot attempts. '
      f"2026-27: the model gives {F['meta']['xg_check_league']['xg_sum_raw']} xG for "
      f"{F['meta']['xg_check_league']['goals_unblocked_non_en']} goals on the same attempts (it runs high on recent "
      f"seasons), so every 2026-27 xG is multiplied by {F['meta']['xg_check_league']['scale_applied']} (league xG = "
      'league goals). Shares and ranks do not change; per-2:00 rates and GSAx become league-calibrated (a league-'
      'average goalie is about 0 GSAx). Blind audit 12/5 caught the unscaled GSAx running ~+2 high per goalie.')
    w(f"- **Close range** = unblocked attempt within {compute.CLOSE_FT:.0f} ft of the net (play-by-play coordinates).")
    w('- **Shooting + save %** (PDO) = 5-on-5 shooting % + 5-on-5 save %, 100 = league normal.')
    w('- **GSAx** = (scaled) xG of unblocked non-empty-net, non-penalty-shot attempts a goalie faced (all strengths) '
      'minus goals on them. "Unblocked attempts" includes missed shots, so it is more than shots on goal.')
    w('- **PP attempts by player** = all attempts (incl. blocked) while his team has more skaters with both goalies in '
      'net (6-on-5 with the goalie pulled is excluded). Ties at 3rd are all shown.')
    w('- **Lines:** second-by-second on-ice sets from shift charts (periods 1-3). Forward trio / D pair = the three '
      'forwards / two defencemen on the ice in a 5-on-5 second with exactly 3 F + 2 D. Lines shown = the most recent '
      'game, greedy by 5v5 time together (no player twice). PP = the five skaters with the most power-play time '
      'together in the last games listed below, among players who dressed in the most recent game; when the '
      'regular unit has injured players this can be a lightly used unit, so its time is shown. Players on the '
      'injury list are tagged.')
    w('- **Ranks** are of 32 teams; 1st = best for the team (fewest for "against" stats). Ties share the better rank.')
    w('')
    w('## Which games each number covers')
    for a in (F['game']['away'], F['game']['home']):
        t = T[a]
        L = t['lines']
        w(f"- **{a}:** season = {t['season']['gp']} games; last 10 = {t['recent']['first']} to {t['recent']['last']} "
          f"(game ids {', '.join(str(f['game_id']) for f in t['recent']['form'])}); lines = game {L['last_game']}; "
          f"PP units = games {', '.join(map(str, L['games_used']))} "
          f"(sources: {', '.join(f'{k}:{v}' for k, v in L['shift_source'].items())}); "
          f"missing charts: {L['games_missing_chart'] or 'none'}.")
        if L.get('missed_last_game'):
            w(f"  - Dressed in that window but not in the last game: "
              + ', '.join(f"{m['full']} ({m['injury_status'] or 'not on injury list'})" for m in L['missed_last_game']))
    w('')
    w('## Keys shown (the full pool is in facts.json `keys.pool`)')
    for k in chosen:
        w(f"- **{k['title']}** ({k['category']}, score {k['score']}): {k['text']}")
    w('')
    if F.get('extras'):
        E = F['extras']
        w('## Alternative templates (B, C, D): extra facts')
        w('- `extras.shot_map` (template B rink view): every 5-on-5 (situationCode 1551) unblocked attempt for and '
          'against each team, in attacking coordinates (net at x = +89 ft), rebuilt from the play-by-play cache by '
          '`extras.py`; the counts reproduce ff5f / ff5a / close5f / close5a above exactly (asserted). Heat = Gaussian-'
          'smoothed (sigma 4.5 ft) attempts per team game on a 2-ft grid, one shared scale for all four rinks; white '
          'dots = goals. Attempts from outside the zone (x < 25) are counted but not drawn: '
          + ', '.join(f"{t} {E['shot_map'][t]['for']['n_outside_zone']} for / "
                      f"{E['shot_map'][t]['against']['n_outside_zone']} against" for t in E['shot_map']) + '.')
        w('- `extras.league_table` (template D strips): the season values of the plotted metrics for all 32 teams '
          '(5-on-5 and PP/PK xG from play-by-play; PP/PK counts and time from the stats API per-game rows, same date '
          "cut). Both teams' values and ranks are asserted equal to `teams.*.season` / `season_ranks`.")
        w('- Template C ranks and values are the same `season` / `season_ranks` fields as template A.')
        w('')
    if F.get('print'):
        Pp = F['print']
        S = Pp['special_teams']
        w('## Template P (two-page print pre-scout): extra facts in `print` (print_facts.py)')
        w('- `print.last5`: each team\'s last 5 games from `recent.form`; 5v5 unblocked attempts and scaled xG for and '
          'against per game from play-by-play (situationCode 1551). Last-5 share = pooled over the 5 games.')
        w('- `print.goalies`: shots on goal + goals (not empty net, not penalty shots, all strengths, shootouts '
          'excluded) by shot location for each opposing goalie, from play-by-play `goalieInNetId`. Zones in the '
          "shooter's attacking coordinates (net at x = 89): inner slot = within 20 ft of the net; slot = |y| <= 22 "
          '(between the faceoff dots) and x >= 54 (top of the circles), beyond 20 ft; left / right circle and wall = '
          '|y| > 22, x >= 54 (y > 0 = shooter\'s left); high = 25 <= x < 54; outside the zone = x < 25. Goal totals '
          'are asserted equal to `goalies[].goals_unblocked_non_en`; shot and goal totals also equal the NHL stats '
          'API (`stats_api_sa`, `stats_api_ga`). League column = every goalie, same rules. Catching hand: api-web '
          'roster. Rebound = attempt within 3 s of the same team\'s previous attempt (xG model definition).')
        w(f"- `print.special_teams`: last {len(S['games_used'])} {F['meta']['opp']} games "
          f"({', '.join(map(str, S['games_used']))}; sources {S['shift_source']}). Every second of periods 1-3 with "
          'both goalies in and the teams at different skater counts (from shift charts) is a power-play or '
          'penalty-kill second; the unit = the skaters on the ice. Attempts (incl. blocked) and scaled xG with the '
          'shooter\'s team on the man advantage are matched to the unit on the ice at that second (the second before '
          'when a goal ends every shift at that second). Units / pairs = greedy by time among players who dressed '
          'in the last game. First out = on the ice in the first second of each power play / penalty kill. Checks: '
          f"PP seconds {S['pp']['sec']} = NHL stats API {S['pp']['stats_api_sec']:.0f}; PK seconds {S['pk']['sec']} = "
          f"{S['pk']['stats_api_sec']:.0f}; PP goals {S['pp']['g']} = API {S['pp']['stats_api_goals']}; PK goals "
          f"against {S['pk']['g']} = API {S['pk']['stats_api_goals_against']}.")
        w('- `print.zone_starts`: 5v5 faceoffs (situationCode 1551, periods 1-3) in the lines window with the whole '
          'trio / pair on the ice at the faceoff second, by zone from the scouted team\'s view (the event zoneCode is '
          'the winner\'s view; flipped for the loser). The window TOI together is re-derived and asserted equal to '
          '`lines.*.toi_window`.')
        w('- `print.faceoffs`: every play-by-play faceoff this season (all strengths, OT included). Zone = zoneCode '
          '(winner\'s view) flipped for the loser. Dot side for end-zone draws (|x| > 25): the player\'s attacking '
          'direction comes from the zoneCode and the sign of x; left = y > 0 in his attacking coordinates, i.e. his '
          'left as he faces the net he attacks. Check (`coord_check.py hand`): 70.1% of left-shot defencemen\'s point '
          'shots and 23.0% of right-shot D\'s have y > 0 in attacking coordinates (they play their own side), so '
          'y > 0 is the shooter\'s left. Short-handed = fewer skaters with both goalies in. Checks: n, wins, O/N/D '
          f"zone counts and SH draws vs NHL stats API `skater/faceoffwins`: {Pp['checks']['faceoffs_vs_stats_api']}.")
        w('- `print.penalties`: play-by-play penalty events, season: drawnByPlayerId (other team committed) and '
          'committedByPlayerId (scouted team).')
        w('- `print.key_players`: goals, assists, points (play-by-play goal events, no shootout), 5v5 points '
          '(situationCode 1551), PP points (more skaters, both goalies in), SOG, points in the last 5 games; players '
          f"who dressed in the last game, top 6 by points with ties. vs NHL stats API: "
          f"{Pp['checks']['key_players_vs_stats_api']}.")
        cc = Pp['coord_check']
        w(f"- Shot-coordinate drift check (`coord_check.py drift`, first 400 games of each season, 5v5 unblocked): "
          'mean distance 35.4 / 37.1 / 35.8 / 35.0 ft and within-20-ft share 30.0 / 27.8 / 29.4 / 30.6% for '
          '2023-24 / 2024-25 / 2025-26 / 2026-27, goal rate by 10-ft band in line with earlier seasons, no change in '
          'x parity. No sign of a 2026-27 change in how shot location is recorded; the season xG is rescaled to '
          f"league goals anyway. Full season so far: n {cc['n']}, mean {cc['mean_dist_ft']} ft, within 20 ft "
          f"{cc['within_20ft_pct']}%.")
        w('- Not on template P (needs video or tracking): PP / PK formation, forecheck and neutral-zone structure, '
          'breakouts and entries, faceoff set plays, puck placement on the net (glove / blocker / high / low).')
        w('')
    w('## Honest limits')
    w('- ~27 games is a small sample. Split-half reliability of PK% at 25 games per half is about 0.18 and goalie '
      'save % about 0.24 (11/19 R&D, `nhl/rnd_shots_goalies_st_20261119`): most of the spread between teams in those '
      'numbers is chance. Shot and xG shares stabilise much faster.')
    w('- The "rush" flag inside the xG model is not a rush measure (11/19 audit); the report never quotes rush shots.')
    w('- Lines change daily (injuries, call-ups). The report shows the most recent game; rebuild on game morning.')
    w('- Season numbers include games played before the current injuries.')
    w('- Not on this report by design: model win probabilities or forecasts.')
    open(os.path.join(outdir, 'methods.md'), 'w').write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--team', required=True)
    ap.add_argument('--opp', required=True)
    ap.add_argument('--date', required=True)
    ap.add_argument('--through', default=None)
    ap.add_argument('--recent-n', type=int, default=10)
    ap.add_argument('--lines-games', type=int, default=5)
    ap.add_argument('--keys', default='')
    ap.add_argument('--no-render', action='store_true')
    ap.add_argument('--from-facts', action='store_true', help='re-render from an existing facts.json (no data pulls)')
    ap.add_argument('--out', default=None)
    ap.add_argument('--template', default='A',
                    help='A (default: report_social + report_print) or any of B,C,D comma-separated '
                         '(writes report_social_<X>.png only; see templates_alt.py); P = two-page print pre-scout '
                         '(report_P_print.pdf, report_P_page1/2.png at 2x, report_P_tablet_page1/2.png; print_report.py)')
    a = ap.parse_args()
    tpls = [x.strip().upper() for x in a.template.split(',') if x.strip()]
    assert tpls and all(len(x) == 1 and x in 'ABCDP' for x in tpls), a.template
    outdir = a.out or os.path.join(HERE, 'reports', f'{a.date}_{a.team}_{a.opp}')
    if a.from_facts:
        F = json.load(open(os.path.join(outdir, 'facts.json')))
        F.pop('keys', None)
    else:
        F = compute.compute(a.team, a.opp, a.date, a.through, a.recent_n, a.lines_games)
    pool = keymod.candidates(F)
    chosen = keymod.pick(pool, 3, [k for k in a.keys.split(',') if k] or None)
    F['keys'] = {'shown': chosen, 'pool': pool}
    if any(x != 'A' for x in tpls) and 'extras' not in F:
        F['extras'] = extras.compute_extras(F)     # shot locations + all-32-team values, cross-checked vs facts
    if 'P' in tpls:
        F['print'] = print_facts.compute_print(F)  # goalie map, units, zone starts, faceoffs (cross-checked)
    os.makedirs(outdir, exist_ok=True)
    txt = json.dumps(F, indent=1, default=str)
    # shot-map points ([x, y, goal]) one per line instead of five (still plain JSON)
    txt = re.sub(r'\[\s*(-?[\d.]+),\s*(-?[\d.]+),\s*(\d)\s*\]', r'[\1, \2, \3]', txt)
    with open(os.path.join(outdir, 'facts.json'), 'w') as f:
        f.write(txt)
    methods_md(F, chosen, outdir)
    jobs = []
    if 'A' in tpls:
        for theme, name in (('dark', 'report_social'), ('light', 'report_print')):
            with open(os.path.join(outdir, name + '.html'), 'w') as f:
                f.write(report_html.build(F, chosen, theme))
        jobs += [(f'{outdir}/report_social.html', f'{outdir}/report_social.png', '1080', '1350', '1'),
                 (f'{outdir}/report_print.html', f'{outdir}/report_print.png', '1080', '1350', '2'),
                 (f'{outdir}/report_print.html', f'{outdir}/report_print.pdf', '1080', '1350', '0.7')]
    if 'P' in tpls:
        with open(os.path.join(outdir, 'report_P.html'), 'w') as f:
            f.write(print_report.build(F))
        for pg in (1, 2):
            with open(os.path.join(outdir, f'report_P_p{pg}.html'), 'w') as f:
                f.write(print_report.build(F, pages=(pg,)))
            with open(os.path.join(outdir, f'report_P_t{pg}.html'), 'w') as f:
                f.write(print_report.build(F, pages=(pg,), zoom=round(1024 / 816, 6)))
            jobs += [(f'{outdir}/report_P_p{pg}.html', f'{outdir}/report_P_page{pg}.png', '816', '1056', '2'),
                     (f'{outdir}/report_P_t{pg}.html', f'{outdir}/report_P_tablet_page{pg}.png', '1024', '1366', '1')]
        jobs.append((f'{outdir}/report_P.html', f'{outdir}/report_P_print.pdf', '816', '1056', '1', 'margin0'))
    for x in tpls:
        if x in 'AP':
            continue
        with open(os.path.join(outdir, f'report_social_{x}.html'), 'w') as f:
            f.write(templates_alt.build(F, chosen, x, 'dark'))
        jobs.append((f'{outdir}/report_social_{x}.html', f'{outdir}/report_social_{x}.png', '1080', '1350', '1'))
    if a.no_render:
        return
    js = os.path.join(HERE, 'render.mjs')
    bad = 0
    for args in jobs:
        r = subprocess.run(['node', js, *args], capture_output=True, text=True)
        print(os.path.basename(args[1]), 'ok' if r.returncode == 0 else f'CHECK (exit {r.returncode})', r.stderr.strip())
        bad += r.returncode != 0
    print('wrote', outdir)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()

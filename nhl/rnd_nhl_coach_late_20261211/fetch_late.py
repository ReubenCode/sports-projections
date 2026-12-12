#!/usr/bin/env python3
"""Out-of-sample test of the "late coaching change" lead (R&D 2026-12-11): fetch the head coach of EVERY regular-season game
1985-86 .. 2003-04 (2004-05: lockout, no season). Research only; nothing here touches models, pages, crons or the box.

    nice -n 10 ~/MLB2026_venv311/bin/python nhl/rnd_nhl_coach_late_20261211/fetch_late.py

Reuses the 12/10 study's fetcher (`nhl/rnd_nhl_coach_change_20261210/fetch.py`: same endpoints, same global limit of
5 requests/second, 3 worker threads, retries with backoff), pointed at this folder's git-ignored cache/:
- api.nhle.com/stats/rest/en/team/summary?isGame=true   per team-game rows (game list + results), 1985-86 .. 2003-04
- api-web.nhle.com/v1/gamecenter/{gameId}/right-rail     gameInfo.{homeTeam,awayTeam}.headCoach.default, every game
The 12/10 study fetched only a bisection sample of the pre-2005 games ("history" mode); this fetches all of them so every
change is pinned to its exact game and fill-ins (A -> B -> A) are seen.
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'rnd_nhl_coach_change_20261210'))
import fetch  # noqa: E402  the 12/10 fetcher, reused

fetch.CACHE = os.path.join(HERE, 'cache')
SEASONS = fetch.HISTORY_SEASONS          # 1985 .. 2003 (start years), 2004-05 lockout excluded


def main():
    gids = []
    for y in SEASONS:
        rows = fetch.team_games('summary', y)
        g = sorted({r['gameId'] for r in rows if r.get('gameId')})
        print(f'{fetch.season_id(y)}: {len(rows)} team-game rows, {len(g)} games', flush=True)
        gids.extend(g)
    todo = [g for g in gids if not os.path.exists(os.path.join(fetch.CACHE, 'rightrail', str(g)[:4], f'{g}.json.gz'))]
    print(f'{len(gids)} games 1985-86 .. 2003-04, {len(todo)} right-rail files to fetch', flush=True)
    done = [0]

    def one(g):
        fetch.right_rail(g)
        done[0] += 1
        if done[0] % 1000 == 0:
            print(f'  {done[0]}/{len(todo)}', flush=True)

    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, todo))
    print('right-rail done', flush=True)


if __name__ == '__main__':
    main()

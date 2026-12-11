"""Audit spot-check: study's landing cache vs live api-web (and bios vs live stats REST). Own code."""
import json, gzip, glob, os, random, time, urllib.request
import pandas as pd

C = os.path.join(os.environ.get('LANDING_CACHE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cache', 'landing'), '')
HERE = os.path.dirname(os.path.abspath(__file__))
ids = sorted(int(os.path.basename(f).split('.')[0]) for f in glob.glob(C + '*.gz'))
random.seed(11)


def load(i):
    return json.load(gzip.open(C + f'{i}.json.gz'))


ahl = [i for i in ids if any(r['leagueAbbrev'] == 'AHL' and r['gameTypeId'] == 2 and r['season'] >= 20180000
                             for r in load(i)['seasonTotals'])]
pick = random.sample(ids, 20) + random.sample(ahl, 12)


def get(u):
    for k in range(3):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'audit/1'}),
                                                     timeout=20).read())
        except Exception as e:
            time.sleep(2)


def ah(d):
    return sorted((r['season'], r.get('gamesPlayed'), r.get('shotsAgainst'), r.get('goalsAgainst'))
                  for r in d['seasonTotals'] if r['leagueAbbrev'] == 'AHL' and r['gameTypeId'] == 2)


bad = n = ahln = ahlbad = 0
for i in dict.fromkeys(pick):
    live = get(f'https://api-web.nhle.com/v1/player/{i}/landing')
    time.sleep(0.4)
    c = load(i)
    n += 1
    if not (live['heightInInches'] == c['heightInInches'] and live['weightInPounds'] == c['weightInPounds']):
        bad += 1
        print('HW DIFF', i, live['heightInInches'], live['weightInPounds'], c['heightInInches'], c['weightInPounds'])
    la, ca = ah(live), ah(c)
    ahln += len(la)
    if la != ca:
        ahlbad += 1
        print('AHL DIFF', i, la[-3:], ca[-3:])
print('checked', n, 'hw mismatches', bad, 'ahl rows compared', ahln, 'goalies with ahl mismatch', ahlbad)
inp = pd.read_csv(os.path.join(HERE, '..', 'inputs', 'bios_by_season.csv'))
for y in (1990, 2010, 2025):
    d = get(f'https://api.nhle.com/stats/rest/en/goalie/bios?limit=-1&cayenneExp=seasonId={y}{y+1}%20and%20gameTypeId=2')['data']
    lv = pd.DataFrame([{'player_id': r['playerId'], 'height': r.get('height'), 'weight': r.get('weight'),
                        'gp': r.get('gamesPlayed')} for r in d])
    s = inp[inp.season_start == y].merge(lv, on='player_id', how='outer', indicator=True)
    mm = int(((s.height_x != s.height_y) | (s.weight_x != s.weight_y) | (s.games_played != s.gp)).sum())
    print(y, 'live', len(lv), 'input', int((inp.season_start == y).sum()), s['_merge'].value_counts().to_dict(), 'mismatch', mm)
    time.sleep(1)

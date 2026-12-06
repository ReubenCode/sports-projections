"""Current team / status for Rays hitters + Rays transactions since 2026-10-01 (MLB Stats API). Prints; writes rays_status.txt"""
import csv, json, urllib.request
def get(u):
    with urllib.request.urlopen(u, timeout=20) as r: return json.load(r)
ids = [r['player_id'] for r in csv.DictReader(open('rays_team_rows_2026.csv'))] + ['689414', '676439', '663611', '596103', '622761']
j = get('https://statsapi.mlb.com/api/v1/people?personIds=' + ','.join(ids) + '&hydrate=currentTeam')
lines = []
for p in j['people']:
    lines.append(f"{p['id']} {p['fullName']} bornAge={p.get('currentAge')} currentTeam={p.get('currentTeam', {}).get('name')} active={p.get('active')}")
t = get('https://statsapi.mlb.com/api/v1/transactions?teamId=139&startDate=2026-10-01&endDate=2026-12-05')
lines.append('--- Rays transactions 2026-10-01..2026-12-05')
for x in t.get('transactions', []):
    lines.append(f"{x.get('date')} {x.get('typeDesc')}: {x.get('description')}")
open('rays_status.txt', 'w').write('\n'.join(lines))
print('\n'.join(lines))

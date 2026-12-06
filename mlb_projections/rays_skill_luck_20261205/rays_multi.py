"""Which 2026 multi-team hitters spent time with the Rays? MLB Stats API (primary). Writes rays_multi_stints.csv"""
import csv, json, time, urllib.request
def get(u):
    with urllib.request.urlopen(u, timeout=20) as r: return json.load(r)
rows = list(csv.DictReader(open('multi_team_2026.csv')))
out = []
for r in rows:
    j = get(f"https://statsapi.mlb.com/api/v1/people/{r['player_id']}/stats?stats=season&group=hitting&season=2026&gameType=R")
    for sp in j['stats'][0]['splits']:
        t = sp.get('team', {})
        st = sp['stat']
        out.append([r['player_id'], r['name'], t.get('id'), t.get('name'), st.get('plateAppearances'), st.get('hits'), st.get('homeRuns'), st.get('strikeOuts'), st.get('baseOnBalls'), st.get('numTeams')])
    time.sleep(0.2)
with open('rays_multi_stints.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['player_id','name','team_id','team','pa','h','hr','so','bb','numTeams']); w.writerows(out)
print([o for o in out if o[2] == 139])

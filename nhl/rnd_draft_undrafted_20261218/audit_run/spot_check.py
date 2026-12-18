"""Audit step 3: table 8 (named list, 95 rows) vs the audit recomputation, then raw-page spot checks for named players
(facts from the landing pages, bios and CS lists; rank / round only, never a percentage).
    python spot_check.py OUTDIR "Name One" "Name Two" ..."""
import json, gzip, os, sys, ast, pandas as pd, unicodedata
from datetime import date
HERE = os.path.dirname(os.path.abspath(__file__))
R = pd.read_csv(os.path.join(sys.argv[1], 'PRIVATE_audit_per_player.csv'))
NEW = os.path.expanduser('~/rnd_data_backup/nhl_undrafted_20261218')
CS = os.path.expanduser('~/rnd_data_backup/nhl_draft_20261217/central_scouting_raw_b')
bios = []
for f in sorted(os.listdir(NEW+'/bios')): bios += json.load(open(NEW+'/bios/'+f))['data']
byname = {b['skaterFullName']: b for b in bios}
# table 8 programmatic check
txt = open(os.path.join(HERE, '..', 'run', 'results_raw.md')).read().split('## 8.')[1]
GRP = {}
bad = 0; n = 0
reasons = {"no row": "no regular-season row for the draft season or the season before", "under 10": "under 10 games in leagues with a factor in both seasons"}
for line in txt.splitlines():
    if not line.startswith('| ') or line.startswith('| Player'): continue
    c = [x.strip() for x in line.strip('|').split('|')]
    b = byname[c[0]]; pid = b['playerId']; n += 1
    P = R[R.pid == pid].set_index('k')
    exp = []
    for k in (0, 1, 2):
        x = P.loc[k]
        if x.rated: exp.append(f"{int(x['rank'])} of {int(x.n_class)+1}, " + (f"round {int(x['round'])}" if not pd.isna(x['round']) else "after every drafted skater"))
        else: exp.append("not rated: " + reasons[x.reason])
    ln = P.loc[0].ds_line
    line_exp = '-' if pd.isna(ln) else f"{P.loc[0].ds_league} " + "-".join(str(v) for v in ast.literal_eval(ln))
    want = [c[0], b['birthDate'][:10], str(P.loc[0].fe), line_exp] + exp + [str(b['gamesPlayed'])]
    if c != want: bad += 1; print('DIFF', c, want)
print(f"named list rows {n}, differing {bad}; 200+ GP undrafted in pop: {int((R[R.k==0].gp>=200).sum())}")
def nrm(s): return "".join(ch for ch in unicodedata.normalize("NFKD", s).encode("ascii","ignore").decode().lower() if ch.isalpha())
cs = {}
for f in sorted(os.listdir(CS)):
    if f.startswith('rank_'):
        y, cat = int(f.split('_')[1]), f.split('_')[2][0]
        for r in json.load(open(os.path.join(CS, f)))['rankings']:
            cs.setdefault((nrm(r['lastName']), (r.get('birthDate') or '')[:10]), []).append((y, cat, r.get('midtermRank'), r.get('finalRank'), r.get('heightInInches'), r.get('weightInPounds')))
for name in sys.argv[2:]:
    b = byname[name]; pid = b['playerId']
    pg = json.load(gzip.open(f"{NEW}/landing/{pid}.json.gz"))
    bd = date.fromisoformat(b['birthDate'][:10]); fe = bd.year + 18 + (bd > date(bd.year, 9, 15))
    print(f"\n== {name}: born {bd} pos {b['positionCode']} fe {fe} bios h/w {b['height']}/{b['weight']} page h/w {pg.get('heightInInches')}/{pg.get('weightInPounds')} NHL GP {b['gamesPlayed']} draftYear {b['draftYear']} page draftDetails {'draftDetails' in pg}")
    for s in pg['seasonTotals']:
        st = s['season']//10000
        if fe-2 <= st <= fe and s.get('gameTypeId') == 2:
            print(f"   {s['season']} {s.get('leagueAbbrev'):<14} {s['teamName']['default'][:28]:<28} {s.get('gamesPlayed')}-{s.get('goals')}-{s.get('assists')}-{s.get('points')}")
    print("   CS entries (year, cat, mid, final, h, w):", cs.get((nrm(b['lastName']), b['birthDate'][:10]), []))
    P = R[R.pid == pid]
    for x in P.itertuples(): print(f"   k={x.k} cls={x.cls} rated={x.rated} size={x.size_src} rank={x.rank} n={x.n_class} round={x.round} carry={x.ds_carry} fam={x.fam} reason={x.reason if not x.rated else ''}")

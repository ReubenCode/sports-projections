import json, gzip, os, sys, collections, pandas as pd
sys.path.insert(0, sys.argv[1] + "/nhl/rnd_draft_20261217")
import draft_lib as L
fr = json.load(open(sys.argv[1] + "/nhl/rnd_draft_dplus_20261218/frozen/frozen_dplus.json"))
FAC, NODE = fr["factors"]["fac"], fr["factors"]["node"]
C = os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217/cache")
F = pd.read_pickle("audit_frame.pkl")
cnt = collections.defaultdict(lambda: [0, 0])
for p in F.itertuples():
    d = json.load(gzip.open(f"{C}/landing/{p.pid}.json.gz"))
    for s in d["seasonTotals"]:
        if s["gameTypeId"] != 2 or s["season"] // 10000 not in (p.year, p.year + 1) or s.get("leagueAbbrev") == "NHL":
            continue
        g, fam = L.classify(s.get("leagueAbbrev"), (s.get("teamName") or {}).get("default", ""))
        if g is None:
            tag = "UNMAPPED"
        elif g == "TOURNAMENT":
            tag = "TOURNAMENT/" + fam
        else:
            n = NODE.get(g); f = FAC.get(n) if n in FAC else FAC.get("fam:" + str(fam))
            if f is not None:
                continue
            tag = "NO FACTOR group=" + g
        v = cnt[(tag, s.get("leagueAbbrev"))]; v[0] += 1; v[1] += s["gamesPlayed"] or 0
for k, v in sorted(cnt.items()):
    print(k, v)
pp = F[(F.nhl_dp1 <= 9) & (F.dp1_missing == 1)]
print("\nprimary-pop players with no D+1 line:")
print(pp[["name", "pos", "year", "overall", "dp1_gp", "nhl_dp1", "reg"]].to_string())

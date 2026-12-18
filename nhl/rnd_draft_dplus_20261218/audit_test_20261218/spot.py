import pandas as pd, json, gzip, os, numpy as np, sys
F = pd.read_pickle("audit_frame.pkl")
C = os.path.expanduser("~/rnd_data_backup/nhl_draft_20261217/cache")
fr = json.load(open(sys.argv[1]))
pp = F[F.nhl_dp1 <= 9]
s = pd.concat([pp[pp.pos=="F"].sample(9, random_state=7), pp[pp.pos=="D"].sample(4, random_state=7),
               pp[pp.name.isin(["Mitchell Marner", "Mitch Marner", "Brayden Point"])], F[F.nhl_dp1 > 9].sample(1, random_state=1)])
for p in s.itertuples():
    d = json.load(gzip.open(f"{C}/landing/{p.pid}.json.gz"))
    print(f"\n## {p.name} ({p.pos}) {p.year} #{p.overall}: gp7={p.gp7} reg={p.reg} gp5={p.gp5} nhl_D+1={p.nhl_dp1} "
          f"dp1_raw={p.dp1_raw:.4f} dp1_gp={p.dp1_gp} fam={p.dp1_fam}")
    for r in d["seasonTotals"]:
        if r["gameTypeId"] == 2 and p.year <= r["season"] // 10000 <= p.year + 6:
            print("   ", r["season"], r["leagueAbbrev"], (r.get("teamName") or {}).get("default"), "GP", r["gamesPlayed"],
                  "G", r.get("goals"), "A", r.get("assists"))

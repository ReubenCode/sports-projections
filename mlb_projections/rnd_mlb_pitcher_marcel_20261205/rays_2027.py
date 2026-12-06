"""Rays illustration (not a test): 2027 projections from <=2026 for 2026 Rays pitchers, Marcel vs the combined model.
Reads out/settings.json (tuned on 2018-2023), rays_2026_pitchers.csv and the 40-man file (fetch_rays.py)."""
import glob, json, os
import numpy as np
import pandas as pd
from pmarcel_lib import Data, CI_, project, derive, ip_forecast, HERE

data = Data()
data.fit_aging()
S = json.load(open(os.path.join(HERE, "out", "settings.json")))["settings"]["combined"]
H = data.history(2027)
pos = {p: i for i, p in enumerate(H["ids"])}
kw = {k: (np.array(S[k]) if k in ("K", "lam") else S[k]) for k in ("K", "aging", "lam", "rho") if k in S}
m_rate = project(data, H); m = derive(data, m_rate, 2027, H)
c_rate = project(data, H, **kw); c = derive(data, c_rate, 2027, H, era_mode=S.get("era_mode", "marcel"), lam_b=S.get("lam_b", 0), sc=S.get("sc"))
ipf = ip_forecast(H)
rays = pd.read_csv(os.path.join(HERE, "rays_2026_pitchers.csv"))
forty = pd.read_csv(sorted(glob.glob(os.path.join(HERE, "rays_40man_*.csv")))[-1])
d26 = data._idx[2026]
wP = np.array([3, 2, 1])[None, :] * H["SPA"]
xgap = (wP * H["GW"]).sum(1) / np.maximum(wP.sum(1), 1)
out = []
for _, r in rays.sort_values("outs", ascending=False).iterrows():
    if r.player_id not in pos or r.player_id not in d26.index:
        continue
    i = pos[r.player_id]; a = d26.loc[r.player_id]
    ip = a.outs / 3
    out.append(dict(name=r["name"], age27=int(H["age_t"][i]), rays_ip26=round(r.outs / 3, 1), team26=a.team, ip26=round(ip, 1), gs26=int(a.gs),
                    era26=9 * a.er / ip if ip else np.nan, fip26=(13 * a.hr + 3 * (a.bb + a.hbp) - 2 * a.so) / ip + data.cfip if ip else np.nan,
                    k26=a.so / a.bf, bb26=a.bb / a.bf, ip27=round(ipf[i]), m_era=m["era"][i], c_era=c["era"][i], m_fip=m["fip"][i], c_fip=c["fip"][i],
                    m_k=m["k"][i], c_k=c["k"][i], m_bb=m["bb"][i], c_bb=c["bb"][i], xwoba_gap=xgap[i],
                    on_40man_20261205=r.player_id in set(forty.player_id)))
df = pd.DataFrame(out)
df.to_csv(os.path.join(HERE, "out", "rays_2027.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print("FIP constant %.3f; combined settings: %s" % (data.cfip, {k: v for k, v in S.items() if k not in ("aging",)}))
print(df.round(3).to_string(index=False))

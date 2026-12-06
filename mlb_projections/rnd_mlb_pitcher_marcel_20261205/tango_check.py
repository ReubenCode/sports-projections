"""Check the pitcher Marcel rules against Tango's published 2012 pitcher Marcels (tangotiger.net/marcel/marcel2012.zip).

Backs out the regression constant from his reliability column and compares his per-IP SO/BB/HR/H/ER and IP forecasts with
this folder's project() run on 2009-2011 Stats API lines. Usage (network; writes only to the given scratch dir):
  python mlb_projections/fetch_pitching.py 2009 2011 <scratch>/p0911
  curl -L -o <scratch>/marcel2012.zip http://www.tangotiger.net/marcel/marcel2012.zip
  PMARCEL_DATA=<scratch>/p0911 python tango_check.py <scratch>/marcel2012.zip"""
import io, sys, unicodedata, zipfile
import numpy as np
import pandas as pd
from pmarcel_lib import Data, CI_, project, ip_forecast

z = zipfile.ZipFile(sys.argv[1])
m = pd.read_csv(io.BytesIO(z.read("PitchingMarcel.csv")), encoding="latin1")
data = Data()
H = data.history(2012)
norm = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().replace(".", "").replace(" jr", "").strip()
names = data.pit.drop_duplicates("player_id").set_index("player_id").name.map(norm)
amb = names.value_counts()
key2id = {k: p for p, k in names.items() if amb[k] == 1}
m["key"] = (m.nameFirst + " " + m.nameLast).map(norm)
m = m[m.key.isin(key2id) & (m.reliability > 0)].copy()
pos = {p: i for i, p in enumerate(H["ids"])}
m["i"] = m.key.map(lambda k: pos.get(key2id[k], -1))
m = m[m.i >= 0]
i = m.i.values
wIP = (np.array([3, 2, 1]) * H["O"][i]).sum(1) / 3
K = wIP * (1 - m.reliability.values) / m.reliability.values
ok = wIP > 30
print("matched %d pitchers; implied K (weighted IP): median %.1f, IQR %.1f-%.1f" % (len(m), np.median(K[ok]), *np.percentile(K[ok], [25, 75])))
mine_rel = np.round(wIP / (wIP + 268), 2)
print("reliability with K=268: exact match %.1f%%, within .01 %.1f%%" % (100 * (np.abs(mine_rel - m.reliability.values) < .001).mean(),
                                                                   100 * (np.abs(mine_rel - m.reliability.values) <= .0101).mean()))
rate = project(data, H)[i]
ipf = ip_forecast(H)[i]
print("IP forecast: mean |Tango mIP - mine| = %.1f IP (his are whole IP), corr %.3f" % (np.abs(m.mIP.values - ipf).mean(), np.corrcoef(m.mIP, ipf)[0, 1]))
sel = m.mIP.values >= 40
for c, col in (("so", "mSO"), ("bb", "mBB"), ("hr", "mHR"), ("h", "mH"), ("er", "mER")):
    his = m[col].values / (m.mIP.values * 3)
    mine = rate[:, CI_[c]]
    r = his[sel] / mine[sel]
    young = (m.Age.values[sel] <= 25); old = (m.Age.values[sel] >= 34)
    print("  %-3s his/mine median %.3f (age<=25 %.3f, age>=34 %.3f), corr %.3f" % (
        c, np.median(r), np.median(r[young]), np.median(r[old]), np.corrcoef(his[sel], mine[sel])[0, 1]))
print("(A level offset at every age = his step-6 rebaseline to the 2011 league; flat across ages = the age step matches.)")

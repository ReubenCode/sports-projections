import os
import pandas as pd, numpy as np
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
S=os.path.join(SCRATCH, '')
d=pd.read_pickle(S+'aud_shots2.pkl')
print('kept shots with <=2 skaters either side:',((d.osk<=2)|(d.psk<=2)).sum())
print(d[(d.osk<=2)|(d.psk<=2)].groupby(['osk','psk']).agg(n=('goal','size'),gr=('goal','mean')).to_string())
# duplicate games across seasons / same game in two caches
print('game ids unique per season:',d.groupby('game').season.nunique().max())
print('dup shots (game, per, x, y, shooter, type):',d.duplicated(['game','per','x','y','shooter','type','date']).sum())
raw=pd.read_pickle(S+'aud_raw.pkl')
# penalty shot proxy: shots whose goalie null/EN = excluded; how many goal rate
print('excluded EN shots goal rate',raw[(raw.og==0)|raw.goalie.isna()].type.eq('goal').mean())
# shots where goalie==shooter? and shooter team==goalie team impossibility skipped
print('goalie null in kept',d.goalie.isna().sum())
# games per season & regular season dates
print(d.groupby('season').game.nunique().to_dict())

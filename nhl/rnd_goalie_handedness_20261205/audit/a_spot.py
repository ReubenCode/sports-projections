import os
import pandas as pd, urllib.request, json, time, random
SCRATCH = os.environ.get('AUDIT_SCRATCH') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scratch')  # audit intermediates, not committed
os.makedirs(SCRATCH, exist_ok=True)
S=os.path.join(SCRATCH, '')
h=pd.read_csv(S+'hand_study.csv'); d=pd.read_pickle(S+'aud_shots.pkl')
gl=set(d[d.goalie.notna()].goalie.astype(int))
ids_g=h[h.player_id.isin(gl)]
rg=ids_g[ids_g.shoots_catches=='R'].player_id.tolist()
print('goalies in shots',len(gl),'with hand row',len(ids_g),'R-catch',len(rg),
      'share SOG R',d[d.sog.eq(1)&d.goalie.isin(rg)].shape[0]/d.sog.sum())
print('hands of goalies',ids_g.shoots_catches.value_counts().to_dict(),'positions',ids_g.position.value_counts().to_dict())
random.seed(1)
sample=rg[:7]+random.sample([i for i in ids_g.player_id if i not in rg],4)
sh=h[h.position!='G'].player_id.tolist(); sample+=random.sample(sh,12)
bad=0
for pid in sample:
    r=json.loads(urllib.request.urlopen(urllib.request.Request(f'https://api-web.nhle.com/v1/player/{pid}/landing',headers={'User-Agent':'audit/1.0'}),timeout=20).read())
    mine=r.get('shootsCatches'); st=h.loc[h.player_id==pid,'shoots_catches'].iloc[0]
    if mine!=st: bad+=1; print('MISMATCH',pid,mine,st)
    time.sleep(0.4)
print('checked',len(sample),'mismatches',bad)

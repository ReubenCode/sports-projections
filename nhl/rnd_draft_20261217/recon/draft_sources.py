"""Normalise NHL draft amateurLeague labels (2005-2025) and compute source tables.
Run: ~/MLB2026_venv311/bin/python draft_sources.py  -> writes out/*.csv and out/tables.md
Input: raw/<year>.json from https://api-web.nhle.com/v1/draft/picks/<year>/all"""
import json, re, os, collections as C
import csv
HERE=os.path.dirname(os.path.abspath(__file__))
YEARS=range(2005,2026)
CHL={'OHL','WHL','QMJHL','CHL'}
NCAA={'H-EAST','CCHA','WCHA','ECAC','BIG10','NCHC','US WEST'}
CAN_JR={'BCHL','AJHL','OJHL','CCHL','MJHL','SJHL','CJHL','KIJHL','OPJHL','OPJRA','GOJHL','SMITH FALLS','WJRB','MWJRB','AMHL','QC AAA','GHL'}
US_OTHER={'NAHL','EJHL','USPHL PRE.','USPHL - NCDC','USMAAAE','USMAAA','USMHL','MWEHL','MIDGET'}
EUR_COUNTRY={'SWEDEN':'Sweden','SWE':'Sweden','SJL':'Sweden','J20 Elit':'Sweden','FINLAND':'Finland','FIN':'Finland','RUSSIA':'Russia','RUS':'Russia','RPL':'Russia','KHL':'Russia','MHL':'Russia','CZREP':'Czechia','CZE':'Czechia','CZECH':'Czechia','CZECHIA':'Czechia','Czech Republic':'Czechia','SWISS':'Switzerland','SUI':'Switzerland','SLOVAKIA':'Slovakia','SVK':'Slovakia','GERMANY':'Germany','GERMAN':'Germany'}
PREP_RE=re.compile(r"Shattuck|Academy|Prep|School|Salisbury|Nobles|Choate|Kent|Taft|Gunnery|Hotchkiss|St\. |Avon|Deerfield|Lawrenceville|Pomfret|Westminster|Loomis|Berkshire|Brunswick|Dexter|Milton|Thayer|Noble|Governor|Lawrence",re.I)
def europe(lg,club):
    l=lg.upper()
    country=None
    for k,v in EUR_COUNTRY.items():
        if l==k.upper() or l.startswith(k.upper()+'-') or l.startswith(k.upper()+' '): country=v;break
    if country is None:
        m={'NORWAY':'Norway','DENMARK':'Denmark','BLR':'Belarus','BELARUS':'Belarus','LAT':'Latvia','LATVIA':'Latvia','UKRAINE':'Ukraine','ENGLAND':'GB','FRANCE':'France','AUSTRIA':'Austria','KAZAKHSTAN':'Kazakhstan','RBHS':'Austria'}
        for k,v in m.items():
            if l.startswith(k): country=v;break
    if country is None: return None
    if l in('MHL',) or 'JR' in l or 'J20' in l or 'U18' in l or 'U20' in l or l=='SJL': tier='junior'
    elif re.search(r'-[23]$',l): tier='lower pro'
    else: tier='top pro'
    return country,tier
def classify(p):
    lg=(p.get('amateurLeague') or '').strip(); club=(p.get('amateurClubName') or '').strip()
    if lg in('NTDP','NTDP - USHL','USA','USDP') or (lg=='USHL' and club=='USA U-18'): return 'USNTDP','USNTDP'
    if lg=='USHL': return 'USHL','USHL'
    if lg in CHL: return 'CHL','CHL'
    if lg in NCAA: return 'NCAA','NCAA'
    if lg.startswith('HIGH-') or lg in('USHSE','USHSW','US EAST') or (lg=='' and club=='Lawrenceville'):
        st=lg[5:] if lg.startswith('HIGH-') else ''
        if st in('ON','QC') or lg=='CCL': return 'Canadian prep','Canadian prep'
        if st=='MN' or lg=='USHSW': return 'US HS/prep','US HS/prep - Minnesota/West'
        return 'US HS/prep','US HS/prep - East/other'
    if lg=='CCL': return 'Canadian prep','Canadian prep'
    if lg in CAN_JR: return 'Canadian Jr A/other','Canadian Jr A/other'
    if lg in US_OTHER: return 'US other junior','US other junior'
    if lg=='AHL': return 'Other','Other (AHL)'
    e=europe(lg,club)
    if e: return 'Europe','Europe - %s'%e[1]
    return 'Other','Other/unknown'
def ncaa_name(c):
    c=(c or '').strip()
    c=re.sub(r'^U\. of |^University of |^U\. ','',c); c=re.sub(r' U\.$| University$| U$','',c)
    ALIAS={'Mass.':'UMass','Mass-Amherst':'UMass','Mass-Amherst':'UMass','Wisconsin':'Wisconsin','Minnesota':'Minnesota','Michigan':'Michigan'}
    c={'Boston':'Boston University','Mass.':'UMass','Mass-Amherst':'UMass','Harvard':'Harvard','Cornell':'Cornell','Northeastern':'Northeastern'}.get(c,c)
    return c
def load(years=None):
    rows=[]
    for y in (years or YEARS):
        for p in json.load(open(f'{HERE}/raw/{y}.json'))['picks']:
            c,sub=classify(p)
            e=europe((p.get('amateurLeague') or '').strip(),'') if c=='Europe' else None
            rows.append(dict(year=y,rnd=p['round'],overall=p['overallPick'],pos=p.get('positionCode'),country=p.get('countryCode'),lg=p.get('amateurLeague'),club=(ncaa_name(p.get('amateurClubName')) if c=='NCAA' else p.get('amateurClubName')),cat=c,sub=sub,ecountry=e[0] if e else None,ht=p.get('height'),wt=p.get('weight')))
    return rows
if __name__=='__main__':
    rows=load(); os.makedirs(f'{HERE}/out',exist_ok=True)
    out=[]
    def table(title,hdr,body):
        out.append(f'\n### {title}\n'); out.append('| '+' | '.join(hdr)+' |'); out.append('|'+'---|'*len(hdr))
        for r in body: out.append('| '+' | '.join(str(x) for x in r)+' |')
    with open(f'{HERE}/out/picks_normalised.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    # label mapping
    m=C.defaultdict(C.Counter)
    for r in rows: m[(r['lg'],)][r['sub']]+=1
    table('Label mapping (raw amateurLeague -> bucket, n picks)',['raw label','bucket','n'],[(k[0],'; '.join(f'{b} ({n})' for b,n in v.items()),sum(v.values())) for k,v in sorted(m.items(),key=lambda x:-sum(x[1].values()))])
    cats=['CHL','USHL','USNTDP','NCAA','US HS/prep','Canadian prep','Canadian Jr A/other','US other junior','Europe','Other']
    def share(sel,key,title,keys):
        body=[]
        for y in list(YEARS)+['2005-09','2010-14','2015-19','2020-25','ALL']:
            if isinstance(y,int): s=[r for r in rows if r['year']==y]
            elif y=='ALL': s=rows
            else: a,b=y.split('-'); b=int(a[:2]+b) if len(b)==2 else int(b); s=[r for r in rows if int(a)<=r['year']<=b]
            s=[r for r in s if sel(r)]; n=len(s)
            c=C.Counter(r[key] for r in s)
            body.append([y,n]+[f'{c[k]} ({100*c[k]/n:.0f}%)' if n else '-' for k in keys])
        table(title,['year','n']+keys,body)
    share(lambda r:True,'cat','Source bucket, ALL rounds: count (share)',cats)
    share(lambda r:r['rnd']==1,'cat','Source bucket, ROUND 1: count (share)',cats)
    subs=sorted({r['sub'] for r in rows})
    share(lambda r:True,'sub','Detailed sub-buckets, all rounds',subs)
    # countries
    top=[k for k,_ in C.Counter(r['country'] for r in rows).most_common(10)]
    def ctab(sel,title):
        body=[]
        for y in list(YEARS)+['2005-09','2010-14','2015-19','2020-25']:
            if isinstance(y,int): s=[r for r in rows if r['year']==y]
            else: a,b=y.split('-'); b=int(a[:2]+b) if len(b)==2 else int(b); s=[r for r in rows if int(a)<=r['year']<=b]
            s=[r for r in s if sel(r)]; n=len(s); c=C.Counter(r['country'] for r in s)
            body.append([y,n]+[f'{c[k]} ({100*c[k]/n:.0f}%)' for k in top]+[f'{n-sum(c[k] for k in top)}'])
        table(title,['year','n']+top+['other'],body)
    ctab(lambda r:True,'Country code, all rounds'); ctab(lambda r:r['rnd']==1,'Country code, round 1')
    # Europe by country
    body=[]
    ec=C.Counter(r['ecountry'] for r in rows if r['cat']=='Europe')
    table('Europe-drafted by league country (all years)',['country','n'],ec.most_common())
    # clubs
    def clubs(cat,title,n=15,rnd=None):
        s=[r for r in rows if r['cat']==cat and (rnd is None or r['rnd']<=rnd)]
        c=C.Counter(r['club'] for r in s)
        table(title,['club','n','share of cat','r1 n'],[(k,v,f'{100*v/len(s):.1f}%',sum(1 for r in s if r['club']==k and r['rnd']==1)) for k,v in c.most_common(n)])
    for cat in ['CHL','USHL','NCAA','US HS/prep','Canadian Jr A/other']: clubs(cat,f'Top clubs: {cat} (2005-25)',20 if cat!='NCAA' else 25)
    for lg in ['OHL','WHL','QMJHL']:
        s=[r for r in rows if r['lg']==lg]; c=C.Counter(r['club'] for r in s)
        table(f'Top {lg} clubs',['club','n'],c.most_common(8))
    s=[r for r in rows if r['cat']=='Europe']; c=C.Counter((r['ecountry'],r['club']) for r in s)
    table('Top European clubs (any tier)',['country','club','n'],[(k[0],k[1],v) for k,v in c.most_common(25)])
    # Europe tier
    ts=C.Counter((r['sub']) for r in rows if r['cat']=='Europe')
    body=[]
    for y in list(YEARS):
        s_=[r for r in rows if r['year']==y and r['cat']=='Europe']; c=C.Counter(r['sub'] for r in s_)
        body.append([y,len(s_),c['Europe - junior'],c['Europe - top pro'],c['Europe - lower pro']])
    table('Europe-drafted by tier (junior/top pro/lower pro)',['year','n','junior','top pro','lower pro'],body)
    # US-born path
    keys=['USNTDP','USHL','US HS/prep','NCAA','CHL','Europe','US other junior','Canadian Jr A/other']
    body=[]
    for y in list(YEARS)+['2005-09','2010-14','2015-19','2020-25']:
        if isinstance(y,int): s_=[r for r in rows if r['year']==y]
        else: a,b=y.split('-'); b=int(a[:2]+b); s_=[r for r in rows if int(a)<=r['year']<=b]
        s_=[r for r in s_ if r['country']=='USA']; c=C.Counter(r['cat'] for r in s_); n=len(s_)
        body.append([y,n]+[f'{c[k]} ({100*c[k]/n:.0f}%)' for k in keys]+[n-sum(c[k] for k in keys)])
    table('Path of US-born (countryCode USA) draftees, all rounds',['year','n']+keys+['other'],body)
    body=[]
    for y in ['2005-09','2010-14','2015-19','2020-25']:
        a,b=y.split('-'); b=int(a[:2]+b); s_=[r for r in rows if int(a)<=r['year']<=b and r['country']=='USA' and r['rnd']==1]; c=C.Counter(r['cat'] for r in s_); n=len(s_)
        body.append([y,n]+[f'{c[k]} ({100*c[k]/n:.0f}%)' for k in keys]+[n-sum(c[k] for k in keys)])
    table('Path of US-born draftees, ROUND 1',['year','n']+keys+['other'],body)
    # R1 NCAA list
    table('Round-1 picks drafted while at an NCAA school',['year','overall','school','pos'],[(r['year'],r['overall'],r['club'],r['pos']) for r in rows if r['cat']=='NCAA' and r['rnd']==1])
    # USHL excl NTDP clubs + NCAA conference
    c=C.Counter(r['lg'] for r in rows if r['cat']=='NCAA'); table('NCAA by conference label',['conf','n'],c.most_common())
    # prep detail
    s=[r for r in rows if r['cat']=='US HS/prep']
    shat=sum(1 for r in s if 'Shattuck' in (r['club'] or '')); table('Shattuck-St. Mary\'s draftees',['n','all US HS/prep'],[(shat,len(s))])
    c=C.Counter(r['sub'] for r in s)
    # first round NTDP & HS top picks
    table('Round-1 picks from US HS/prep (list)',['year','overall','club','pos'],[(r['year'],r['overall'],r['club'],r['pos']) for r in s if r['rnd']==1])
    # no. of top-10 picks by cat
    for lim in (10,32):
        c=C.Counter(r['cat'] for r in rows if r['overall']<=lim); table(f'Picks <= {lim} overall by bucket (2005-25)',['bucket','n'],c.most_common())
    r26=load([2026]); r25=[r for r in rows if r['year']==2025]
    body=[]
    for lab,s_ in (('2025',r25),('2026',r26)):
        for rd,sub in (('all',s_),('R1',[r for r in s_ if r['rnd']==1])):
            c=C.Counter(r['cat'] for r in sub); body.append([lab,rd,len(sub)]+[c[k] for k in cats])
    table('EXTRA: 2025 vs 2026 (2026 draft already held; outside the 2005-25 request)',['year','rounds','n']+cats,body)
    table('2026 round-1 picks by source',['overall','pos','league','club'],[(r['overall'],r['pos'],r['lg'],r['club']) for r in r26 if r['rnd']==1])
    open(f'{HERE}/out/tables.md','w').write('\n'.join(out))

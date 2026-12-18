import os,sys,json,time,urllib.request
# usage: python fetch.py [last_year]  (default 2025 = the recon set; the study's test also needs 2026: python fetch.py 2026)
os.makedirs('raw',exist_ok=True)
def get(u,f):
    if os.path.exists(f): return
    for i in range(3):
        try:
            open(f,'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read());break
        except Exception as e: print(u,e);time.sleep(2)
    time.sleep(1.0)
for y in range(2005,(int(sys.argv[1]) if len(sys.argv)>1 else 2025)+1):
    get(f'https://api-web.nhle.com/v1/draft/picks/{y}/all',f'raw/picks_{y}.json')
    if y>=2008:
        for c in (1,2,3,4): get(f'https://api-web.nhle.com/v1/draft/rankings/{y}/{c}',f'raw/rank_{y}_{c}.json')
